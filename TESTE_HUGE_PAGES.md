# Como testar e comparar Huge Pages

O teste executa o mesmo simulador com dois mapeamentos de memória real. O modo `normal` usa `MADV_NOHUGEPAGE`. O modo `huge` usa Transparent Huge Pages (THP) do Linux, solicitadas com `MADV_HUGEPAGE`. O programa lê `AnonHugePages` em `/proc/self/smaps` para confirmar o resultado. A comparação falha se o modo normal tiver THP ou se a região do modo `huge` não estiver inteiramente coberta por THP. [Documentação do kernel Linux](https://docs.kernel.org/admin-guide/mm/transhuge.html)

## Executar no Linux

Na pasta `SO_memoria`, use Linux com suporte a THP, Python 3.8 ou mais recente e um compilador C disponível como `cc`. O benchmark compila `percurso.c` em um diretório temporário.

```bash
python3 benchmark.py
```

O padrão é 128 MiB por modo, 24 voltas por amostra e 5 amostras por modo. Para mudar a carga ou o algoritmo de alocação, use, por exemplo:

```bash
python3 benchmark.py --mib 256 --voltas 32 --repeticoes 7 --alg best
```

## Executar no Mac com Docker Desktop

Com o Docker Desktop iniciado, rode na pasta `SO_memoria`:

```bash
docker run --rm --mount "type=bind,source=$PWD,target=/trabalho,readonly" \
  -w /trabalho python:3.13-bookworm python benchmark.py
```

O contêiner usa o kernel Linux da máquina virtual do Docker Desktop. Se o ambiente não conseguir formar as Huge Pages, use outro ambiente Linux com THP disponível, como o do laboratório. Para checar o suporte no Linux, rode:

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/hpage_pmd_size
```

## O que o teste mede

1. Em cada modo, o simulador cria a memória e aloca quatro blocos com a política pedida. O teste grava dentro dos blocos um ciclo de endereços em ordem pseudoaleatória, com um endereço por página base e a mesma semente nos dois modos.
2. Depois de um aquecimento, o código em C percorre o ciclo. Cada leitura descobre o endereço da próxima. O tempo inclui esse percurso, com a mesma quantidade de leituras nos dois modos. Preparação, compilação e impressão ficam fora da medição.
3. O teste alterna qual modo roda primeiro a cada repetição e imprime as amostras, a mediana, a quantidade de memória efetivamente em Huge Pages e a aceleração.

## Como apresentar o resultado

- Confira `AnonHugePages: 0 KiB` no modo normal e um valor correspondente a toda a região mapeada no modo Huge Pages. A região é arredondada para um múltiplo do tamanho das Huge Pages quando necessário.
- Mostre os dois tempos medianos. A aceleração é `tempo normal / tempo huge`. Por exemplo, **120 ms ÷ 80 ms = 1,50×**, com uma redução de **33,3%** no tempo. Esses valores são ilustrativos. Use os valores da sua execução.
- Se a aceleração for menor que `1×`, Huge Pages foram mais lentas naquele teste. Apresente o resultado medido. Para testar outra carga, aumente `--mib` e compare novamente os dois modos sob as mesmas condições.

Em uma execução no Docker Desktop com os parâmetros padrão, o modo normal teve mediana de **31,880 ms** e o modo Huge Pages teve **28,106 ms**. O teste confirmou **0 KiB** e **131072 KiB** em `AnonHugePages`, respectivamente. Nessa execução, a redução foi de **11,8%**.

## Testar o simulador pelo terminal

Os roteiros da CLI também aceitam os dois modos no Linux. As estatísticas de `show` e `stats` indicam o modo e quanto o kernel mapeou com Huge Pages.

```bash
python3 cli.py --paginas normal roteiros/exemplo-enunciado.cmd
python3 cli.py --paginas huge roteiros/exemplo-enunciado.cmd
```
