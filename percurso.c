#include <stddef.h>
#include <stdint.h>

/* Cada leitura determina o byte da próxima, na mesma região do simulador. */
size_t percorrer(const unsigned char *base, size_t posicao, size_t acessos)
{
    for (size_t i = 0; i < acessos; ++i) {
        const volatile uint64_t *proxima = (const volatile uint64_t *)(base + posicao);
        posicao = (size_t)*proxima;
    }
    return posicao;
}
