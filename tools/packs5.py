"""TF5 pack table: read it and patch all four copies the same way.
61 packs x 12 bytes: u32 a (cards-per-pack<<2 | saved state, filled at run time), u16 price, u16 type, u32 ptr ->
4 rarity tiers of (u32 list vaddr, u32 count) -> u16 card ids. The game keeps four identical copies (binary notes
section 7): EBOOT vaddr 0xEC978, rel_shop 0x2303C, rel_story 0x1FC64 and 0x23EE8. They must stay identical.
Patches: half price; every playable card obtainable (each missing card replaces a spare copy - a card that also sits
in another list - in tier 1 of the larger packs, so no list changes size).
  python packs5.py      report: missing cards and the planned swaps"""
import sys, os, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards
COPIES = [('EBOOT', 0xEC978), ('rel_shop', 0x2303C), ('rel_story', 0x1FC64), ('rel_story', 0x23EE8)]
NPACKS = 61
TARGET_PACKS = [42, 23, 35, 48, 49, 51, 52, 57]   # packs that hold spare copies in tier >= 1
TOKEN = 0x15

def lists(buf, base, va):
    """{(pack, tier): (list vaddr, count)} and the packs' (price offset) positions."""
    out = {}
    for i in range(NPACKS):
        ptr = struct.unpack_from('<I', buf, va + base + 12 * i + 8)[0]
        for k in range(4):
            out[(i, k)] = struct.unpack_from('<II', buf, ptr + base + 8 * k)
    return out

def contents(buf, base, va):
    L = lists(buf, base, va)
    return {key: list(struct.unpack_from(f'<{n}H', buf, lp + base)) for key, (lp, n) in L.items()}, L

def plan_swaps(buf, base, va):
    """[(pack, tier, index, old card, new card)] computed on one copy (the same in every copy)."""
    C = cards.load()
    prop = open(os.path.join(cards.D, 'CARD_Prop.bin'), 'rb').read()
    kind = {struct.unpack_from('<H', prop, i * 8)[0] & 0x3fff: struct.unpack_from('<I', prop, i * 8 + 4)[0] & 0x3f
            for i in range(1, len(prop) // 8)}
    cont, L = contents(buf, base, va)
    # physical entries: a list shared by two packs is one list
    phys = {}
    for key, (lp, n) in sorted(L.items()):
        phys.setdefault(lp, key)
    where = collections.defaultdict(list)          # card -> [(pack, tier, index)] over physical lists
    for lp, key in phys.items():
        for j, c in enumerate(cont[key]): where[c].append((key[0], key[1], j))
    missing = [c for c in sorted(C) if c not in where and kind.get(c) != TOKEN]
    # spare = an entry whose card has another physical copy; take them per target pack, tier 1 first
    spare = {p: [] for p in TARGET_PACKS}
    count = {c: len(v) for c, v in where.items()}
    for c, locs in where.items():
        for (p, k, j) in locs:
            if p in spare and k >= 1: spare[p].append((k, j, c))
    for p in spare: spare[p].sort()
    swaps, used, ti = [], set(), 0
    for m in missing:
        for _ in range(len(TARGET_PACKS)):
            p = TARGET_PACKS[ti % len(TARGET_PACKS)]; ti += 1
            pick = next(((k, j, c) for (k, j, c) in spare[p] if (p, k, j) not in used and count[c] > 1), None)
            if pick:
                k, j, c = pick; used.add((p, k, j)); count[c] -= 1
                swaps.append((p, k, j, c, m)); break
        else:
            raise SystemExit(f'no spare entry left for {C[m]}')
    return swaps, missing

def apply(buf, name, swaps, half_price):
    """Patch every copy of the table found in this file (bytes in, bytes out)."""
    import prxlink
    b = bytearray(buf); base = prxlink.seg_off(buf)
    for f, va in COPIES:
        if f != name: continue
        _, L = contents(b, base, va)
        for (p, k, j, old, new) in swaps:
            lp, n = L[(p, k)]
            o = lp + base + 2 * j
            assert struct.unpack_from('<H', b, o)[0] == old, f'{name}: pack {p} tier {k} entry {j} is not card {old}'
            struct.pack_into('<H', b, o, new)
        if half_price:
            for i in range(NPACKS):
                o = va + base + 12 * i + 4
                struct.pack_into('<H', b, o, struct.unpack_from('<H', b, o)[0] // 2)
    return bytes(b)

if __name__ == '__main__':
    import re5
    sys.stdout.reconfigure(encoding='utf-8')
    d, base = re5.load('EBOOT')
    swaps, missing = plan_swaps(d, base, 0xEC978)
    C = cards.load()
    for p, k, j, old, new in swaps: print(f'pack {p:2d} tier {k} #{j:3d}: {C[old]}  ->  {C[new]}')
    print(len(missing), 'cards added')
