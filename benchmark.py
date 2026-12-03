"""Compara acessos à memória do simulador com páginas comuns e Huge Pages."""

import argparse
from contextlib import ExitStack
import ctypes
import mmap
from pathlib import Path
import random
from statistics import median
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from memoria import ALGORITMOS, Memoria


MODOS = ('normal', 'huge')
MIB = 1024 ** 2


def carregar_percurso(diretorio):
    fonte = Path(__file__).with_name('percurso.c')
    biblioteca = Path(diretorio) / 'percurso.so'
    subprocess.run(['cc', '-O2', '-shared', '-fPIC', str(fonte), '-o', str(biblioteca)], check=True)
    percorrer = ctypes.CDLL(str(biblioteca)).percorrer
    percorrer.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t)
    percorrer.restype = ctypes.c_size_t
    return percorrer


def preparar(memoria, tamanho, algoritmo):
    resultado = memoria.init(tamanho)
    if not resultado['ok']:
        raise RuntimeError(resultado['mensagem'])

    posicoes = []
    for _ in range(4):
        resultado = memoria.alloc(tamanho // 4, algoritmo)
        if not resultado['ok']:
            raise RuntimeError(resultado['mensagem'])
        bloco = resultado['bloco']
        posicoes.extend(range(bloco['inicio'], bloco['inicio'] + bloco['tamanho'], mmap.PAGESIZE))

    random.Random(42).shuffle(posicoes)
    regiao = memoria.regiao
    # Forma um ciclo com um endereço por página base. Os dois modos usam o mesmo ciclo.
    proxima = posicoes[0]
    for posicao in reversed(posicoes):
        struct.pack_into('=Q', regiao.mapa, regiao.offset + posicao, proxima)
        proxima = posicao
    return posicoes[0], len(posicoes)


def comparar(args):
    tamanho = args.mib * MIB
    with TemporaryDirectory() as diretorio, ExitStack() as recursos:
        percorrer = carregar_percurso(diretorio)
        regioes, percursos = {}, {}
        for modo in MODOS:
            memoria = Memoria(paginas=modo)
            recursos.callback(memoria.fechar)
            inicio, passos = preparar(memoria, tamanho, args.alg)
            regioes[modo] = memoria.regiao
            percursos[modo] = (memoria.regiao.endereco, inicio, passos)
            if percorrer(*percursos[modo]) != inicio:
                raise RuntimeError('O percurso de aquecimento não voltou ao início.')

        tempos = {modo: [] for modo in MODOS}
        for repeticao in range(args.repeticoes):
            ordem = MODOS if repeticao % 2 == 0 else reversed(MODOS)
            for modo in ordem:
                endereco, inicio, passos = percursos[modo]
                antes = perf_counter_ns()
                fim = percorrer(endereco, inicio, passos * args.voltas)
                decorrido = perf_counter_ns() - antes
                if fim != inicio:
                    raise RuntimeError('O percurso medido não voltou ao início.')
                tempos[modo].append(decorrido / 1_000_000)

        huge = {modo: regiao.bytes_huge() for modo, regiao in regioes.items()}
        if huge['normal'] != 0 or huge['huge'] != regioes['huge'].tamanho_mapeado:
            raise RuntimeError('O mapeamento mudou durante o teste. Comparação descartada.')

    normal, grandes = (median(tempos[modo]) for modo in MODOS)
    print(f'Região por modo: {args.mib} MiB | Algoritmo: {ALGORITMOS[args.alg]}')
    print(f'Página base: {mmap.PAGESIZE} bytes | Huge Page: {regioes["huge"].pagina_huge} bytes')
    print(f'{passos * args.voltas:,} leituras por amostra | {args.repeticoes} amostras por modo')
    for modo, nome in zip(MODOS, ('Normal', 'Huge Pages')):
        amostras = ', '.join(f'{tempo:.3f}' for tempo in tempos[modo])
        print(f'{nome}: {median(tempos[modo]):.3f} ms (mediana) | '
              f'AnonHugePages: {huge[modo] // 1024} KiB | amostras em ms: {amostras}')
    print(f'Aceleração (normal / huge): {normal / grandes:.2f}x')
    print(f'Redução do tempo: {(1 - grandes / normal):+.1%}')


def positivo(texto):
    valor = int(texto)
    if valor < 1:
        raise argparse.ArgumentTypeError('informe um inteiro maior que zero')
    return valor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mib', type=positivo, default=128, help='MiB por modo (padrão: 128)')
    parser.add_argument('--alg', choices=ALGORITMOS, default='first', help='política de alocação')
    parser.add_argument('--voltas', type=positivo, default=24, help='voltas por amostra (padrão: 24)')
    parser.add_argument('--repeticoes', type=positivo, default=5, help='amostras por modo (padrão: 5)')
    args = parser.parse_args()
    if sys.platform != 'linux':
        parser.error('o benchmark requer Linux com Transparent Huge Pages')
    try:
        comparar(args)
    except FileNotFoundError as exc:
        parser.exit(1, f'Erro: arquivo ou comando indisponível ({exc.filename}). Verifique cc e /proc.\n')
    except (OSError, RuntimeError, OverflowError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Erro: {exc}\n')


if __name__ == '__main__':
    main()
