"""MIPS32 engine patches, resident code/string DMA hook, queue expansion, and VWF font tuning."""
from __future__ import annotations

import re
import struct
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_BIG_ENDIAN, CS_MODE_MIPS32, Cs

try:
    from tools import crv2_rom
except ImportError:
    import crv2_rom

RESIDENT_ARENA_RAM = 0x80300000
RESIDENT_CODE_SIZE = 0x1000
RESIDENT_STR_RAM_START = 0x80301000
RESIDENT_STR_RAM_END = 0x80330000
RESIDENT_ARENA_MAX_SIZE = 0x30000

GLYPH_QUEUE_RAM = 0x80334000
GLYPH_QUEUE_MAX = 0x400  # 1,024 glyphs x 12B = 0x3000B (0x80334000..0x80337000)

ASCII_PUNCT_CHARS_ROM = 0x04D8A0
ASCII_PUNCT_CODES_ROM = 0x04D8C4

# Punctuation code remaps inside 0x04D8C4 (matching index order in 0x04D8A0)
PUNCT_REMAPS: dict[int, int] = {
    0x27: 0xA1C7,  # "'" -> right single quote (was acute accent 0xA1AD)
    0x2C: 0xA1A4,  # "," -> half/corner comma (was ideographic 0xA1A2)
    0x2D: 0xA1BE,  # "-" -> short hyphen (was wide minus 0xA1DD)
    0x60: 0xA1C6,  # "`" -> left single quote (was grave accent 0xA1AE)
    0x7E: 0xA1C1,  # "~" -> wave tilde (was overline 0xA1B1)
}

# Tuned proportional English VWF advance widths (RAM 0x80064750 / ROM 0x03FB50)
FONT_WIDTH_OVERRIDES: dict[int, int] = {
    0xA1A1: 4,  # ' '
    0xA1AA: 3,  # '!'
    0xA1A5: 3,  # '.'
    0xA1A7: 3,  # ':'
    0xA3C9: 3,  # 'I'
    0xA3E9: 3,  # 'i'
    0xA3EC: 3,  # 'l'
    0xA1C3: 3,  # '|'
    0xA1C7: 3,  # "'"
    0xA1A4: 3,  # ','
    0xA1C6: 3,  # '`'
    0xA1CA: 4,  # '('
    0xA1CB: 4,  # ')'
    0xA1A8: 4,  # ';'
    0xA1CE: 4,  # '['
    0xA1CF: 4,  # ']'
    0xA1B0: 4,  # '^'
    0xA1D0: 4,  # '{'
    0xA1D1: 4,  # '}'
    0xA3E6: 4,  # 'f'
    0xA3EA: 4,  # 'j'
    0xA3F4: 4,  # 't'
    0xA1BE: 5,  # '-'
    0xA3B1: 5,  # '1'
    0xA1D2: 5,  # '<'
    0xA1D3: 5,  # '>'
    0xA3F2: 5,  # 'r'
}

# Glyphs whose 1bpp ink bounding box is shifted left to min_x=1 (matching tuned advance widths)
LEFT_SHIFT_CODES: set[int] = {c for c in FONT_WIDTH_OVERRIDES if c != 0xA1A1}

REGS: dict[str, int] = {
    "$zero": 0, "$0": 0,
    "$at": 1, "$v0": 2, "$v1": 3,
    "$a0": 4, "$a1": 5, "$a2": 6, "$a3": 7,
    "$t0": 8, "$t1": 9, "$t2": 10, "$t3": 11,
    "$t4": 12, "$t5": 13, "$t6": 14, "$t7": 15,
    "$s0": 16, "$s1": 17, "$s2": 18, "$s3": 19,
    "$s4": 20, "$s5": 21, "$s6": 22, "$s7": 23,
    "$t8": 24, "$t9": 25, "$k0": 26, "$k1": 27,
    "$gp": 28, "$sp": 29, "$fp": 30, "$s8": 30, "$ra": 31,
}

_MEM_RE = re.compile(r"^\s*([^(\s]*)\s*\(\s*(\$[a-z0-9]+)\s*\)\s*$")


def _parse_reg(tok: str) -> int:
    key = tok.strip().lower()
    if key not in REGS:
        raise ValueError(f"Unknown MIPS register: {tok!r}")
    return REGS[key]


def _parse_imm(tok: str, labels: dict[str, int]) -> int:
    s = tok.strip()
    if s in labels:
        return labels[s]
    return int(s, 0)


def _parse_mem(tok: str, labels: dict[str, int]) -> tuple[int, int]:
    m = _MEM_RE.match(tok)
    if not m:
        raise ValueError(f"Invalid MIPS memory operand: {tok!r}")
    off_str, rs_str = m.group(1), m.group(2)
    off = _parse_imm(off_str, labels) if off_str else 0
    return off, _parse_reg(rs_str)


class MipsAssembler:
    """Two-pass MIPS32 big-endian assembler with local label resolution."""

    def __init__(self, base_va: int) -> None:
        self.base_va = base_va
        self.items: list[tuple[int, str, list[str]]] = []
        self.labels: dict[str, int] = {}
        self.pc = base_va

    def label(self, name: str) -> int:
        if name in self.labels:
            raise ValueError(f"Duplicate label: {name}")
        self.labels[name] = self.pc
        return self.pc

    def emit(self, text: str) -> None:
        for raw_line in text.strip().splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            if line.endswith(":"):
                self.label(line[:-1].strip())
                continue
            parts = line.split(None, 1)
            mnem = parts[0].lower()
            ops = [o.strip() for o in parts[1].split(",")] if len(parts) > 1 else []
            self.items.append((self.pc, mnem, ops))
            self.pc += 4

    def _encode_one(self, pc: int, mnem: str, ops: list[str]) -> int:
        if mnem == "nop":
            return 0
        if mnem == "move":
            rd, rs = _parse_reg(ops[0]), _parse_reg(ops[1])
            return (rs << 21) | (rd << 11) | 0x25
        if mnem in ("addu", "subu", "or"):
            funct = {"addu": 0x21, "subu": 0x23, "or": 0x25}[mnem]
            rd, rs, rt = _parse_reg(ops[0]), _parse_reg(ops[1]), _parse_reg(ops[2])
            return (rs << 21) | (rt << 16) | (rd << 11) | funct
        if mnem == "sll":
            rd, rt = _parse_reg(ops[0]), _parse_reg(ops[1])
            sa = _parse_imm(ops[2], self.labels)
            if not (0 <= sa <= 31):
                raise ValueError(f"Invalid sll shift {sa}")
            return (rt << 16) | (rd << 11) | (sa << 6)
        if mnem == "jr":
            rs = _parse_reg(ops[0])
            return (rs << 21) | 0x08
        if mnem == "jalr":
            if len(ops) == 1:
                rd, rs = 31, _parse_reg(ops[0])
            else:
                rd, rs = _parse_reg(ops[0]), _parse_reg(ops[1])
            return (rs << 21) | (rd << 11) | 0x09
        if mnem == "lui":
            rt = _parse_reg(ops[0])
            imm = _parse_imm(ops[1], self.labels)
            return (0x0F << 26) | (rt << 16) | (imm & 0xFFFF)
        if mnem in ("addiu", "slti", "sltiu", "andi", "ori"):
            opcode = {"addiu": 0x09, "slti": 0x0A, "sltiu": 0x0B, "andi": 0x0C, "ori": 0x0D}[mnem]
            rt, rs = _parse_reg(ops[0]), _parse_reg(ops[1])
            imm = _parse_imm(ops[2], self.labels)
            return (opcode << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
        if mnem in ("lbu", "lw", "sb", "sw"):
            opcode = {"lbu": 0x24, "lw": 0x23, "sb": 0x28, "sw": 0x2B}[mnem]
            rt = _parse_reg(ops[0])
            off, rs = _parse_mem(ops[1], self.labels)
            return (opcode << 26) | (rs << 21) | (rt << 16) | (off & 0xFFFF)
        if mnem in ("beq", "bne"):
            opcode = 0x04 if mnem == "beq" else 0x05
            rs, rt = _parse_reg(ops[0]), _parse_reg(ops[1])
            tgt = _parse_imm(ops[2], self.labels)
            rel = (tgt - (pc + 4)) >> 2
            if not (-0x8000 <= rel <= 0x7FFF):
                raise ValueError(f"Branch out of range at 0x{pc:08X} -> 0x{tgt:08X}")
            return (opcode << 26) | (rs << 21) | (rt << 16) | (rel & 0xFFFF)
        if mnem in ("beqz", "bnez"):
            opcode = 0x04 if mnem == "beqz" else 0x05
            rs = _parse_reg(ops[0])
            tgt = _parse_imm(ops[1], self.labels)
            rel = (tgt - (pc + 4)) >> 2
            if not (-0x8000 <= rel <= 0x7FFF):
                raise ValueError(f"Branch out of range at 0x{pc:08X} -> 0x{tgt:08X}")
            return (opcode << 26) | (rs << 21) | (rel & 0xFFFF)
        if mnem in ("j", "jal"):
            opcode = 0x02 if mnem == "j" else 0x03
            tgt = _parse_imm(ops[0], self.labels)
            if (tgt & 0xF0000000) != (pc & 0xF0000000):
                raise ValueError(f"Jump region mismatch 0x{pc:08X} -> 0x{tgt:08X}")
            return (opcode << 26) | ((tgt >> 2) & 0x03FFFFFF)
        raise ValueError(f"Unsupported MIPS mnemonic: {mnem!r}")

    def assemble(self) -> tuple[bytes, dict[str, int]]:
        words = [self._encode_one(pc, mnem, ops) for pc, mnem, ops in self.items]
        data = struct.pack(f">{len(words)}I", *words) if words else b""
        # Verify every instruction disassembles cleanly with Capstone
        md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_BIG_ENDIAN)
        decoded = list(md.disasm(data, self.base_va))
        if len(decoded) != len(words):
            raise AssertionError(
                f"Capstone decoded {len(decoded)} / {len(words)} instructions in resident block"
            )
        return data, dict(self.labels)


def encode_j(target_va: int) -> int:
    return (0x02 << 26) | ((target_va >> 2) & 0x03FFFFFF)


def encode_jal(target_va: int) -> int:
    return (0x03 << 26) | ((target_va >> 2) & 0x03FFFFFF)


def build_resident_code() -> tuple[bytes, dict[str, int]]:
    """Assemble resident 1-byte ASCII hook handlers into 0x80300000..0x80300FFF."""
    asm = MipsAssembler(RESIDENT_ARENA_RAM)
    asm.emit("""
    # 1. ov4 dialogue $A/$B expander character copy loop (hooked at 0x80142274)
    # Entry: $v1=byte0 (already written to -1($s0)), $s0=dst+1, $s1=src
    H_COPY_CHAR:
        addiu $s1, $s1, 1
        sltiu $at, $v1, 0x80
        beqz  $at, copy_two
        addiu $at, $zero, 0x23
        bne   $v1, $at, copy_done
        nop
    copy_two:
        lbu   $t2, 0($s1)
        beqz  $t2, copy_done
        nop
        sb    $t2, 0($s0)
        addiu $s0, $s0, 1
        addiu $s1, $s1, 1
    copy_done:
        j     0x80142284
        nop

    # 2. ov4 dialogue typewriter stepper (hooked at 0x80141A9C)
    # Entry: $v0=byte0 (!=0), $v1=cur_ptr, $a1=&cur_ptr, $t8=cur_ptr+2, $at='$' (0x24)
    H_TYPE_STEP:
        beq   $v0, $at, type_dollar
        nop
        sltiu $at, $v0, 0x80
        beqz  $at, type_store
        addiu $at, $zero, 0x23
        beq   $v0, $at, type_store
        nop
        addiu $t8, $v1, 1
    type_store:
        j     0x80141C38
        sw    $t8, 0($a1)
    type_dollar:
        j     0x80141AA4
        nop

    # 3. ov4 dialogue character decoder (hooked at 0x80141F54, + nop at 0x80141F74)
    # Entry: $t0=byte0, $v1=byte1, $s0=str_ptr
    H_DRAW_DECODE:
        sltiu $at, $t0, 0x80
        beqz  $at, draw_two
        addiu $at, $zero, 0x23
        beq   $t0, $at, draw_two
        nop
        move  $s1, $t0
        j     0x80141F5C
        addiu $s0, $s0, 1
    draw_two:
        sll   $t6, $t0, 8
        addu  $s1, $v1, $t6
        j     0x80141F5C
        addiu $s0, $s0, 2

    # 4. ov4 plain 1B/2B string pixel width (replaces 0x80148950 and 0x801534D0)
    H_STR_WIDTH_PLAIN:
        addiu $sp, $sp, -0x38
        sw    $ra, 0x24($sp)
        sw    $s3, 0x20($sp)
        sw    $s2, 0x1C($sp)
        sw    $s1, 0x18($sp)
        sw    $s0, 0x14($sp)
        move  $s0, $a0
        move  $s2, $zero
        beqz  $s0, w_done
        addiu $s3, $sp, 0x34
        lbu   $s1, 0($s0)
        beqz  $s1, w_done
        nop
    w_loop:
        sltiu $at, $s1, 0x20
        bnez  $at, w_two
        sltiu $at, $s1, 0x80
        beqz  $at, w_two
        nop
        jal   0x8002ADA0
        move  $a0, $s1
        andi  $a0, $v0, 0xFFFF
        j     w_lookup
        addiu $s0, $s0, 1
    w_two:
        lbu   $t6, 1($s0)
        beqz  $t6, w_done
        sll   $t7, $s1, 8
        or    $a0, $t6, $t7
        andi  $a0, $a0, 0xFFFF
        addiu $s0, $s0, 2
    w_lookup:
        jal   0x8002AD08
        move  $a1, $s3
        lbu   $s1, 0($s0)
        lw    $t8, 0x34($sp)
        bnez  $s1, w_loop
        addu  $s2, $s2, $t8
    w_done:
        move  $v0, $s2
        lw    $ra, 0x24($sp)
        lw    $s3, 0x20($sp)
        lw    $s2, 0x1C($sp)
        lw    $s1, 0x18($sp)
        lw    $s0, 0x14($sp)
        jr    $ra
        addiu $sp, $sp, 0x38

    # 5. ov4 3D floating label & End Credits string drawers (hooked at 0x80148BCC, 0x8015374C)
    H_DRAW_PLAIN_3D:
        lui   $a3, 0x8014
        j     H_DRAW_PLAIN_COMMON
        ori   $a3, $a3, 0x89C8

    H_DRAW_PLAIN_CRED:
        lui   $a3, 0x8015
        j     H_DRAW_PLAIN_COMMON
        ori   $a3, $a3, 0x3548

    H_DRAW_PLAIN_COMMON:
        addiu $sp, $sp, -0x30
        sw    $ra, 0x24($sp)
        sw    $s4, 0x20($sp)
        sw    $s3, 0x1C($sp)
        sw    $s2, 0x18($sp)
        sw    $s1, 0x14($sp)
        sw    $s0, 0x10($sp)
        move  $s0, $a0
        move  $s2, $a1
        move  $s3, $a2
        beqz  $s0, d_done
        move  $s4, $a3
        lbu   $s1, 0($s0)
        beqz  $s1, d_done
        nop
    d_loop:
        sltiu $at, $s1, 0x20
        bnez  $at, d_two
        sltiu $at, $s1, 0x80
        beqz  $at, d_two
        nop
        jal   0x8002ADA0
        move  $a0, $s1
        andi  $a0, $v0, 0xFFFF
        j     d_draw
        addiu $s0, $s0, 1
    d_two:
        lbu   $t6, 1($s0)
        beqz  $t6, d_done
        sll   $t7, $s1, 8
        or    $a0, $t6, $t7
        andi  $a0, $a0, 0xFFFF
        addiu $s0, $s0, 2
    d_draw:
        move  $a1, $s2
        jalr  $s4
        move  $a2, $s3
        lbu   $s1, 0($s0)
        bnez  $s1, d_loop
        addu  $s2, $s2, $v0
    d_done:
        lw    $ra, 0x24($sp)
        lw    $s4, 0x20($sp)
        lw    $s3, 0x1C($sp)
        lw    $s2, 0x18($sp)
        lw    $s1, 0x14($sp)
        lw    $s0, 0x10($sp)
        jr    $ra
        addiu $sp, $sp, 0x30

    # Rival name plate (ov1 0x8012EF20, also called by ov10): "COMMANDER" badge + a 72 px name.
    # A wider name keeps its own width, moves to the plate's left edge and takes the badge's place.
    # Entry: $a0=text object (width byte at 0x19, x byte at 0x15)
    H_PLATE_SIZE:
        lbu   $t0, 0x19($a0)
        slti  $t0, $t0, 0x4D
        beqz  $t0, plate_ret
        nop
        j     0x80042E24
        nop
    H_PLATE_X:
        lbu   $t0, 0x19($a0)
        slti  $t0, $t0, 0x4D
        bnez  $t0, plate_x_set
        nop
        addiu $a1, $zero, 2
    plate_x_set:
        j     0x8002F1E4
        addiu $v1, $a1, 2
    # Entry: 0x2C($sp)=plate object, whose text object starts at +0x2C
    H_PLATE_BADGE:
        lw    $t0, 0x2C($sp)
        lbu   $t0, 0x41($t0)
        slti  $t0, $t0, 0x3C
        bnez  $t0, plate_ret
        nop
        j     0x8002F2B8
        nop
    plate_ret:
        jr    $ra
        nop
    """)
    code, labels = asm.assemble()
    if len(code) > RESIDENT_CODE_SIZE:
        raise ValueError(f"Resident code size {len(code)} exceeds {RESIDENT_CODE_SIZE}")
    return code.ljust(RESIDENT_CODE_SIZE, b"\x00"), labels


def build_boot_stub(arena_size: int) -> bytes:
    """Build 40-byte DMA stub at ROM 0x1038..0x105F (RAM 0x80025C38..0x80025C5F).

    Called from 0x80026CC0 with $a0 = arena_rom_start (0x10000-aligned).
    """
    if arena_size <= 0 or (arena_size & 0xFFFF) != 0:
        raise ValueError(f"arena_size must be a positive 64 KiB multiple, got 0x{arena_size:X}")
    asm = MipsAssembler(0x80025C38)
    asm.emit(f"""
        lui   $a1, 0x{(RESIDENT_ARENA_RAM >> 16):04X}
        jal   0x8003A7B0
        lui   $a2, 0x{(arena_size >> 16):04X}
        lui   $a0, 0x{(RESIDENT_ARENA_RAM >> 16):04X}
        jal   0x80059040
        addiu $a1, $zero, 0x{RESIDENT_CODE_SIZE:04X}
        jal   0x80031E00
        nop
        j     0x80026CC8
        nop
    """)
    stub, _ = asm.assemble()
    if len(stub) != 40:
        raise AssertionError(f"Boot stub expected 40 bytes, got {len(stub)}")
    return stub


def patch_words(
    writer: crv2_rom.RomWriter,
    ov: crv2_rom.OverlayInfo,
    ram_va: int,
    orig_words: list[int],
    new_words: list[int],
    reason: str,
) -> None:
    if len(orig_words) != len(new_words):
        raise ValueError(f"{reason}: word count mismatch ({len(orig_words)} vs {len(new_words)})")
    off = ov.ram_to_rom(ram_va)
    writer.assert_orig(off, struct.pack(f">{len(orig_words)}I", *orig_words))
    writer.put(off, struct.pack(f">{len(new_words)}I", *new_words), reason)


def shift_glyph_1bpp_left(raw18: bytes) -> tuple[bytes, int]:
    """Decode an 18-byte 12x12 1bpp glyph and left-shift ink so min_x == 1 (when min_x > 1)."""
    rows: list[int] = []
    for p in range(6):
        b0, b1, b2 = raw18[p * 3], raw18[p * 3 + 1], raw18[p * 3 + 2]
        rows.append(((b0 << 4) | (b1 >> 4)) & 0xFFF)
        rows.append((((b1 & 0x0F) << 8) | b2) & 0xFFF)
    xs = [x for r in rows for x in range(12) if (r >> (11 - x)) & 1]
    if not xs:
        return raw18, 0
    shift = min(xs) - 1
    if shift <= 0:
        return raw18, 0
    shifted_rows = [(r << shift) & 0xFFF for r in rows]
    out = bytearray()
    for p in range(6):
        r0, r1 = shifted_rows[p * 2], shifted_rows[p * 2 + 1]
        out.append((r0 >> 4) & 0xFF)
        out.append((((r0 & 0x0F) << 4) | ((r1 >> 8) & 0x0F)) & 0xFF)
        out.append(r1 & 0xFF)
    return bytes(out), shift


def apply_font_patches(writer: crv2_rom.RomWriter) -> None:
    """Fix ASCII punctuation mappings and tune narrow Latin glyph alignment & VWF widths."""
    orig = writer.orig
    codes = list(struct.unpack_from(f">{crv2_rom.FONT_GLYPH_COUNT}H", orig, crv2_rom.FONT_CHARSET_ROM))
    code_to_idx = {c: i for i, c in enumerate(codes)}

    raw_p = orig[ASCII_PUNCT_CHARS_ROM : ASCII_PUNCT_CHARS_ROM + 0x24]
    p_chars = raw_p[: raw_p.index(0)]
    for b, new_code in sorted(PUNCT_REMAPS.items()):
        if new_code not in code_to_idx:
            raise ValueError(f"Punct target 0x{new_code:04X} not found in font charset")
        idx = p_chars.index(b)
        writer.put(
            ASCII_PUNCT_CODES_ROM + idx * 2,
            struct.pack(">H", new_code),
            f"font_punct_0x{b:02X}",
        )

    for code, width in sorted(FONT_WIDTH_OVERRIDES.items()):
        gidx = code_to_idx[code]
        writer.put(
            crv2_rom.FONT_WIDTHS_ROM + gidx,
            bytes((width,)),
            f"font_width_0x{code:04X}",
        )
        if code in LEFT_SHIFT_CODES:
            bm_off = crv2_rom.FONT_BITMAPS_ROM + gidx * 18
            raw18 = bytes(orig[bm_off : bm_off + 18])
            new18, delta = shift_glyph_1bpp_left(raw18)
            if delta > 0:
                writer.put(bm_off, new18, f"font_bitmap_shift_0x{code:04X}")


def apply_engine_patches(
    writer: crv2_rom.RomWriter,
    overlays: list[crv2_rom.OverlayInfo],
    labels: dict[str, int],
    arena_rom: int,
    arena_size: int,
) -> None:
    """Patch boot DMA loader, ov0 glyph queue expansion, and ov4 1-byte ASCII hooks."""
    if (arena_rom & 0xFFFF) != 0:
        raise ValueError(f"arena_rom must be 64 KiB aligned, got 0x{arena_rom:X}")

    ov0 = overlays[0]
    ov4 = overlays[4]

    # Boot stub at ROM 0x1038..0x105F (free zero padding inside IPL3 boot region)
    writer.assert_orig(0x1038, b"\x00" * 40)
    writer.put(0x1038, build_boot_stub(arena_size), "boot_arena_dma_stub")
    patch_words(
        writer,
        ov0,
        0x80026CC0,
        [0x0C00C780, 0x00000000],
        [encode_j(0x80025C38), (0x0F << 26) | (4 << 16) | ((arena_rom >> 16) & 0xFFFF)],
        "ov0_boot_dma_hook",
    )

    # Expand ov0 glyph queue from 256 -> 1,024 entries at 0x80334000
    hi_q = (GLYPH_QUEUE_RAM >> 16) & 0xFFFF
    lo_q = GLYPH_QUEUE_RAM & 0xFFFF
    patch_words(
        writer, ov0, 0x8002E798,
        [0x3C10800D, 0x261041E0],
        [(0x0F << 26) | (16 << 16) | hi_q, (0x09 << 26) | (16 << 21) | (16 << 16) | lo_q],
        "ov0_glyph_queue_flush_ptr",
    )
    patch_words(
        writer, ov0, 0x8002F784,
        [0x3C08800D, 0x250841E0],
        [(0x0F << 26) | (8 << 16) | hi_q, (0x09 << 26) | (8 << 21) | (8 << 16) | lo_q],
        "ov0_glyph_queue_enq_ptr",
    )
    patch_words(
        writer, ov0, 0x8002FD80,
        [0x3C0F800D, 0x25EF41E0],
        [(0x0F << 26) | (15 << 16) | hi_q, (0x09 << 26) | (15 << 21) | (15 << 16) | lo_q],
        "ov0_glyph_queue_enq1_ptr",
    )
    patch_words(
        writer, ov0, 0x8002FE04,
        [0x3C0F800D, 0x25EF41E0],
        [(0x0F << 26) | (15 << 16) | hi_q, (0x09 << 26) | (15 << 21) | (15 << 16) | lo_q],
        "ov0_glyph_queue_enq2_ptr",
    )
    patch_words(
        writer, ov0, 0x8002F804,
        [0x29610100],
        [0x29610000 | GLYPH_QUEUE_MAX],
        "ov0_glyph_queue_cap_main",
    )
    patch_words(
        writer, ov0, 0x8002FDCC,
        [0x29210100],
        [0x29210000 | GLYPH_QUEUE_MAX],
        "ov0_glyph_queue_cap_1",
    )
    patch_words(
        writer, ov0, 0x8002FE50,
        [0x29210100],
        [0x29210000 | GLYPH_QUEUE_MAX],
        "ov0_glyph_queue_cap_2",
    )

    # ov4 1-byte ASCII dialogue, 3D floating label, and End Credits hooks
    patch_words(
        writer, ov4, 0x80142274,
        [0x922A0001, 0x26100002],
        [encode_j(labels["H_COPY_CHAR"]), 0x26100001],  # addiu $s0, $s0, 1
        "ov4_dlg_copy_ascii",
    )
    patch_words(
        writer, ov4, 0x80141A9C,
        [0x54410066, 0xACB80000],
        [encode_j(labels["H_TYPE_STEP"]), 0x00000000],
        "ov4_dlg_type_step_ascii",
    )
    patch_words(
        writer, ov4, 0x80141F54,
        [0x00087200, 0x006E8821],
        [encode_j(labels["H_DRAW_DECODE"]), 0x00000000],
        "ov4_dlg_draw_decode_ascii",
    )
    patch_words(
        writer, ov4, 0x80141F74,
        [0x26100002],
        [0x00000000],
        "ov4_dlg_draw_nop_step2",
    )
    patch_words(
        writer, ov4, 0x80148950,
        [0x27BDFFC8, 0xAFBF0024],
        [encode_j(labels["H_STR_WIDTH_PLAIN"]), 0x00000000],
        "ov4_3dlabel_width_ascii",
    )
    patch_words(
        writer, ov4, 0x801534D0,
        [0x27BDFFC8, 0xAFBF0024],
        [encode_j(labels["H_STR_WIDTH_PLAIN"]), 0x00000000],
        "ov4_credits_width_ascii",
    )
    patch_words(
        writer, ov4, 0x80148BCC,
        [0x27BDFFD8, 0xAFB30020],
        [encode_j(labels["H_DRAW_PLAIN_3D"]), 0x00000000],
        "ov4_3dlabel_draw_ascii",
    )
    patch_words(
        writer, ov4, 0x8015374C,
        [0x27BDFFD8, 0xAFB30020],
        [encode_j(labels["H_DRAW_PLAIN_CRED"]), 0x00000000],
        "ov4_credits_draw_ascii",
    )
    # Fixed menu widths were sized for the Japanese labels (li a1, WIDTH before FUN_8002f1f0); the menus centre themselves.
    li_a1 = lambda v: 0x24050000 | v
    for ov_idx, ram_va, old, new, reason in (
        (1, 0x8012C3A8, 0x70, 0x94, "ov1_enemy_strength_width"),    # Choose enemy strength!
        (1, 0x8012D7D0, 0x6C, 0x7C, "ov1_pause_menu_width"),        # Grand Battle Rules
        (1, 0x8012DC48, 0x70, 0x84, "ov1_test_range_pause_width"),  # Return to Test Range
        (4, 0x80155000, 0x40, 0x48, "ov4_training_high_score_x"),   # after "High Score"
        (4, 0x801555C0, 0x9C, 0xA4, "ov4_jump_tower_window_width"), # so "pt" is not cut there
        (4, 0x80155500, 0xBE, 0xC8, "ov4_jump_window_width"),       # High Score, trophies and values 10 px further right
        (4, 0x80154E10, 0x3C, 0x46, "ov4_jump_trophies_x"),
        (4, 0x80154E30, 0x34, 0x39, "ov4_jump_target_score_x"),
        (4, 0x80154D00, 0x64, 0x6E, "ov4_jump_high_score_x"),
        (4, 0x80154EA8, 0x64, 0x6E, "ov4_jump_gold_x"),
        (4, 0x80154F20, 0x64, 0x6E, "ov4_jump_silver_x"),
        (4, 0x80154F98, 0x64, 0x6E, "ov4_jump_bronze_x"),
        (4, 0x801556E8, 0x38, 0x2C, "ov4_jump_question_x"),        # Where do you want to jump?
        (4, 0x80156218, 0x66, 0x60, "ov4_result_handicap_none_x"),  # before ": Score x"
        (4, 0x80156AEC, 0x20, 0x28, "ov4_overall_battle_number_x"), # after "Battle", two digits in the towers
        (7, 0x801BE0E8, 0x58, 0x68, "ov7_battle_pause_width"),      # Return to Battle
        (7, 0x801BE604, 0x70, 0x8C, "ov7_free_battle_pause_width"), # Return to Stage Select
        (10, 0x8019FC64, 0x58, 0x68, "ov10_pre_battle_menu_width"), # Holosseum Info
        (10, 0x801A08D0, 0x1C, 0x31, "ov10_unused_parts_x"),        # after "Yellow:"
        # Part Info (FUN_801b2f1c): each half 12 px wider, then labels and values re-spaced inside it
        (10, 0x801B33EC, 0xF0, 0x108, "ov10_info_width"),
        (10, 0x801B2F74, 0x78, 0x84, "ov10_info_left_width"),
        (10, 0x801B33FC, 0x78, 0x84, "ov10_info_text_width"),
        (10, 0x801B3428, 0x76, 0x82, "ov10_info_text_x"),
        (10, 0x801B3440, 0x78, 0x84, "ov10_info_legs_right_x"),
        (10, 0x801B3488, 0x74, 0x80, "ov10_info_legs_only_width"),
        (10, 0x801B28FC, 0x2C, 0x2E, "ov10_info_robo_attack_x"),    # after "Attack:"
        (10, 0x801B303C, 0x42, 0x3C, "ov10_info_gun_bars_width"),
        (10, 0x801B3094, 0x30, 0x48, "ov10_info_gun_bars_x"),       # after "Knockdown"
        (10, 0x801B2B64, 0x36, 0x2E, "ov10_info_gun_range_x"),      # "Close to Mid"
        (10, 0x801B30DC, 0x18, 0x2A, "ov10_info_bomb_power_width"), # "Normal"
        (10, 0x801B3104, 0x26, 0x28, "ov10_info_bomb_power_x"),
        (10, 0x801B2CC8, 0x42, 0x54, "ov10_info_bomb_shots_label_x"),
        (10, 0x801B312C, 0x18, 0x0B, "ov10_info_bomb_shots_width"),
        (10, 0x801B3154, 0x5A, 0x79, "ov10_info_bomb_shots_x"),
        (10, 0x801B317C, 0x24, 0x2A, "ov10_info_bomb_speed_width"),
        (10, 0x801B31A4, 0x26, 0x28, "ov10_info_bomb_speed_x"),
        (10, 0x801B31B8, 0x70, 0x7C, "ov10_info_bomb_flight_width"),
        (10, 0x801B323C, 0x18, 0x0B, "ov10_info_pod_shots_width"),
        (10, 0x801B3264, 0x19, 0x24, "ov10_info_pod_shots_x"),
        (10, 0x801B2DD0, 0x35, 0x31, "ov10_info_pod_speed_label_x"),
        (10, 0x801B32B4, 0x5A, 0x56, "ov10_info_pod_speed_x"),
        (10, 0x801B328C, 0x18, 0x2A, "ov10_info_pod_speed_width"),
        (10, 0x801B32DC, 0x24, 0x2A, "ov10_info_pod_homing_width"),
        (10, 0x801B3304, 0x3F, 0x30, "ov10_info_pod_homing_x"),
        (10, 0x801B3318, 0x70, 0x7C, "ov10_info_pod_flight_width"),
    ):
        patch_words(writer, overlays[ov_idx], ram_va, [li_a1(old)], [li_a1(new)], reason)
    patch_words(writer, overlays[10], 0x801B2C38, [0x2631000D], [0x2631000B], "ov10_info_gun_bar_step")  # 5 bars in 60 px
    for ram_va, old, new in (
        (0x8012EFE0, encode_jal(0x80042E24), encode_jal(labels["H_PLATE_SIZE"])),
        (0x8012EFFC, encode_jal(0x8002F1E4), encode_jal(labels["H_PLATE_X"])),
        (0x8012F014, 0x24A5003E, 0x00A32821),  # plate width: text width + $v1 (text x + 2) instead of + 0x3E
        (0x8012EF08, encode_jal(0x8002F2B8), encode_jal(labels["H_PLATE_BADGE"])),
    ):
        patch_words(writer, overlays[1], ram_va, [old], [new], "ov1_rival_name_plate")
    # Dialogue A-button icon: from width-8, height-8 into the corner, clear of a full third line (text ends at width-4)
    patch_words(writer, ov4, 0x801420B8, [0x24A5FFF8], [0x24A5FFFC], "ov4_dialogue_icon_x")
    patch_words(writer, ov4, 0x801420C0, [0x24C6FFF8], [0x24C6FFFA], "ov4_dialogue_icon_y")
    # Yes/No boxes are exactly as wide as their text: add 4 px so the last letter doesn't touch the frame.
    patch_words(writer, ov0, 0x800405D4, [0x00402825], [0x24450004], "ov0_confirm_box_margin")
