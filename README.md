# Simulador de Alocação de Memória

Trabalho prático de Sistemas Operacionais. O simulador representa a gerência de memória de um sistema operacional: alocação e liberação de blocos com os algoritmos First Fit, Best Fit, Worst Fit e Next Fit, coalescência de buracos, compactação (defrag) e estatísticas de fragmentação externa.

Todo o simulador é escrito em Python e tem duas formas de uso, que compartilham o mesmo núcleo (`memoria.py`):

- CLI (linha de comando);
- simulação visual passo a passo, aberta no navegador.

## Requisitos

- Python 3.8 ou mais recente.
- Um navegador atual (Chrome, Edge ou Firefox) para a simulação visual.

Não há bibliotecas para instalar: só a biblioteca padrão do Python é usada.

O trabalho prático de Huge Pages usa o mesmo simulador, com dois modos de mapeamento no Linux. Veja o [enunciado e a adaptação](HUGE_PAGES.md) e o [guia para executar e comparar os testes](TESTE_HUGE_PAGES.md).

## Estrutura

```
alocacao-memoria/
├── memoria.py            núcleo: estrutura da memória e algoritmos
├── cli.py                interface de linha de comando
├── visual.py             servidor local da simulação visual
├── web/
│   ├── index.html        página da simulação
│   ├── style.css         aparência
│   └── app.js            desenho da tela e controles
├── roteiros/             roteiros de exemplo (.cmd)
├── README.md
└── DOCUMENTACAO.md       decisões de implementação
```

Nos comandos abaixo, use `python` no Windows e `python3` no Linux/macOS, se for o caso.

## Como executar a CLI

Modo interativo:

```
python cli.py
```

Exemplo de sessão:

```
> init 64
> alloc 10 first
> alloc 8 first
> freeid 2
> alloc 6 best
> show
```

Para executar um roteiro na CLI, passe o arquivo como argumento. Cada comando é exibido antes da sua saída:

```
python cli.py roteiros/exemplo-enunciado.cmd
```

### Comandos

| Comando | Descrição |
|---|---|
| `init <tamanho>` | cria a memória com um único bloco livre (reinicia ids e ponteiro do Next Fit) |
| `alloc <tamanho> <first\|best\|worst\|next>` | aloca um bloco com o algoritmo escolhido |
| `freeid <id>` | libera o bloco pelo id |
| `freeaddr <endereço>` | libera o bloco que começa no endereço |
| `show` | mapa da memória, blocos ativos e estatísticas |
| `stats` | apenas as estatísticas |
| `defrag <init\|end\|opt>` | compacta a memória |
| `ajuda` | lista os comandos |
| `sair` | encerra |

No mapa do `show`, a primeira linha mostra o uso físico (`#` ocupado, `.` livre) e a segunda mostra o id de cada bloco. Ids de 1 a 9 aparecem como dígitos e, a partir do 10, como letras (A = 10, B = 11, ...). Memórias maiores que 64 bytes são exibidas em faixas de 64 bytes, com o endereço inicial de cada faixa.

## Como executar a simulação visual

1. Na pasta do projeto, execute:

   ```
   python visual.py
   ```

   O navegador abre sozinho em `http://127.0.0.1:8000`. Se não abrir, copie o endereço exibido no terminal. Para encerrar, pressione Ctrl+C no terminal.

2. Carregue um roteiro de uma destas formas:
   - digitando os comandos na aba Editar, na lateral, e clicando em Executar roteiro (ou Ctrl+Enter);
   - botão Abrir roteiro, escolhendo um arquivo `.cmd` ou `.txt`;
   - arrastando o arquivo para a página;
   - escolhendo um roteiro da pasta `roteiros/` no menu Exemplos.

3. Use os controles:

| Controle | Atalho | Função |
|---|---|---|
| Avançar | seta direita | executa o próximo comando |
| Voltar | seta esquerda | desfaz o último passo (restaura ids e ponteiro) |
| Reproduzir / Pausar | espaço | avança sozinho a cada x segundos |
| Reiniciar | R | volta ao estado anterior ao primeiro comando |
| Intervalo | | tempo entre passos na reprodução, aceita decimais como 0,5 |

Também é possível clicar em um passo da lista do roteiro para ir direto até ele.

A lateral tem duas abas. Em Passos fica a lista de comandos do roteiro, com o passo atual destacado. Em Editar fica o texto do roteiro: ao abrir um arquivo ou exemplo, o conteúdo aparece ali e pode ser alterado e executado de novo. O botão Salvar .cmd baixa o roteiro digitado como arquivo.

O seletor Algoritmo dos alloc, na lateral, permite repetir o mesmo roteiro trocando o algoritmo de todos os `alloc` (First, Best, Worst ou Next), o que facilita a comparação entre eles. Na opção "como no roteiro" (padrão), cada `alloc` usa o algoritmo escrito na sua própria linha.

### O que a tela mostra

- Mapa da memória antes e depois do passo, com escala de endereços, cada bloco com cor própria (id, endereço e tamanho) e buracos hachurados.
- No `alloc`: os buracos examinados, numerados na ordem da busca, o buraco escolhido e o bloco criado.
- No `freeid`/`freeaddr`: o bloco liberado e o buraco resultante da coalescência.
- No `defrag`: os blocos movidos, nas posições antiga e nova.
- A marca do ponteiro da última alocação (usado pelo Next Fit).
- Comando atual, número do passo, mensagem de sucesso ou erro, estatísticas, tabela de blocos ativos e uma explicação em texto do passo.

## Formato do roteiro

Um comando por linha, com a mesma sintaxe da CLI. Linhas em branco e linhas iniciadas por `#` são ignoradas. Na simulação visual, `show` e `stats` também são ignorados, pois a tela já mostra o mapa e as estatísticas. Exemplo (`roteiros/exemplo-nextfit.cmd`):

```
# exemplo do Next Fit
init 32
alloc 8 next
alloc 8 next
alloc 8 next
freeid 1
alloc 4 next
alloc 6 next
```

Roteiros incluídos:

| Arquivo | Conteúdo |
|---|---|
| `exemplo-enunciado.cmd` | sessão interativa do enunciado, termina com `show` |
| `exemplo-nextfit.cmd` | exemplo do Next Fit do enunciado |
| `exemplo-defrag.cmd` | exemplo de defrag do enunciado |
| `comparacao-algoritmos.cmd` | cenário em que os quatro algoritmos escolhem buracos diferentes |
