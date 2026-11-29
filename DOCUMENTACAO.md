# Documentação: decisões de implementação

## Linguagem e organização

O simulador foi escrito em Python, usando apenas a biblioteca padrão. Toda a lógica (algoritmos, liberação, defrag, estatísticas e o histórico de passos da simulação visual) está em Python. A interface visual é uma página web servida pelo próprio Python: essa escolha permite uma tela mais agradável e fácil de usar do que as bibliotecas gráficas da biblioteca padrão, sem exigir instalação de nada. A página apenas desenha os estados que o Python calcula.

| Arquivo | Responsabilidade |
|---|---|
| `memoria.py` | classes `Bloco` e `Memoria`: estrutura de dados, algoritmos de alocação, liberação, defrag, estatísticas, interpretação de comandos e leitura de roteiros |
| `cli.py` | leitura de comandos do teclado ou de um roteiro e impressão do mapa e das estatísticas em texto |
| `visual.py` | servidor HTTP local; executa o roteiro inteiro e devolve o histórico de estados para a página |
| `web/app.js` | navegação entre os passos (avançar, voltar, reproduzir, reiniciar) e desenho da tela |
| `web/index.html` e `web/style.css` | estrutura e aparência da página |

## Estrutura de cada bloco

Cada bloco de memória, livre ou alocado, é um objeto da classe `Bloco` (um `dataclass`):

| Campo | Significado |
|---|---|
| `inicio` | endereço inicial do bloco |
| `tamanho` | tamanho em bytes |
| `id` | identificador do bloco alocado; `None` quando o bloco é um buraco livre |

Também há duas propriedades auxiliares: `livre` (verdadeiro quando `id` é `None`) e `fim` (`inicio + tamanho`, ou seja, o endereço logo após o bloco). Como não há alinhamento nem fragmentação interna, o espaço usado de um bloco é igual ao seu tamanho, por isso não existe um campo separado para "usado".

## Classe Memoria

| Atributo | Descrição |
|---|---|
| `tamanho` | tamanho total da memória |
| `blocos` | lista de blocos ordenada por endereço, cobrindo toda a memória sem lacunas |
| `proximo_id` | próximo id a ser usado; só aumenta, nunca reaproveita ids |
| `ponteiro` | endereço logo após o último bloco alocado (Next Fit) |
| `iniciada` | indica se `init` já foi executado |

A memória é representada por uma lista de blocos (e não por um vetor de bytes) porque todas as operações trabalham com regiões contíguas: encontrar buracos, dividir um buraco, unir buracos vizinhos e mover blocos. A lista fica sempre ordenada por endereço, o que deixa a ordem de busca do First Fit e o desempate pelo menor endereço automáticos. O mapa de bytes (`#`, `.` e ids) é gerado a partir dessa lista apenas na hora de exibir.

| Método | O que faz |
|---|---|
| `init(tamanho)` | cria a lista com um único buraco e zera ids e ponteiro |
| `alloc(tamanho, alg)` | escolhe o buraco conforme o algoritmo, divide e registra o bloco |
| `free_id(id)` e `free_addr(endereco)` | localizam o bloco e chamam `_liberar` |
| `_liberar(i)` | marca o bloco como livre e une com os buracos vizinhos |
| `defrag(opcao)` | compacta a memória (INIT, END ou OPT) e calcula blocos movidos e bytes deslocados |
| `stats()` | calcula ocupado, livre, número de buracos, maior buraco e uso efetivo |
| `estado()` e `restaurar(estado)` | copiam e restauram o estado completo da memória |
| `executar(linha)` | interpreta uma linha de comando, valida os argumentos e chama o método certo |

Cada operação devolve um dicionário de resultado (`ok`, `tipo`, `mensagem` e dados extras, como buracos examinados ou blocos movidos). A CLI usa apenas a mensagem; a simulação visual usa os dados extras para destacar o que mudou na tela.

## Algoritmos de alocação

Todos colocam o bloco no início do buraco escolhido; a sobra continua livre.

- First Fit: percorre os buracos em ordem crescente de endereço e usa o primeiro em que o bloco cabe.
- Best Fit: examina todos os buracos e usa o menor em que o bloco cabe.
- Worst Fit: examina todos os buracos e usa o maior, desde que o bloco caiba.
- Next Fit: a busca começa no primeiro buraco cujo fim é maior que o ponteiro, segue em ordem de endereço e, ao chegar ao fim, continua do início até esgotar os buracos. Na implementação, a lista de buracos é "girada" (`buracos[i:] + buracos[:i]`) para começar nesse buraco e depois é percorrida como no First Fit.

Nos empates do Best e do Worst Fit, a comparação estrita (`<` ou `>`) mantém o primeiro buraco encontrado, que é o de menor endereço.

Se nenhum buraco comporta o pedido, a memória não é alterada, nenhum id é consumido e é exibida a mensagem `Erro: sem espaço contíguo para N bytes (livre total: X, maior buraco: Y)`.

O ponteiro é atualizado para o fim do novo bloco a cada alocação bem-sucedida, seguindo a definição do enunciado ("endereço logo após o último bloco alocado"). Liberações e alocações que falham não alteram o ponteiro; `init` e `defrag` o colocam em 0.

## Liberação e coalescência

`freeid` procura o bloco pelo id e `freeaddr` procura um bloco alocado que comece exatamente no endereço dado. Se não encontrar, é exibido um erro e nada muda. Ao liberar, o bloco vira buraco e, como a lista é ordenada, basta olhar o vizinho anterior e o posterior: se forem buracos, os tamanhos são somados e os blocos excedentes saem da lista.

## Defrag

Os blocos alocados são considerados na ordem atual de endereço (a ordem relativa e os ids são mantidos). A função interna `posicoes(k)` calcula os novos endereços quando os k primeiros blocos ficam colados no início e os demais colados no fim. Com isso as três opções viram casos de um mesmo cálculo:

| Opção | k usado |
|---|---|
| INIT | k = 0 (todos os blocos no fim, espaço livre no início) |
| END | k = n (todos os blocos no início, espaço livre no fim) |
| OPT | k de 0 a n com menor custo; no empate, o maior k |

O custo de um k é a soma dos tamanhos dos blocos cujo endereço inicial muda. Depois de escolher k, a lista é reconstruída com os blocos nas novas posições e um único buraco entre o bloco k e o bloco k+1. São exibidos o número de blocos movidos e a memória deslocada; na opção OPT também o k escolhido.

## CLI

`cli.py` lê comandos com `input()`. Quando recebe um arquivo como argumento, executa o roteiro linha a linha, mostrando cada comando antes da saída. O `show` monta duas linhas por faixa de 64 bytes: uso físico (`#`/`.`) e id de cada byte. Para que cada byte ocupe um único caractere, ids acima de 9 são mostrados como letras (A = 10, ..., Z = 35, e depois a sequência recomeça).

## Simulação visual

`visual.py` usa `http.server` para servir a pasta `web/` e responder a duas rotas:

| Rota | Função |
|---|---|
| `GET /api/exemplos` | lista os roteiros da pasta `roteiros/` |
| `POST /api/simular` | recebe o texto do roteiro (e, opcionalmente, um algoritmo para todos os `alloc`) e devolve os passos e o histórico |

O controle de passos usa um histórico de estados (padrão Memento). A função `simular` executa o roteiro inteiro e guarda, para cada passo, uma cópia do estado da memória (`estado()`), as estatísticas e o resultado do comando. `historico[0]` é o estado antes do primeiro comando. Com isso:

- Avançar e Voltar apenas mudam o índice do passo exibido, o que restaura exatamente blocos, ids e ponteiro;
- Reiniciar volta ao índice 0;
- Executar roteiro (aba Editar) envia o texto digitado para a mesma rota usada pelos arquivos, então um roteiro digitado e um roteiro aberto de arquivo são tratados da mesma forma;
- Reproduzir usa um temporizador com o intervalo informado (vírgula ou ponto decimal), para ao fim do roteiro e é pausado por qualquer ação manual.

Para cada passo são desenhados dois mapas. O mapa "antes" mostra os buracos examinados (numerados na ordem da busca) e o escolhido, o bloco liberado ou as posições antigas dos blocos movidos. O mapa "depois" mostra o bloco criado, o buraco resultante da coalescência ou as novas posições dos blocos. A cor de cada bloco é derivada do id (matiz variando em passos de 137,5 graus), o que dá cores bem distintas para ids próximos.
