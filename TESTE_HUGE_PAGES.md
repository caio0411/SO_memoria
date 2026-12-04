# Huge Pages — guia de teste e apresentação

O teste executa o mesmo simulador com dois mapeamentos de memória real. O modo `normal` usa `MADV_NOHUGEPAGE`. O modo `huge` usa Transparent Huge Pages (THP) do Linux, solicitadas com `MADV_HUGEPAGE`. O programa lê `AnonHugePages` em `/proc/self/smaps` para confirmar o resultado. A comparação falha se o modo normal tiver THP ou se a região do modo `huge` não estiver inteiramente coberta por THP. [Documentação do kernel Linux](https://docs.kernel.org/admin-guide/mm/transhuge.html)

## Roteiro de apresentação

1. **Explique a mudança.** “O trabalho anterior guardava uma lista de blocos. Agora o simulador também pode mapear uma região de memória real, com páginas comuns ou Huge Pages. Os algoritmos continuam escolhendo o espaço de cada bloco.”
2. **Rode o benchmark.** Na pasta `SO_memoria`, use o comando do seu sistema abaixo. Uma execução mede os dois modos. Para apresentar, basta usar o terminal.
3. **Mostre a saída.** Aponte para `AnonHugePages`, leia os dois tempos medianos e diga a diferença percentual que apareceu na sua execução.
4. **Deixe os arquivos à mão.** Abra `memoria.py`, `regiao.py` e `benchmark.py` para mostrar o fluxo se pedirem. A seção “Onde mostrar a mudança no código” indica os trechos.

Antes da apresentação, rode uma vez na máquina da demonstração, com os parâmetros que vai usar. Se estiver usando Docker, essa primeira execução também verifica se a imagem está disponível.

## Executar no Linux

Na pasta `SO_memoria`, use Linux com suporte a THP, Python 3.8 ou mais recente e um compilador C disponível como `cc`. O benchmark compila `percurso.c` em um diretório temporário.

```bash
python3 benchmark.py
```

## Executar no Mac com Docker Desktop

Com o Docker Desktop iniciado, rode na pasta `SO_memoria`:

```bash
docker run --rm --mount "type=bind,source=$PWD,target=/trabalho,readonly" \
  -w /trabalho python:3.13-bookworm python benchmark.py
```

## Executar no Windows com Docker Desktop

Com o Docker Desktop aberto e configurado para contêineres Linux, abra o PowerShell na pasta `SO_memoria`. O comando usa a mesma imagem Linux testada no Mac. A execução em Windows ainda precisa ser verificada na máquina da apresentação.

```powershell
docker run --rm `
  --mount "type=bind,source=$($PWD.Path),target=/trabalho,readonly" `
  -w /trabalho python:3.13-bookworm python benchmark.py
```

## Alterar as entradas do benchmark

| Argumento | O que controla | Padrão |
|---|---|---|
| `--mib` | Tamanho da região por modo, em MiB | `128` |
| `--voltas` | Percursos completos por amostra | `24` |
| `--repeticoes` | Amostras medidas por modo | `5` |
| `--alg` | Política de alocação (`first`, `best`, `worst`, `next`) | `first` |

```bash
python3 benchmark.py --mib 256 --voltas 32 --repeticoes 7 --alg best
```

No Docker, acrescente os argumentos após `benchmark.py`. Para mostrar o efeito do tamanho da região, experimente `--mib 64` e `--mib 256` em execuções separadas, mantendo os outros argumentos iguais. O benchmark gera sua própria sequência de acessos. Para editar comandos `alloc`, `freeid` ou `defrag`, use um roteiro `.cmd` com a CLI.

## Se o mapeamento falhar

Se o ambiente não conseguir formar as Huge Pages, use um Linux com THP disponível, como o do laboratório. No Linux, estes comandos mostram a configuração e o tamanho das páginas grandes:

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/hpage_pmd_size
```

## O que o teste mede

1. Em cada modo, o simulador cria a memória e aloca quatro blocos com a política pedida. O teste grava dentro dos blocos um ciclo de endereços em ordem pseudoaleatória, com um endereço por página base e a mesma semente nos dois modos.
2. Depois de um aquecimento, o código em C percorre o ciclo. Cada leitura descobre o endereço da próxima. O tempo inclui esse percurso, com a mesma quantidade de leituras nos dois modos. Preparação, compilação e impressão ficam fora da medição.
3. O teste alterna qual modo roda primeiro a cada repetição e imprime as amostras, a mediana, a quantidade de memória efetivamente em Huge Pages e a aceleração.

**Por que pode ficar mais rápido?** O TLB guarda traduções de endereços usadas pela CPU. Com uma página de 2 MiB, uma tradução pode cobrir a mesma faixa que 512 páginas de 4 KiB. Isso pode reduzir falhas no TLB durante os acessos espalhados do teste. Os tamanhos dependem da máquina e aparecem na saída. [Documentação do kernel Linux sobre THP](https://docs.kernel.org/admin-guide/mm/transhuge.html)

## Como apresentar o resultado

- Confira `AnonHugePages: 0 KiB` no modo normal e um valor correspondente a toda a região mapeada no modo Huge Pages. A região é arredondada para um múltiplo do tamanho das Huge Pages quando necessário.
- Mostre os dois tempos medianos. A aceleração é `tempo normal / tempo huge`. A redução percentual é `(tempo normal − tempo huge) / tempo normal × 100`. Use os valores que saírem na sua execução.
- Se a aceleração for menor que `1×`, Huge Pages foram mais lentas naquele teste. Apresente o resultado medido. Para testar outra carga, aumente `--mib` e compare novamente os dois modos sob as mesmas condições.

Em uma execução no Docker Desktop com os parâmetros padrão, o modo normal teve mediana de **31,880 ms** e o modo Huge Pages teve **28,106 ms**. O teste confirmou **0 KiB** e **131072 KiB** em `AnonHugePages`, respectivamente. Nessa execução, a redução foi de **11,8%**.

## Onde mostrar a mudança no código

- **[`memoria.py`](memoria.py)**. `init()` cria a região mapeada quando o modo é informado. `alloc()` usa a mesma lógica para escolher o buraco, e `bloco.inicio` é a posição dos dados dentro da região. `defrag()` também move os bytes dos blocos que mudam de endereço.
- **[`regiao.py`](regiao.py)**. `RegiaoMapeada` usa `mmap`, solicita o tipo de página e confirma o mapeamento com `bytes_huge()`.
- **[`benchmark.py`](benchmark.py)** e **[`percurso.c`](percurso.c)**. `preparar()` grava a sequência de acessos, `comparar()` mede os dois modos e `percorrer()` executa as leituras cronometradas.

## Testar o simulador pelo terminal

Os roteiros da CLI também aceitam os dois modos no Linux. As estatísticas de `show` e `stats` indicam o modo e quanto o kernel mapeou com Huge Pages.

```bash
python3 cli.py --paginas normal roteiros/exemplo-enunciado.cmd
python3 cli.py --paginas huge roteiros/exemplo-enunciado.cmd
```
