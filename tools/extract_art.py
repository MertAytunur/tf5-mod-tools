"""Extract a 64x64 picture of every card from card/cardm_e.cip in the original ISO to ../card_art/<card id>.png.
cardm_e.cip: header u32 at 0x14 = first id, 0x18 = last id, 0x1C = table offset (0x30), 0x20 = sectors per entry (1);
table of 8-byte entries per id: u32 sector (bit 31 = pointer to a list of alternates; first one taken).
Each entry is raw 64x64 PSP DXT1 (2048 bytes, no GIM header)."""
import struct, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, dxt
ISO = r"D:\PSP\Yu-Gi-Oh! 5D's - Tag Force 5 (USA) (En,Fr,De,Es,It).iso"
OUT = os.path.join(HERE, '..', 'card_art')

def main():
    lba = None
    for line in open(os.path.join(HERE, '..', 'filelist.txt'), encoding='utf-8'):
        p = line.split(None, 2)
        if len(p) == 3 and p[2].strip().endswith('/card/cardm_e.cip'): lba = int(p[0])
    os.makedirs(OUT, exist_ok=True)
    C = cards.load(); n = bad = 0
    with open(ISO, 'rb') as f:
        base = lba * 2048
        f.seek(base); hsize = struct.unpack('<I', f.read(0x14)[0x10:0x14])[0]
        f.seek(base); hdr = f.read(hsize + 0x1000)
        first, last, hs, unit = struct.unpack_from('<IIII', hdr, 0x14)
        for cid in sorted(C):
            if not first <= cid <= last: bad += 1; continue
            v = struct.unpack_from('<I', hdr, hs + (cid - first) * 8)[0]
            if v & 0x80000000: v = struct.unpack_from('<I', hdr, v & 0x7fffffff)[0] & 0x7fffffff
            if v == 0: bad += 1; print('no art', cid, C[cid]); continue
            f.seek(base + v * 2048); d = f.read(2048)
            open(os.path.join(OUT, f'{cid}.png'), 'wb').write(dxt.png_rgb(64, 64, dxt.dxt1(d, 64, 64))); n += 1
    print('extracted', n, 'pictures; missing', bad)
main()
