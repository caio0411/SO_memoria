"""Simulação visual passo a passo.

Sobe um servidor local (só biblioteca padrão) e abre a interface no navegador.
Toda a simulação é feita aqui em Python; a página (pasta web/) apenas desenha
os estados que este servidor devolve.

Uso: python visual.py
"""

import json
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from memoria import ALGORITMOS, Memoria, ler_roteiro

PASTA = Path(__file__).parent
PASTA_WEB = PASTA / 'web'
PASTA_ROTEIROS = PASTA / 'roteiros'
PORTA = 8000


def trocar_algoritmo(passos, alg):
    """Repete o roteiro trocando o algoritmo de todos os alloc."""
    if alg not in ALGORITMOS:
        return passos
    novos = []
    for linha in passos:
        partes = linha.split()
        if partes[0].lower() == 'alloc':
            partes = partes[:2] + [alg] + partes[3:]
        novos.append(' '.join(partes))
    return novos


def simular(texto, alg=''):
    """Executa o roteiro inteiro e guarda uma cópia do estado a cada passo.

    historico[i] é o estado depois de i passos; historico[0] é o estado
    antes do primeiro comando. O Voltar da interface só precisa recuar o índice.
    """
    passos = trocar_algoritmo(ler_roteiro(texto, ignorar_show_stats=True), alg)
    memoria = Memoria()
    historico = [{'estado': memoria.estado(), 'stats': None, 'resultado': None}]
    for linha in passos:
        resultado = memoria.executar(linha)
        historico.append({
            'estado': memoria.estado(),
            'stats': memoria.stats() if memoria.iniciada else None,
            'resultado': resultado,
        })
    return {'passos': passos, 'historico': historico}


def exemplos():
    return [{'nome': arq.stem, 'texto': arq.read_text(encoding='utf-8')}
            for arq in sorted(PASTA_ROTEIROS.glob('*.cmd'))]


class Servidor(SimpleHTTPRequestHandler):
    def enviar_json(self, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path == '/api/exemplos':
            return self.enviar_json(exemplos())
        super().do_GET()  # arquivos da pasta web/

    def do_POST(self):
        if self.path != '/api/simular':
            return self.send_error(404)
        tamanho = int(self.headers.get('Content-Length', 0))
        pedido = json.loads(self.rfile.read(tamanho) or b'{}')
        self.enviar_json(simular(pedido.get('texto', ''), pedido.get('alg', '')))

    def log_message(self, *args):
        pass  # não polui o terminal com cada requisição


def main():
    handler = partial(Servidor, directory=str(PASTA_WEB))
    try:
        servidor = ThreadingHTTPServer(('127.0.0.1', PORTA), handler)
    except OSError:
        servidor = ThreadingHTTPServer(('127.0.0.1', 0), handler)  # porta ocupada: usa qualquer livre

    url = f'http://127.0.0.1:{servidor.server_port}'
    print(f'Simulação visual em {url}')
    print('Pressione Ctrl+C para encerrar.')
    webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print('\nEncerrado.')


if __name__ == '__main__':
    main()
