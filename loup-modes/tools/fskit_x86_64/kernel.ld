/* Helios kernel linker script (x86_64, Phase 0).
 *
 * Loaded at 1 MiB. .boot holds the Multiboot2 header and the 32-bit entry
 * trampoline; .note.Xen carries the PVH PHYS32_ENTRY note (in its own PT_NOTE
 * segment so `qemu -kernel` can find it). The trampoline parks its stack and
 * page tables in low scratch RAM (0x70000-0x90000), so no .bss reservation is
 * required for boot.
 */
ENTRY(_start)

PHDRS {
    text PT_LOAD FLAGS(7);   /* RWX */
    note PT_NOTE FLAGS(4);   /* R   */
}

SECTIONS {
    . = 0x100000;

    .boot : {
        KEEP(*(.multiboot))
        KEEP(*(.text.boot))
    } :text

    .note.Xen : { KEEP(*(.note.Xen)) } :text :note

    .text   : { *(.text .text.*) }       :text
    .rodata : { *(.rodata .rodata.*) }   :text
    .data   : { *(.data .data.*) }       :text
    .bss    : {
        *(.bss .bss.*)
        . = ALIGN(16);
        . = . + 65536;
        __stack_top = .;
    } :text
}
