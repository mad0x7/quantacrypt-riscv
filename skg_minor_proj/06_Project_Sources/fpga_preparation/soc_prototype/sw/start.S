/* SPDX-License-Identifier: MIT
 * Prototype: vectors at zero, reset at 0x80; restores data and measures stack.
 */
.section .vectors,"ax",@progbits
.option push
.option norvc
.global _vectors
_vectors:
.rept 32
  j trap_entry
.endr
.global _reset
_reset:
  j _start
.option pop

.section .text.start,"ax",@progbits
.global _start
_start:
  .option push
  .option norelax
  la gp, __global_pointer$
  .option pop
  la sp, __stack_top
  la t0, _vectors
  csrw mtvec, t0
  csrw mie, zero
  csrw mstatus, zero
  /* Enable mcycle/minstret; Ibex implements mcountinhibit at CSR 0x320. */
  csrw 0x320, zero
  la t0, __data_load
  la t1, __data_start
  la t2, __data_end
3:
  bgeu t1, t2, 4f
  lw t3, 0(t0)
  sw t3, 0(t1)
  addi t0, t0, 4
  addi t1, t1, 4
  j 3b
4:
  /* Paint the entire reserved stack before the first C call. */
  la t0, __stack_bottom
  la t1, __stack_top
  li t2, 0xa5a5a5a5
5:
  bgeu t0, t1, 6f
  sw t2, 0(t0)
  addi t0, t0, 4
  j 5b
6:
  la t0, __bss_start
  la t1, __bss_end
1:
  bgeu t0, t1, 2f
  sw zero, 0(t0)
  addi t0, t0, 4
  j 1b
2:
  call main
  tail ibex_finish

.align 2
trap_entry:
  /* A fresh stack lets the handler report even a stack-related exception. */
  la sp, __stack_top
  csrr a0, mcause
  csrr a1, mepc
  tail ibex_trap
