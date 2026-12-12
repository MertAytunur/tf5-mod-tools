"""DXT1 decoder (PSP GIM format 8) -> RGB bytes, and a small RGB PNG writer."""
import struct, zlib

def _c565(v):
    return ((v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)

def dxt1(data, w, h, psp=True):
    """PSP DXT1 blocks: u32 2-bit indices first, then the two u16 RGB565 colours (reverse of PC order; confirmed visually on TF6 card art)."""
    out = bytearray(w * h * 3); p = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            if psp: bits, c0, c1 = struct.unpack_from('<IHH', data, p)
            else: c0, c1, bits = struct.unpack_from('<HHI', data, p)
            p += 8
            a, b = _c565(c0), _c565(c1)
            if c0 > c1: pal = [a, b, tuple((2 * x + y) // 3 for x, y in zip(a, b)), tuple((x + 2 * y) // 3 for x, y in zip(a, b))]
            else: pal = [a, b, tuple((x + y) // 2 for x, y in zip(a, b)), (0, 0, 0)]
            for y in range(4):
                for x in range(4):
                    c = pal[bits >> (2 * (4 * y + x)) & 3]
                    o = ((by + y) * w + bx + x) * 3
                    out[o:o + 3] = bytes(c)
    return bytes(out)

def png_rgb(w, h, rgb):
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    raw = b''.join(b'\0' + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
