"""Exact 12-bit LZSS codec matching Custom Robo V2's FUN_80027250.

Container format (12-byte big-endian header + bitstream + 0-3 pad bytes):
  uint32 w0         Total 4-byte-aligned ROM block size: ((12 + len(stream) + 3) & ~3)
  uint32 w1         len(stream) + 4  (decoder stops at buf + 8 + w1 == buf + 12 + len(stream))
  uint32 decomp_sz  Exact decompressed byte count

Bitstream / ring buffer:
  4096-byte ring buffer zero-initialized, initial write cursor rpos = 0xFEE.
  Flag bytes read LSB-first (8 items per flag byte, or truncated cleanly at stream end):
    bit == 1: 1 literal byte b -> append b to output & ring[rpos], rpos = (rpos + 1) & 0xFFF
    bit == 0: 2 bytes (b1, b2) -> off = b1 | ((b2 & 0xF0) << 4), length = (b2 & 0x0F) + 3
              Copy `length` bytes from ring[off++ & 0xFFF] to output & ring[rpos++ & 0xFFF].
"""
from __future__ import annotations

import struct

RING_SIZE = 4096
RING_MASK = RING_SIZE - 1
INIT_RPOS = 0xFEE
MIN_MATCH = 3
MAX_MATCH = 18
MAX_DIST = 4095


def decompress_with_header(buf: bytes | memoryview) -> tuple[bytes, int, int, int]:
    """Decompress a single FUN_80027250 LZSS block, returning (raw, w0, w1, decomp_sz)."""
    mv = memoryview(buf)
    w0, w1, decomp_sz = struct.unpack_from(">III", mv, 0)
    if w1 < 4:
        raise ValueError(f"Invalid LZSS header w1={w1:#x} (< 4)")
    stream_end = 12 + (w1 - 4)
    stream = mv[12:stream_end]
    stream_len = len(stream)

    ring = bytearray(RING_SIZE)
    rpos = INIT_RPOS
    out = bytearray()
    i = 0
    flags = 0

    while True:
        flags >>= 1
        if (flags & 0x100) == 0:
            if i >= stream_len:
                break
            flags = stream[i] | 0xFF00
            i += 1
        if flags & 1:
            if i >= stream_len:
                break
            b = stream[i]
            i += 1
            out.append(b)
            ring[rpos] = b
            rpos = (rpos + 1) & RING_MASK
        else:
            if i + 1 >= stream_len:
                break
            b1 = stream[i]
            b2 = stream[i + 1]
            i += 2
            off = b1 | ((b2 & 0xF0) << 4)
            length = (b2 & 0x0F) + MIN_MATCH
            for _ in range(length):
                b = ring[off]
                off = (off + 1) & RING_MASK
                out.append(b)
                ring[rpos] = b
                rpos = (rpos + 1) & RING_MASK

    return bytes(out), w0, w1, decomp_sz


def decompress(buf: bytes | memoryview) -> bytes:
    """Decompress an FUN_80027250 LZSS block and verify its decompressed size."""
    raw, _w0, _w1, decomp_sz = decompress_with_header(buf)
    if len(raw) != decomp_sz:
        raise ValueError(f"Decompressed size mismatch: got {len(raw)}, header says {decomp_sz}")
    return raw


def compress(raw: bytes, max_chain: int = 64) -> bytes:
    """Compress raw bytes into a 4-byte-aligned FUN_80027250 LZSS container."""
    n = len(raw)
    if n == 0:
        return struct.pack(">III", 12, 4, 0)

    head: dict[int, int] = {}
    prev = [-1] * n

    def insert(pos: int) -> None:
        if pos + 2 < n:
            key = (raw[pos] << 16) | (raw[pos + 1] << 8) | raw[pos + 2]
            prev[pos] = head.get(key, -1)
            head[key] = pos

    def best_match(pos: int) -> tuple[int, int]:
        """Return (length, ring_off) for the best match at raw[pos], or (0, 0)."""
        rem = n - pos
        if rem < MIN_MATCH:
            return 0, 0
        max_len = MAX_MATCH if rem >= MAX_MATCH else rem
        rpos = (INIT_RPOS + pos) & RING_MASK
        best_len = 0
        best_off = 0

        # Zero-init ring region: slots 0xFDC..0xFED (4060..4077) are zero and never written before pos == 4078.
        # Restricting pos < 4060 guarantees zero overlap with writes at rpos..rpos+17.
        if pos < 4060 and raw[pos] == 0 and raw[pos + 1] == 0 and raw[pos + 2] == 0:
            k = 3
            while k < max_len and raw[pos + k] == 0:
                k += 1
            best_len = k
            best_off = 0xFDC

        # Distance-1 self-copy (fast RLE for repeated byte runs)
        if best_len < max_len and pos > 0 and raw[pos] == raw[pos - 1] and raw[pos + 1] == raw[pos] and raw[pos + 2] == raw[pos]:
            k = 3
            b0 = raw[pos]
            while k < max_len and raw[pos + k] == b0:
                k += 1
            if k > best_len:
                best_len = k
                best_off = (rpos - 1) & RING_MASK

        if best_len < max_len:
            key = (raw[pos] << 16) | (raw[pos + 1] << 8) | raw[pos + 2]
            cand = head.get(key, -1)
            steps = 0
            limit = pos - MAX_DIST
            while cand >= 0 and cand >= limit and steps < max_chain:
                steps += 1
                # Quick skip using last char of current best_len if within bounds
                if best_len < MIN_MATCH or raw[cand + best_len] == raw[pos + best_len]:
                    k = 0
                    while k < max_len and raw[cand + k] == raw[pos + k]:
                        k += 1
                    if k >= MIN_MATCH and k > best_len:
                        best_len = k
                        best_off = (INIT_RPOS + cand) & RING_MASK
                        if best_len == max_len:
                            break
                cand = prev[cand]

        return best_len, best_off

    stream = bytearray()
    pos = 0
    while pos < n:
        flag_pos = len(stream)
        stream.append(0)
        flags = 0
        for bit in range(8):
            if pos >= n:
                break
            mlen, moff = best_match(pos)
            # Lazy 1-byte lookahead check if match is short (< max_match) and next byte has longer match
            if mlen >= MIN_MATCH and mlen < MAX_MATCH - 1 and pos + 1 < n:
                insert(pos)
                next_len, _ = best_match(pos + 1)
                if next_len > mlen + 1:
                    mlen = 0
            if mlen >= MIN_MATCH:
                b1 = moff & 0xFF
                b2 = ((moff >> 4) & 0xF0) | ((mlen - MIN_MATCH) & 0x0F)
                stream.append(b1)
                stream.append(b2)
                for k in range(mlen):
                    p_k = pos + k
                    if p_k + 2 < n:
                        key_k = (raw[p_k] << 16) | (raw[p_k + 1] << 8) | raw[p_k + 2]
                        if head.get(key_k, -1) != p_k:
                            prev[p_k] = head.get(key_k, -1)
                            head[key_k] = p_k
                pos += mlen
            else:
                flags |= 1 << bit
                stream.append(raw[pos])
                if pos + 2 < n:
                    key = (raw[pos] << 16) | (raw[pos + 1] << 8) | raw[pos + 2]
                    if head.get(key, -1) != pos:
                        prev[pos] = head.get(key, -1)
                        head[key] = pos
                pos += 1
        stream[flag_pos] = flags

    w1 = len(stream) + 4
    w0 = (12 + len(stream) + 3) & ~3
    pad = w0 - (12 + len(stream))
    return struct.pack(">III", w0, w1, n) + bytes(stream) + (b"\x00" * pad)
