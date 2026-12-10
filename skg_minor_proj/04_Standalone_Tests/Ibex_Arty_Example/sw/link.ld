ENTRY(_start)
MEMORY { RAM (rwx) : ORIGIN = 0x0, LENGTH = 64K }
SECTIONS {
  .text 0x0 : {
    . = 0x80;                 /* Ibex starts at boot_addr + 0x80 */
    KEEP(*(.text.start))
    *(.text*)
    *(.rodata*)
  } > RAM
  .data : { *(.data*) *(.sdata*) } > RAM
  .bss  : { *(.bss*) *(.sbss*) *(COMMON) } > RAM
}

