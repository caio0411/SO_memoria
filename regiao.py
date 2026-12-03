"""Região de memória real do simulador, com controle de THP no Linux."""

import ctypes
import mmap
from pathlib import Path
import re
import sys


THP = Path('/sys/kernel/mm/transparent_hugepage')
# Constante da UAPI Linux. O Python pode não expor este conselho de madvise().
MADV_COLLAPSE = 25


class RegiaoMapeada:
    def __init__(self, tamanho, modo):
        if sys.platform != 'linux':
            raise RuntimeError('Os modos normal e huge requerem Linux. No Mac, use uma VM Linux.')
        if modo not in ('normal', 'huge') or tamanho <= 0:
            raise ValueError('Modo ou tamanho inválido para o mapeamento.')

        try:
            self.pagina_huge = int((THP / 'hpage_pmd_size').read_text())
            conselho = mmap.MADV_HUGEPAGE if modo == 'huge' else mmap.MADV_NOHUGEPAGE
        except (OSError, AttributeError, ValueError) as exc:
            raise RuntimeError('O ambiente Linux precisa oferecer suporte a Transparent Huge Pages.') from exc

        alinhamento = self.pagina_huge
        self.tamanho_mapeado = ((tamanho + alinhamento - 1) // alinhamento) * alinhamento
        self.mapa = mmap.mmap(-1, self.tamanho_mapeado + 2 * alinhamento,
                              flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS,
                              prot=mmap.PROT_READ | mmap.PROT_WRITE)
        try:
            base = ctypes.addressof(ctypes.c_char.from_buffer(self.mapa))
            # Mantém um intervalo fora da área usada em cada extremidade do mmap.
            self.offset = alinhamento - base % alinhamento
            self.endereco = base + self.offset
            self.mapa.madvise(conselho, self.offset, self.tamanho_mapeado)
            for pos in range(self.offset, self.offset + self.tamanho_mapeado, mmap.PAGESIZE):
                self.mapa[pos] = 0

            esperado = self.tamanho_mapeado if modo == 'huge' else 0
            presente = self.bytes_huge()
            if modo == 'huge' and presente != esperado:
                try:
                    self.mapa.madvise(MADV_COLLAPSE, self.offset, self.tamanho_mapeado)
                except OSError as exc:
                    raise RuntimeError(f'O Linux não conseguiu formar as Huge Pages: {exc.strerror}.') from exc
                presente = self.bytes_huge()
            if presente != esperado:
                raise RuntimeError(f'Modo {modo}: {presente} bytes em THP, esperados {esperado}.')
        except BaseException:
            self.fechar()
            raise

    def bytes_huge(self):
        """Lê AnonHugePages da região exata, em bytes."""
        intervalo = f'{self.endereco:x}-{self.endereco + self.tamanho_mapeado:x}'
        encontrado = False
        with open('/proc/self/smaps', encoding='ascii', errors='replace') as smaps:
            for linha in smaps:
                if linha.startswith(intervalo + ' '):
                    encontrado = True
                elif encontrado and linha.startswith('AnonHugePages:'):
                    return int(linha.split()[1]) * 1024
                elif encontrado and re.match(r'^[0-9a-f]+-[0-9a-f]+ ', linha):
                    break
        raise RuntimeError('Não foi possível confirmar as páginas da região em /proc/self/smaps.')

    def mover(self, destino, origem, tamanho):
        self.mapa.move(self.offset + destino, self.offset + origem, tamanho)

    def fechar(self):
        self.mapa.close()
