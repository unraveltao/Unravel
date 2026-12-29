#include <stdint.h>
uint64_t sat_add32(uint32_t rdi, uint32_t rsi) {
    uint32_t v1 = rdi + rsi;
    return (uint64_t)(v1 < rdi ? 0xffffffff : v1);
}
uint64_t mutant_wrap32(uint32_t a,uint32_t b){return (uint32_t)(a+b);}
