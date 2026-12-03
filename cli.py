"""Simulador de alocação de memória: interface de linha de comando.

Uso:
    python cli.py               modo interativo
    python cli.py roteiro.cmd   executa um roteiro
"""

import argparse
import sys
from pathlib import Path

from memoria import Memoria, ler_roteiro

LARGURA = 64  # bytes por linha do mapa
SIMBOLOS = '123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'

AJUDA = """Comandos:
  init <tamanho>                     cria a memória (reinicia a simulação)
  alloc <tamanho> <first|best|worst|next>
  freeid <id>                        libera pelo id
  freeaddr <endereço>                libera pelo endereço inicial
  show                               mapa, blocos ativos e estatísticas
  stats                              estatísticas
  defrag <init|end|opt>              compacta a memória
  ajuda                              mostra esta ajuda
  sair                               encerra"""

memoria = Memoria()


def simbolo(id_bloco):
    """Símbolo de cada id no mapa: 1 a 9 e depois A a Z (repete após 35)."""
    return SIMBOLOS[(id_bloco - 1) % len(SIMBOLOS)]


def texto_mapa():
    linha_uso = ''.join(('.' if b.livre else '#') * b.tamanho for b in memoria.blocos)
    linha_ids = ''.join(('.' if b.livre else simbolo(b.id)) * b.tamanho for b in memoria.blocos)

    # Memórias maiores que 64 bytes são quebradas em faixas, com o endereço inicial de cada uma
    recuo = 7 if memoria.tamanho > LARGURA else 0
    tracos = ' ' * recuo + '-' * (min(memoria.tamanho, LARGURA) + 2)
    saida = [f'Mapa de Memória ({memoria.tamanho} bytes)', tracos]
    for i in range(0, memoria.tamanho, LARGURA):
        prefixo = f'@{i}'.ljust(recuo) if recuo else ''
        saida.append(f'{prefixo}[{linha_uso[i:i + LARGURA]}]')
        saida.append(f'{" " * recuo}[{linha_ids[i:i + LARGURA]}]')
    saida.append(tracos)
    return '\n'.join(saida)


def texto_blocos():
    ativos = [f'[id={b.id}] @{b.inicio} +{b.tamanho}B (usado={b.tamanho}B)' for b in memoria.alocados()]
    return 'Blocos ativos: ' + (' | '.join(ativos) if ativos else '(nenhum)')


def texto_stats():
    s = memoria.stats()
    linhas = [
        '== Estatísticas ==',
        f'Tamanho total: {s["total"]} bytes',
        f'Ocupado: {s["ocupado"]} bytes | Livre: {s["livre"]} bytes',
        f'Buracos (fragmentação externa): {s["buracos"]}',
        f'Maior buraco livre: {s["maior_buraco"]} bytes',
        f'Uso efetivo: {s["uso"]:.2f}%',
    ]
    if memoria.regiao is not None:
        linhas.append(f'Modo de páginas: {memoria.paginas} | '
                      f'Huge Pages: {memoria.regiao.bytes_huge() // 1024} KiB')
    return '\n'.join(linhas)


def processar(linha):
    """Executa uma linha e devolve o texto a ser impresso."""
    r = memoria.executar(linha)
    if r['tipo'] == 'show':
        return f'{texto_mapa()}\n\n{texto_blocos()}\n{texto_stats()}'
    if r['tipo'] == 'stats':
        return texto_stats()
    if r['tipo'] == 'defrag':
        layout = ', '.join(f'id={b.id} @{b.inicio} +{b.tamanho}B' for b in memoria.alocados())
        return f'{r["mensagem"]}\nLayout final: {layout or "(nenhum bloco)"}'
    return r['mensagem']


def executar_roteiro(caminho):
    arquivo = Path(caminho)
    if not arquivo.exists():
        sys.exit(f'Arquivo não encontrado: {caminho}')
    for linha in ler_roteiro(arquivo.read_text(encoding='utf-8')):
        print(f'> {linha}')
        print(processar(linha))


def modo_interativo():
    print('Simulador de Alocação de Memória (digite "ajuda" para ver os comandos)')
    while True:
        try:
            linha = input('> ').strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not linha or linha.startswith('#'):
            continue
        cmd = linha.split()[0].lower()
        if cmd in ('sair', 'exit'):
            break
        print(AJUDA if cmd in ('ajuda', 'help') else processar(linha))


def main():
    global memoria
    parser = argparse.ArgumentParser(description='Simulador de alocação de memória')
    parser.add_argument('roteiro', nargs='?', help='arquivo de comandos para executar')
    parser.add_argument('--paginas', choices=('normal', 'huge'),
                        help='usa memória real no Linux, com páginas comuns ou Huge Pages')
    args = parser.parse_args()
    memoria = Memoria(paginas=args.paginas)
    try:
        if args.roteiro:
            executar_roteiro(args.roteiro)
        else:
            modo_interativo()
    finally:
        memoria.fechar()


if __name__ == '__main__':
    main()
