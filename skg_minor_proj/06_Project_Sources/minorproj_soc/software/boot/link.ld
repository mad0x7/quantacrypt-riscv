OUTPUT_ARCH(riscv)
ENTRY(_reset)
MEMORY {
  rom (rx) : ORIGIN = 0, LENGTH = 64K
  work (rw) : ORIGIN = 0x20011000, LENGTH = 0xf000
}
SECTIONS {
  .vectors : { KEEP(*(.vectors)) } > rom
  .text : { *(.text.start) *(.text .text.*) } > rom
  .rodata : { *(.srodata .srodata.* .rodata .rodata.*) . = ALIGN(16); } > rom
  .data : {
    __data_start = .; __global_pointer$ = . + 0x800;
    *(.sdata .sdata.* .data .data.*) . = ALIGN(16); __data_end = .;
  } > work AT> rom
  __data_load = LOADADDR(.data);
  .bss (NOLOAD) : {
    __bss_start = .; *(.sbss .sbss.* .bss .bss.* COMMON)
    . = ALIGN(16); __bss_end = .;
  } > work
  __stack_bottom = 0x20020000;
  __stack_top = 0x20040000;
  /DISCARD/ : { *(.comment .note .note.* .eh_frame .eh_frame.*) }
}
ASSERT(_reset == 0x80, "Ibex reset entry must be 0x80")
ASSERT(__bss_end <= __stack_bottom, "Boot scratch overlaps stack")
