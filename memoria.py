"""Núcleo do simulador de alocação de memória.

Usado pela CLI (cli.py) e pela simulação visual (visual.py).
"""

from dataclasses import dataclass, asdict
from typing import Optional

from regiao import RegiaoMapeada

ALGORITMOS = {
    'first': 'First Fit',
    'best': 'Best Fit',
    'worst': 'Worst Fit',
    'next': 'Next Fit',
}

OPCOES_DEFRAG = ('init', 'end', 'opt')


@dataclass
class Bloco:
    """Região contígua da memória. Buracos livres têm id = None."""
    inicio: int
    tamanho: int
    id: Optional[int] = None

    @property
    def livre(self):
        return self.id is None

    @property
    def fim(self):
        return self.inicio + self.tamanho

    def resumo(self):
        return {'inicio': self.inicio, 'tamanho': self.tamanho}


class Memoria:
    def __init__(self, paginas=None):
        self.iniciada = False
        self.tamanho = 0
        self.blocos = []      # sempre ordenados por endereço e cobrindo toda a memória
        self.proximo_id = 1
        self.ponteiro = 0     # Next Fit: endereço logo após o último bloco alocado
        self.paginas = paginas       # None mantém a simulação apenas por metadados
        self.regiao = None

    # ---------- consultas ----------

    def buracos(self):
        return [b for b in self.blocos if b.livre]

    def alocados(self):
        return [b for b in self.blocos if not b.livre]

    def stats(self):
        buracos = self.buracos()
        livre = sum(b.tamanho for b in buracos)
        ocupado = self.tamanho - livre
        return {
            'total': self.tamanho,
            'ocupado': ocupado,
            'livre': livre,
            'buracos': len(buracos),
            'maior_buraco': max((b.tamanho for b in buracos), default=0),
            'uso': ocupado / self.tamanho * 100 if self.tamanho else 0,
        }

    # ---------- operações ----------

    def init(self, tamanho):
        if self.paginas is not None:
            try:
                regiao = RegiaoMapeada(tamanho, self.paginas)
            except (OSError, RuntimeError, OverflowError, ValueError) as exc:
                return {'ok': False, 'tipo': 'erro', 'mensagem': f'Erro ao mapear a memória: {exc}'}
            self.fechar()
            self.regiao = regiao
        self.iniciada = True
        self.tamanho = tamanho
        self.blocos = [Bloco(0, tamanho)]
        self.proximo_id = 1
        self.ponteiro = 0
        return {'ok': True, 'tipo': 'init', 'mensagem': f'Memória iniciada com {tamanho} bytes'}

    def fechar(self):
        if self.regiao is not None:
            self.regiao.fechar()
            self.regiao = None

    def alloc(self, tamanho, alg):
        buracos = self.buracos()
        ponteiro_antes = self.ponteiro

        # Ordem em que os buracos são examinados
        ordem = buracos
        if alg == 'next':
            i = next((j for j, b in enumerate(buracos) if b.fim > self.ponteiro), 0)
            ordem = buracos[i:] + buracos[:i]

        escolhido = None
        if alg in ('first', 'next'):
            examinados = []
            for b in ordem:
                examinados.append(b)
                if b.tamanho >= tamanho:
                    escolhido = b
                    break
        else:
            # Best e Worst olham todos; comparação estrita mantém o de menor endereço no empate
            examinados = buracos
            for b in buracos:
                if b.tamanho < tamanho:
                    continue
                if (escolhido is None
                        or (alg == 'best' and b.tamanho < escolhido.tamanho)
                        or (alg == 'worst' and b.tamanho > escolhido.tamanho)):
                    escolhido = b

        resultado = {
            'tipo': 'alloc',
            'alg': alg,
            'nome_alg': ALGORITMOS[alg],
            'pedido': tamanho,
            'examinados': [b.resumo() for b in examinados],
            'ponteiro_antes': ponteiro_antes,
        }

        if escolhido is None:
            s = self.stats()
            resultado.update(ok=False, mensagem=(
                f'Erro: sem espaço contíguo para {tamanho} bytes '
                f'(livre total: {s["livre"]}, maior buraco: {s["maior_buraco"]})'))
            return resultado

        # Divide o buraco: bloco novo no início, sobra continua livre
        novo = Bloco(escolhido.inicio, tamanho, self.proximo_id)
        self.proximo_id += 1
        partes = [novo]
        if escolhido.tamanho > tamanho:
            partes.append(Bloco(novo.fim, escolhido.tamanho - tamanho))
        i = self.blocos.index(escolhido)
        self.blocos[i:i + 1] = partes
        self.ponteiro = novo.fim

        resultado.update(
            ok=True,
            escolhido=escolhido.resumo(),
            bloco=asdict(novo),
            mensagem=f'Alocado id={novo.id} @{novo.inicio} +{novo.tamanho}B ({alg})',
        )
        return resultado

    def free_id(self, id_bloco):
        for i, b in enumerate(self.blocos):
            if b.id == id_bloco:
                return self._liberar(i)
        return {'ok': False, 'tipo': 'free', 'mensagem': f'Erro: não existe bloco alocado com id={id_bloco}'}

    def free_addr(self, endereco):
        for i, b in enumerate(self.blocos):
            if not b.livre and b.inicio == endereco:
                return self._liberar(i)
        return {'ok': False, 'tipo': 'free', 'mensagem': f'Erro: nenhum bloco alocado começa no endereço {endereco}'}

    def _liberar(self, i):
        """Libera o bloco da posição i e une com os buracos vizinhos (coalescência)."""
        bloco = self.blocos[i]
        liberado = asdict(bloco)
        bloco.id = None

        anterior = self.blocos[i - 1] if i > 0 else None
        posterior = self.blocos[i + 1] if i + 1 < len(self.blocos) else None
        uniu_posterior = posterior is not None and posterior.livre
        uniu_anterior = anterior is not None and anterior.livre

        if uniu_posterior:
            bloco.tamanho += posterior.tamanho
            del self.blocos[i + 1]
        if uniu_anterior:
            anterior.tamanho += bloco.tamanho
            del self.blocos[i]

        buraco = anterior if uniu_anterior else bloco
        mensagem = f'Liberado id={liberado["id"]} @{liberado["inicio"]} +{liberado["tamanho"]}B'
        if uniu_anterior or uniu_posterior:
            mensagem += f' (coalescência: buraco @{buraco.inicio} +{buraco.tamanho}B)'

        return {
            'ok': True,
            'tipo': 'free',
            'liberado': liberado,
            'buraco': buraco.resumo(),
            'uniu_anterior': uniu_anterior,
            'uniu_posterior': uniu_posterior,
            'mensagem': mensagem,
        }

    def defrag(self, opcao):
        blocos = self.alocados()
        n = len(blocos)
        total_usado = sum(b.tamanho for b in blocos)

        def posicoes(k):
            """Novos endereços: os k primeiros colados no início e os demais colados no fim."""
            enderecos = []
            endereco = 0
            for j, b in enumerate(blocos):
                if j == k:
                    endereco = self.tamanho - (total_usado - endereco)  # pula o buraco único
                enderecos.append(endereco)
                endereco += b.tamanho
            return enderecos

        def custo(k):
            return sum(b.tamanho for b, novo in zip(blocos, posicoes(k)) if novo != b.inicio)

        if opcao == 'init':
            k = 0
        elif opcao == 'end':
            k = n
        else:
            k = 0
            for c in range(1, n + 1):
                if custo(c) <= custo(k):  # empate: vale o maior k
                    k = c

        novos = posicoes(k)
        movidos = [
            {'id': b.id, 'tamanho': b.tamanho, 'de': b.inicio, 'para': novo}
            for b, novo in zip(blocos, novos) if novo != b.inicio
        ]

        if self.regiao is not None:
            # Os primeiros k blocos vão para a esquerda e os demais para a direita.
            # Cada grupo começa pela extremidade para preservar as origens ainda em uso.
            for mov in movidos:
                if mov['para'] < mov['de']:
                    self.regiao.mover(mov['para'], mov['de'], mov['tamanho'])
            for mov in reversed(movidos):
                if mov['para'] > mov['de']:
                    self.regiao.mover(mov['para'], mov['de'], mov['tamanho'])

        # Nova lista: k blocos, buraco único (se houver espaço livre) e os demais blocos
        lista = [Bloco(novo, b.tamanho, b.id) for b, novo in zip(blocos, novos)]
        livre = self.tamanho - total_usado
        if livre > 0:
            inicio_buraco = lista[k - 1].fim if k > 0 else 0
            lista.insert(k, Bloco(inicio_buraco, livre))
        self.blocos = lista
        self.ponteiro = 0

        memoria_deslocada = sum(m['tamanho'] for m in movidos)
        mensagem = (f'Defrag {opcao.upper()}: blocos movidos: {len(movidos)} '
                    f'| memória deslocada: {memoria_deslocada} B')
        if opcao == 'opt':
            mensagem += f' | k={k}'

        return {'ok': True, 'tipo': 'defrag', 'opcao': opcao, 'k': k,
                'movidos': movidos, 'bytes': memoria_deslocada, 'mensagem': mensagem}

    # ---------- estado (usado pelo Voltar da simulação visual) ----------

    def estado(self):
        return {
            'iniciada': self.iniciada,
            'tamanho': self.tamanho,
            'blocos': [asdict(b) for b in self.blocos],
            'proximo_id': self.proximo_id,
            'ponteiro': self.ponteiro,
        }

    def restaurar(self, estado):
        if self.paginas is not None:
            raise RuntimeError('O histórico visual guarda metadados, sem cópia dos bytes mapeados.')
        self.iniciada = estado['iniciada']
        self.tamanho = estado['tamanho']
        self.blocos = [Bloco(**b) for b in estado['blocos']]
        self.proximo_id = estado['proximo_id']
        self.ponteiro = estado['ponteiro']

    # ---------- interpretação de comandos (mesma sintaxe na CLI e nos roteiros) ----------

    def executar(self, linha):
        partes = linha.split()
        cmd = partes[0].lower()
        args = partes[1:]

        def erro(mensagem):
            return {'ok': False, 'tipo': 'erro', 'mensagem': mensagem}

        def inteiro(posicao):
            texto = args[posicao] if posicao < len(args) else ''
            return int(texto) if texto.isascii() and texto.isdigit() else None

        def texto(posicao):
            return args[posicao].lower() if posicao < len(args) else ''

        if cmd != 'init' and not self.iniciada:
            return erro('Erro: a memória ainda não foi iniciada (use init <tamanho>)')

        if cmd == 'init':
            tamanho = inteiro(0)
            if not tamanho:
                return erro('Uso: init <tamanho> (tamanho inteiro maior que 0)')
            return self.init(tamanho)

        if cmd == 'alloc':
            tamanho, alg = inteiro(0), texto(1)
            if not tamanho or alg not in ALGORITMOS:
                return erro('Uso: alloc <tamanho> <first|best|worst|next>')
            return self.alloc(tamanho, alg)

        if cmd == 'freeid':
            id_bloco = inteiro(0)
            return erro('Uso: freeid <id>') if id_bloco is None else self.free_id(id_bloco)

        if cmd == 'freeaddr':
            endereco = inteiro(0)
            return erro('Uso: freeaddr <endereço>') if endereco is None else self.free_addr(endereco)

        if cmd == 'defrag':
            opcao = texto(0)
            if opcao not in OPCOES_DEFRAG:
                return erro('Uso: defrag <init|end|opt>')
            return self.defrag(opcao)

        if cmd in ('show', 'stats'):
            return {'ok': True, 'tipo': cmd}

        return erro(f'Comando desconhecido: {cmd}')


def ler_roteiro(texto, ignorar_show_stats=False):
    """Devolve as linhas do roteiro que viram passos.

    Linhas em branco e comentários (#) são ignorados. Na simulação visual,
    show e stats também são ignorados, pois a tela já mostra tudo.
    """
    linhas = [l.strip() for l in texto.splitlines()]
    linhas = [l for l in linhas if l and not l.startswith('#')]
    if ignorar_show_stats:
        linhas = [l for l in linhas if l.split()[0].lower() not in ('show', 'stats')]
    return linhas
