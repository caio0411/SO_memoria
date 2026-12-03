# Trabalho 2 prático — Gerenciamento de Memória com Huge Pages

## O que o enunciado pede

Adaptar o simulador de alocação de memória do Trabalho 2 teórico (`SO_memoria`) para usar Huge Pages. Preparar um teste e imprimir os tempos de execução com páginas comuns e com Huge Pages. Na apresentação, executar os dois modos, mostrar a diferença medida e ter o código disponível.

## O que muda no simulador

O simulador atual representa a memória com uma lista de blocos. Cada bloco guarda o endereço inicial, o tamanho e o identificador da alocação. Por exemplo, `init 64` registra um intervalo livre de 64 bytes na simulação. [Código do simulador](memoria.py)

A adaptação mantém as políticas First Fit, Best Fit, Worst Fit e Next Fit e acrescenta uma região de memória real. O endereço inicial de cada bloco serve como posição nessa região, onde o teste lê e escreve dados. A região tem dois modos de mapeamento, com páginas comuns ou com Huge Pages. O tamanho da página é uma característica do mapeamento feito pelo sistema operacional. O simulador continua decidindo o tamanho e a posição dos blocos. [Mapeamento](regiao.py) · [Guia de teste](TESTE_HUGE_PAGES.md)

Huge Pages são páginas maiores que as páginas comuns do sistema. Em Linux x86, tamanhos típicos são 4 KiB para uma página comum e 2 MiB para uma Huge Page. Uma página maior permite que uma entrada do TLB, o cache de traduções de endereços da CPU, cubra uma região maior. Isso pode reduzir o custo de acessar regiões grandes de memória. [Documentação do kernel Linux](https://docs.kernel.org/admin-guide/mm/hugetlbpage.html)

## Como comparar os dois modos

1. Usar a mesma máquina, o mesmo tamanho de região, o mesmo algoritmo de alocação e a mesma sequência de operações nos dois modos.
2. Ler e escrever em posições espalhadas por uma região grande. Percorrer apenas a lista de blocos mede principalmente o custo da lógica de alocação do simulador.
3. Confirmar que cada região foi mapeada com o tipo de página esperado. Se o modo Huge Pages não conseguir usar páginas grandes, registrar a falha em vez de apresentar aquele tempo como resultado desse modo.
4. Cronometrar o mesmo trecho nos dois modos, fora da interface visual. Repetir o teste e imprimir os tempos e a diferença observada. O ganho depende da carga de trabalho e deve vir dos resultados medidos.
