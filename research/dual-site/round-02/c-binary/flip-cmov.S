# Self-authored benign SysV x86-64 saturating uint32 addition.
.text
.globl sat_add32
.type sat_add32,@function
sat_add32:
  mov %edi, %eax
  add %esi, %eax
  mov $-1, %edx
  cmovnc %edx, %eax
  ret
.size sat_add32, .-sat_add32
.globl unsupported_mul32
.type unsupported_mul32,@function
unsupported_mul32:
  mov %edi, %eax
  imul %esi,%eax
  ret
.size unsupported_mul32, .-unsupported_mul32
.section .note.GNU-stack,"",@progbits
