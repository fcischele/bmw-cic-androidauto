/* Program start for the QNX 6.3 loader (ldqnx.so.2): stack = argc, argv..., 0, envp..., 0, auxv; r0 = the loader's
 * exit function. Double precision, denormals as zero, as Momentics' programs. */
    .text
    .global _start
    .type _start, @function
_start:
    mov.l   .Lfpscr, r1
    lds     r1, fpscr
    mov.l   r0, @-r15           ! 5th argument of _init_libc
    mov.l   @(4,r15), r4        ! argc
    mov     r15, r5
    add     #8, r5              ! argv
    mov     r4, r6
    shll2   r6
    add     r5, r6
    add     #4, r6              ! envp
    mov     r6, r7
1:  mov.l   @r7, r1
    tst     r1, r1
    bf/s    1b
     add    #4, r7              ! auxv: after envp's 0
    mov     r4, r10
    mov     r5, r11
    mov     r6, r12
    mov.l   .Linit, r0
    jsr     @r0
     nop
    mov     r10, r4
    mov     r11, r5
    mov     r12, r6
    mov.l   .Lmain, r0
    jsr     @r0
     nop
    mov     r0, r4
    mov.l   .Lexit, r0
    jmp     @r0
     nop
    .align 2
.Lfpscr: .long 0x000c0000
.Linit: .long _init_libc
.Lmain: .long main
.Lexit: .long exit
    .size _start, .-_start
