OUTPUT_ARCH(riscv)
ENTRY(payload_entry)
MEMORY { image (rx) : ORIGIN = 0x20000000, LENGTH = 64K }
SECTIONS {
  .text : { KEEP(*(.text.entry)) *(.text .text.*) } > image
  .rodata : { *(.srodata .srodata.* .rodata .rodata.*) } > image
  .data : { *(.data .data.* .sdata .sdata.*) } > image
  .bss (NOLOAD) : { *(.bss .bss.* .sbss .sbss.* COMMON) } > image
  /DISCARD/ : { *(.comment .note .note.* .eh_frame .eh_frame.*) }
}
ASSERT(payload_entry == 0x20000000, "Unexpected handoff address")
ASSERT(SIZEOF(.data) == 0 && SIZEOF(.bss) == 0, "Demo payload must not contain writable globals")
