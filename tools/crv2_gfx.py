"""Custom Robo V2 graphics codecs (CI8 + RGB5A1 TLUT, RGBA16 + 8-byte header)."""
from __future__ import annotations

import struct
from typing import Any

from PIL import Image


def rgb5a1_to_rgba(v: int) -> tuple[int, int, int, int]:
    """Expand big-endian 16-bit N64 RGB5A1 into exact round-trippable 8-bit RGBA."""
    r5 = (v >> 11) & 0x1F
    g5 = (v >> 6) & 0x1F
    b5 = (v >> 1) & 0x1F
    a = 255 if (v & 1) else 0
    return (
        (r5 << 3) | (r5 >> 2),
        (g5 << 3) | (g5 >> 2),
        (b5 << 3) | (b5 >> 2),
        a,
    )


def rgba_to_rgb5a1(r: int, g: int, b: int, a: int) -> int:
    """Pack 8-bit RGBA into N64 16-bit RGB5A1 (bit-exact inverse of rgb5a1_to_rgba)."""
    return ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (1 if a >= 128 else 0)


def _decode_tlut(tlut_bytes: bytes) -> tuple[list[int], bytes]:
    vals = struct.unpack_from(">256H", tlut_bytes, 0)
    rgb: list[int] = []
    alpha = bytearray(256)
    for i, v in enumerate(vals):
        r, g, b, a = rgb5a1_to_rgba(v)
        rgb.extend((r, g, b))
        alpha[i] = a
    return rgb, bytes(alpha)


def decode_ci8_tlut(raw: bytes, width: int, height: int) -> tuple[Image.Image, dict[str, Any]]:
    """Decode N64 CI8 + 512B big-endian RGB5A1 TLUT (header-first) into paletted PIL Image."""
    expected = 512 + width * height
    if len(raw) != expected:
        raise ValueError(f"CI8+TLUT length {len(raw)} != expected {expected} ({width}x{height})")
    tlut = raw[:512]
    pixels = raw[512:]
    rgb, alpha = _decode_tlut(tlut)
    img = Image.frombytes("P", (width, height), pixels)
    img.putpalette(rgb, rawmode="RGB")
    img.info["transparency"] = alpha
    meta = {
        "format": "ci8_tlut",
        "width": width,
        "height": height,
        "tlut_hex": tlut.hex(),
    }
    return img, meta


def encode_ci8_tlut(img: Image.Image, meta: dict[str, Any] | None = None) -> bytes:
    """Encode PIL Image (mode 'P' with matching palette or RGBA) to 512B RGB5A1 TLUT + CI8."""
    w, h = img.size
    if meta is not None:
        mw, mh = meta["width"], meta["height"]
        if (w, h) != (mw, mh):
            raise ValueError(f"Image size {w}x{h} != expected {mw}x{mh}")
        tlut_raw = bytes.fromhex(meta["tlut_hex"])
        if img.mode == "P":
            orig_rgb, orig_alpha = _decode_tlut(tlut_raw)
            cur_rgb = list(img.getpalette() or [])[:768]
            cur_trns = img.info.get("transparency")
            if isinstance(cur_trns, (bytes, bytearray)):
                cur_alpha = bytes(cur_trns) + b"\xff" * max(0, 256 - len(cur_trns))
            else:
                cur_alpha = orig_alpha
            if len(cur_rgb) == len(orig_rgb) and cur_rgb == orig_rgb and cur_alpha[:256] == orig_alpha:
                pix = img.tobytes()
                if len(pix) != w * h:
                    raise ValueError(f"Pixel length mismatch: {len(pix)} != {w * h}")
                return tlut_raw + pix

    rgba = img.convert("RGBA")
    src = rgba.tobytes()
    # Map every pixel to its quantized 16-bit RGB5A1 value first.
    qvals: list[int] = [
        rgba_to_rgb5a1(src[i], src[i + 1], src[i + 2], src[i + 3])
        for i in range(0, len(src), 4)
    ]
    unique = list(dict.fromkeys(qvals))
    if len(unique) <= 256:
        lut = unique + [0] * (256 - len(unique))
        color_to_idx = {v: idx for idx, v in enumerate(unique)}
        indices = bytes(color_to_idx[v] for v in qvals)
        tlut_out = struct.pack(">256H", *lut)
        return tlut_out + indices

    # More than 256 distinct RGB5A1 colors -> quantize via Pillow FASTOCTREE.
    quant = rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    qpal = quant.getpalette("RGBA") or []
    lut = [0] * 256
    for i in range(min(256, len(qpal) // 4)):
        lut[i] = rgba_to_rgb5a1(qpal[4 * i], qpal[4 * i + 1], qpal[4 * i + 2], qpal[4 * i + 3])
    return struct.pack(">256H", *lut) + quant.tobytes()


def decode_ci4_tlut(raw: bytes, width: int, height: int) -> tuple[Image.Image, dict[str, Any]]:
    """Decode a 16-colour RGB5A1 TLUT + CI4 pixels (battle stage textures) into a paletted PIL Image."""
    if len(raw) != 32 + width * height // 2:
        raise ValueError(f"CI4+TLUT length {len(raw)} != expected {32 + width * height // 2} ({width}x{height})")
    rgb, alpha = _decode_tlut(raw[:32].ljust(512, b"\x00"))
    img = Image.frombytes("P", (width, height), bytes(n for b in raw[32:] for n in (b >> 4, b & 15)))
    img.putpalette(rgb, rawmode="RGB")
    img.info["transparency"] = alpha
    return img, {"format": "ci4_tlut", "width": width, "height": height, "tlut_hex": raw[:32].hex()}


def encode_ci4_tlut(img: Image.Image, meta: dict[str, Any]) -> bytes:
    """Encode a paletted PIL Image that keeps the original palette (gen_gfx.py's save() does)."""
    pix = img.tobytes()
    if img.mode != "P" or img.size != (meta["width"], meta["height"]) or max(pix) > 15:
        raise ValueError(f"{img.mode} {img.size}: expected the original size and 16-colour palette")
    return bytes.fromhex(meta["tlut_hex"]) + bytes(a << 4 | b for a, b in zip(pix[::2], pix[1::2]))


def decode_rgba16_hdr(raw: bytes, width: int, height: int) -> tuple[Image.Image, dict[str, Any]]:
    """Decode N64 8-byte header + big-endian RGB5A1 pixels into RGBA PIL Image."""
    expected = 8 + width * height * 2
    if len(raw) != expected:
        raise ValueError(f"RGBA16+hdr length {len(raw)} != expected {expected} ({width}x{height})")
    hdr = raw[:8]
    vals = struct.unpack_from(f">{width * height}H", raw, 8)
    rgba = bytearray(width * height * 4)
    pos = 0
    for v in vals:
        r, g, b, a = rgb5a1_to_rgba(v)
        rgba[pos] = r
        rgba[pos + 1] = g
        rgba[pos + 2] = b
        rgba[pos + 3] = a
        pos += 4
    img = Image.frombytes("RGBA", (width, height), bytes(rgba))
    meta = {
        "format": "rgba16_hdr",
        "width": width,
        "height": height,
        "header_hex": hdr.hex(),
    }
    return img, meta


def encode_rgba16_hdr(img: Image.Image, meta: dict[str, Any]) -> bytes:
    """Encode RGBA PIL Image + stored 8-byte header back into N64 RGBA16 block."""
    w, h = img.size
    mw, mh = meta["width"], meta["height"]
    if (w, h) != (mw, mh):
        raise ValueError(f"Image size {w}x{h} != expected {mw}x{mh}")
    hdr = bytes.fromhex(meta["header_hex"])
    if len(hdr) != 8:
        raise ValueError(f"Expected 8-byte header, got {len(hdr)}")
    rgba = img.convert("RGBA").tobytes()
    vals = [
        rgba_to_rgb5a1(rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3])
        for i in range(0, len(rgba), 4)
    ]
    return hdr + struct.pack(f">{w * h}H", *vals)
