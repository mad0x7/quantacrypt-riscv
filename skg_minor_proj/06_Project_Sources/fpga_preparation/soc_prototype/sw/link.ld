OUTPUT_ARCH(riscv)
ENTRY(_reset)
MEMORY { ram (rwx) : ORIGIN = 0, LENGTH = 0x40000 }
PHDRS { code PT_LOAD FLAGS(5); data PT_LOAD FLAGS(6); }
SECTIONS {
  .vectors : { KEEP(*(.vectors)) } > ram :code
  .text : { *(.text.start) *(.text .text.*) } > ram :code
  .rodata : { *(.srodata .srodata.* .rodata .rodata.*) } > ram :code
  /* Writable .data is restored from an immutable duplicate on every CPU reset.
     The physical RAM retains contents; BSS clearing alone is insufficient. */
  .data_template (NOLOAD) : { . = ALIGN(16); __data_load = .; . += SIZEOF(.data); } > ram :code
  .data : AT(__data_load) {
    . = ALIGN(16); __data_start = .; __global_pointer$ = . + 0x800;
    *(.sdata .sdata.* .data .data.*) . = ALIGN(16); __data_end = .;
  } > ram :data
  .bss (NOLOAD) : {
    . = ALIGN(16); __bss_start = .;
    *(.sbss .sbss.* .bss .bss.* COMMON) . = ALIGN(16); __bss_end = .;
  } > ram :data
  __stack_top = 0x40000;
  __stack_bottom = 0x20000;
  /DISCARD/ : { *(.comment .note .note.* .eh_frame .eh_frame.*) }
}
ASSERT(_reset == 0x80, "Ibex reset entry must be 0x80")
ASSERT(ADDR(.vectors) == 0, "Ibex vector base must be zero")
ASSERT(__bss_end <= __stack_bottom, "Firmware overlaps the reserved 128 KiB stack")
