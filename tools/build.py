"""Rebuild decks from ../decks/*.txt into the decrypted EBOOT and write a patched ISO copy.
usage: python build.py [--test] [--no-iso]
  (default)  -> ../TF5_mod_stable.iso   black-and-white game icon; only changes confirmed working in play
  --test     -> ../TF5_mod_test.iso     purple/amber game icon; stable changes + the experiments in TEST_FEATURES
The original ISO is never modified. Both builds have the same game ID, so PPSSPP shares save data between them."""
import sys, os, re, struct, shutil, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ehp, tfdeck, export_decks, isopatch, isoicon
ROOT = os.path.abspath(os.path.join(HERE, '..'))
ORIG_ISO = r"D:\PSP\Yu-Gi-Oh! 5D's - Tag Force 5 (USA) (En,Fr,De,Es,It).iso"
TEST = '--test' in sys.argv
OUT_ISO = os.path.join(ROOT, 'TF5_mod_test.iso' if TEST else 'TF5_mod_stable.iso')
TEST_FEATURES = {'plain_eboot', 'dedup', 'blank_names'}   # experiments built into the test ISO only
# 'plain_eboot': write the decrypted EBOOT even when nothing in it changed, so the test ISO always exercises it.
# 'dedup': byte-identical decks share one copy in the deck archive (frees ~4.3 KB) - only used when decks do not fit.
# 'blank_names': if still too big, empty the j/f/g/i/s deck-name tables (keeps e, the English one).
FEATURE = lambda name: TEST and name in TEST_FEATURES
EBOOT_PATH, BOOT_PATH = '/PSP_GAME/SYSDIR/EBOOT.BIN', '/PSP_GAME/SYSDIR/BOOT.BIN'
EBOOT_SIZE = 1575076   # plain ELF size, from the ~PSP header of the encrypted EBOOT (1,575,424 bytes on disc)
EHP_OFF = export_decks.EHP_OFF
EXTRA_KINDS = {0x05, 0x07, 0x23, 0x25, 0x27, 0x2B}   # Fusion, Synchro, Synchro Tuner, Dark Synchro (TF5 has no Xyz)

def parse_txt(path, C, byname):
    secs = {'main': [], 'extra': [], 'side': []}
    cur = None
    for ln, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = re.sub(r'(^|\s)#(?!\d).*$', '', raw).strip()
        if not line: continue
        m = re.match(r'\[(main|extra|side)\]', line)
        if m: cur = secs[m.group(1)]; continue
        if cur is None: raise SystemExit(f'{path}:{ln}: card before any [section]')
        cnt = 1
        m = re.match(r'(\d)\s*x\s+(.*)', line, re.I)
        if m: cnt, line = int(m.group(1)), m.group(2).strip()
        m = re.match(r'(\d{4,5})(\s|$)', line)
        if m:
            cid = int(m.group(1))
            if cid not in C: raise SystemExit(f'{path}:{ln}: unknown card id {cid}')
        else:
            cid = byname.get(line.lower())
            if cid is None: raise SystemExit(f'{path}:{ln}: unknown card name "{line}" (see card_list.tsv)')
        cur += [cid] * cnt
    return secs

def blank(tbl):
    """Keep the string count but make every name empty (count, header 12, table size, offsets all 0, one empty string)."""
    cnt = struct.unpack_from('<I', tbl, 0)[0]
    return struct.pack('<III', cnt, 12, 12 + cnt * 4) + bytes(cnt * 4 + 2)

def build_decks(eboot, C, byname):
    files, total = export_decks.load_archive(bytes(eboot))
    changed, new_files = [], []
    for name, data in files:
        m = re.match(r'RCP(\d+)\.ydc', name)
        if m:
            g = glob.glob(os.path.join(ROOT, 'decks', m.group(1) + ' *.txt'))
            if len(g) == 1:
                s = parse_txt(g[0], C, byname)
                hdr = tfdeck.parse_ydc(data)[0]
                nd = tfdeck.build_ydc(hdr, s['main'], s['extra'], s['side'])
                if nd != data:
                    label = os.path.basename(g[0])
                    if not 40 <= len(s['main']) <= 60: raise SystemExit(f'{label}: main deck has {len(s["main"])} cards (must be 40-60)')
                    if len(s['extra']) > 15: raise SystemExit(f'{label}: extra deck has {len(s["extra"])} cards (max 15)')
                    if len(s['side']) > 15: raise SystemExit(f'{label}: side deck has {len(s["side"])} cards (max 15)')
                    for cid, k in collections.Counter(s['main'] + s['extra'] + s['side']).items():
                        if k > 3: print(f'  warning: {label}: {k} copies of {C[cid]}')
                    changed.append(f'{label}  ({len(s["main"])}/{len(s["extra"])}/{len(s["side"])})')
                    data = nd
        new_files.append((name, data))
    if not changed:
        print(f'0 decks changed; deck archive left as in the original EBOOT')
        return False
    # The archive (120,896 bytes) has no unused bytes and the next EHP follows right after it: a plain repack is the
    # same size as the original, so decks can only grow by what other decks shrink, unless the test features are on.
    tag = bytes(eboot[EHP_OFF + 8:EHP_OFF + 12])
    arc = ehp.pack(new_files, tag)
    if len(arc) > total and FEATURE('dedup'):
        arc = ehp.pack(new_files, tag, dedup=True)
        print('note: identical decks now share one copy in the archive')
    if len(arc) > total and FEATURE('blank_names'):
        new_files = [(n, blank(d) if re.match(r'recipe_name_[jfgis]\.bin', n) else d) for n, d in new_files]
        arc = ehp.pack(new_files, tag, dedup=True)
        print('note: emptied recipe_name_j/f/g/i/s.bin (deck names except English) to make room for bigger decks')
    used = len(arc)
    if len(arc) > total:
        raise SystemExit(f'deck archive is {len(arc) - total} bytes too big for its slot in EBOOT.BIN (2 bytes per card). '
                         + ('Trim decks.' if TEST else 'Trim decks, or build the test ISO (--test), which can share identical decks and empty the non-English deck names.'))
    arc = bytearray(arc + b'\0' * (total - len(arc)))
    struct.pack_into('<I', arc, 4, total)
    eboot[EHP_OFF:EHP_OFF + total] = arc
    print(f'{len(changed)} deck(s) changed; archive uses {used}/{total} bytes')
    for c in changed: print('  ', c)
    return True

def main():
    C = cards.load()
    byname = {v.lower(): k for k, v in C.items()}
    eboot = bytearray(open(export_decks.EBOOT, 'rb').read())
    assert len(eboot) == EBOOT_SIZE
    changed = build_decks(eboot, C, byname)
    write_eboot = changed or FEATURE('plain_eboot')
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'build', 'EBOOT.BIN'), 'wb').write(eboot)
    if '--no-iso' in sys.argv: return
    if not os.path.exists(OUT_ISO):
        print(f'copying original ISO to {os.path.basename(OUT_ISO)} (one time, ~1.6 GB)...')
        shutil.copyfile(ORIG_ISO, OUT_ISO)
    with open(OUT_ISO, 'r+b') as f:
        # The game boots EBOOT.BIN, which is encrypted on the disc. As in TF3, the modded plain ELF is written over its
        # sectors (zero padded; the directory record gets the ELF size) and into BOOT.BIN (all zeros on the disc).
        # With nothing changed, the original encrypted EBOOT and empty BOOT.BIN are put back.
        with open(ORIG_ISO, 'rb') as o:
            for path in (EBOOT_PATH, BOOT_PATH):
                _, lba, size = isopatch.find_record(o, path); o.seek(lba * 2048); orig = o.read(size)
                if write_eboot:
                    isopatch.replace_in_place(f, path, bytes(eboot))
                else:
                    isopatch.replace_in_place(f, path, orig)
        print('EBOOT:', 'decrypted, modded' if write_eboot else 'original (encrypted)')
        # game icon / background recoloured so the two builds are easy to tell apart in PPSSPP
        with open(ORIG_ISO, 'rb') as o:
            for path in ('/PSP_GAME/ICON0.PNG', '/PSP_GAME/PIC1.PNG'):
                _, lba, size = isopatch.find_record(o, path); o.seek(lba * 2048); png = o.read(size)
                isopatch.replace_in_place(f, path, isoicon.duotone(png) if TEST else isoicon.black_and_white(png))
        print('icon:', 'purple/amber (test build)' if TEST else 'black and white (stable build)')
    print('wrote', OUT_ISO)

if __name__ == '__main__':
    main()
