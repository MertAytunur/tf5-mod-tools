"""Rebuild decks from ../decks/*.txt into the decrypted EBOOT and write a patched ISO copy.
usage: python build.py [--test] [--no-iso] [--skip-bad-decks]
  (default)  -> ../TF5_mod_stable.iso   black-and-white game icon; only changes confirmed working in play
  --test     -> ../TF5_mod_test.iso     purple/amber game icon; stable changes + the experiments in TEST_FEATURES
The original ISO is never modified. Both builds have the same game ID, so PPSSPP shares save data between them."""
import sys, os, re, struct, shutil, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ehp, tfdeck, export_decks, isopatch, isoicon, packs5, prxlink, stadium_singles
ROOT = os.path.abspath(os.path.join(HERE, '..'))
ORIG_ISO = r"D:\PSP\Yu-Gi-Oh! 5D's - Tag Force 5 (USA) (En,Fr,De,Es,It).iso"
TEST = '--test' in sys.argv
OUT_ISO = os.path.join(ROOT, 'TF5_mod_test.iso' if TEST else 'TF5_mod_stable.iso')
STABLE_FEATURES = {'dp_x2', 'packs_on_sale', 'half_price', 'forbidden_one', 'all_cards', 'blank_j', 'stadium_singles'}   # confirmed in play by the owner (2026-12-12)
TEST_FEATURES = {'plain_eboot', 'dedup', 'blank_names'}   # experiments built into the test ISO only
# 'dp_x2': duel DP reward doubled (rel_duel_mgr). 'packs_on_sale': a pack that was ever unlocked stays on sale (rel_shop).
# 'forbidden_one': one forbidden card allowed in the player's deck after one finished story (TF3: 6).
# 'half_price': pack prices halved; 'all_cards': the 39 playable cards no pack had are put into packs (pack table, 4 copies).
# 'plain_eboot': write the decrypted EBOOT even when nothing in it changed, so the test ISO always exercises it.
# 'blank_j': always empty recipe_name_j.bin (Japanese deck names, 17 KB; the US game offers only E/F/G/I/S) - frees ~15 KB.
# 'dedup': byte-identical decks share one copy in the deck archive (frees ~4.3 KB) - only used when decks do not fit.
# 'stadium_singles': the daily Duel Stadium tournament can be entered without a partner and is then played as single
#   duels (story script + text; tools/stadium_singles.py). The rebuilt files are bigger, so they are moved past the end
#   of the original image.
# 'blank_names': if still too big, empty the j/f/g/i/s deck-name tables (keeps e, the English one).
FEATURE = lambda name: name in STABLE_FEATURES or (TEST and name in TEST_FEATURES)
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
                    err = (f'main deck has {len(s["main"])} cards (must be 40-60)' if not 40 <= len(s['main']) <= 60 else
                           f'extra deck has {len(s["extra"])} cards (max 15)' if len(s['extra']) > 15 else
                           f'side deck has {len(s["side"])} cards (max 15)' if len(s['side']) > 15 else None)
                    if err and '--skip-bad-decks' in sys.argv:
                        print(f'  SKIPPED {label}: {err} - the game keeps the original deck in this build')
                        new_files.append((name, data)); continue
                    if err: raise SystemExit(f'{label}: {err} (or build with --skip-bad-decks)')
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
    if FEATURE('blank_j'):
        new_files = [(n, blank(d) if n == 'recipe_name_j.bin' else d) for n, d in new_files]
        print('note: emptied recipe_name_j.bin (Japanese deck names)')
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

MODDIR = os.path.join(ROOT, 'extracted', 'PSP_GAME', 'USRDIR', 'gmodule')

def patch_words(buf, name, va, old, new, what):
    """Replace instruction words at vaddr va, after checking the original ones."""
    o = va + prxlink.seg_off(buf)
    cur = struct.unpack_from(f'<{len(old)}I', buf, o)
    assert cur == tuple(old), f'{what}: unexpected code at {name} 0x{va:X}: {[hex(x) for x in cur]}'
    struct.pack_into(f'<{len(new)}I', buf, o, *new)

def patch_modules(eboot):
    """Game-code patches. Returns {module name: bytes} for the modules that changed; patches the EBOOT in place.
    Returns whether the EBOOT changed."""
    mods = {}
    def mod(name):
        if name not in mods: mods[name] = bytearray(open(os.path.join(MODDIR, name + '.prx'), 'rb').read())
        return mods[name]
    eboot_changed = False
    if FEATURE('dp_x2'):
        # rel_duel_mgr: the duel reward (s2) is handed to addDP (EBOOT 0x506CC) by 'move a0, s2' at 0x9948 (bnel delay
        # slot) and 0x9970; both become 'sll a0, s2, 1'. The result screen still shows the undoubled figure.
        m = mod('rel_duel_mgr')
        for va in (0x9948, 0x9970): patch_words(m, 'rel_duel_mgr', va, [0x02402021], [0x00122040], 'dp_x2')
        print('DP: duel reward x2')
    if FEATURE('packs_on_sale'):
        # rel_shop 0xB030 copies every pack's saved 2-bit state (0 hidden, 1 not on sale, 2 on sale) into the pack table
        # the shop reads. 0xB098-0xB0AC: state & 3 -> (state != 0) * 2, so a pack once unlocked stays on sale.
        patch_words(mod('rel_shop'), 'rel_shop', 0xB098,
                    [0x92040000, 0x30430003, 0x2402FFFC, 0x00821024, 0x00431025, 0xA2020000],
                    [0x92040000,    # lbu  a0, 0(s0)
                     0x0002182B,    # sltu v1, zero, v0
                     0x00031840,    # sll  v1, v1, 1
                     0x308400FC,    # andi a0, a0, 0xFC
                     0x00831025,    # or   v0, a0, v1
                     0xA2020000],   # sb   v0, 0(s0)
                    'packs_on_sale')
        # rel_shop 0xC65C-0xC694: pack 58 Generation Gap goes on sale if one of three 'older Tag Force UMD recognised'
        # checks passes; the 'beql v0, zero' at 0xC684 that skips the setter becomes a nop (its delay slot
        # 'move a0, zero' is then overwritten by 'li a0, 58'), so it is always put on sale. (TF3 did the same.)
        patch_words(mod('rel_shop'), 'rel_shop', 0xC684, [0x50400005], [0], 'packs_on_sale (Generation Gap)')
        # rel_shop 0xBFB8-0xC010: pack 46 Picking Flowers goes on sale when five checks (EBOOT 0x542E4 with 1,3,4,2,5 =
        # the vending-machine meals) all pass; each failing check branches past the setter ('beq v0, zero, 0xC014',
        # nop delay slots). Owner, 2026-12-12: "make picking flowers availible at start as well" -> the five branches
        # become nops, so the pack is on sale from the first shop visit.
        for va in (0xBFC0, 0xBFD0, 0xBFE0, 0xBFF0, 0xC000):
            patch_words(mod('rel_shop'), 'rel_shop', va, [0x10400000 | ((0xC014 - va - 4) >> 2)], [0], 'packs_on_sale (Picking Flowers)')
        print('packs: unlocked packs stay on sale; Generation Gap and Picking Flowers on sale from the start')
    if FEATURE('half_price') or FEATURE('all_cards'):
        d, base = bytes(eboot), prxlink.seg_off(bytes(eboot))
        swaps = packs5.plan_swaps(d, base, packs5.COPIES[0][1])[0] if FEATURE('all_cards') else []
        half = FEATURE('half_price')
        eboot[:] = packs5.apply(bytes(eboot), 'EBOOT', swaps, half); eboot_changed = True
        for name in ('rel_shop', 'rel_story'):
            mods[name] = bytearray(packs5.apply(bytes(mod(name)), name, swaps, half))
        print(f'packs: {len(swaps)} missing cards added' + (', prices halved' if half else ''))
    if FEATURE('forbidden_one'):
        # Unlock byte at save base (EBOOT 0x2F928) + 0x31961: bit 0 = one forbidden card allowed (getter 0x51620, used by
        # every deck check), bit 4 = a story was finished (setter 0x517A8). rel_story 0x104C counts finished stories in s0
        # and sets bit 0 only from 6 ('slti v0, s0, 6' at 0x10D8) -> 1. That function only runs when a story is cleared,
        # so the getter is also rewritten to accept bit 4 (saves that already finished a story). The jal stays in its
        # slot (relocated word); ra is kept in t9 (0x2F928 is a leaf using only v0/v1).
        patch_words(mod('rel_story'), 'rel_story', 0x10D8, [0x2A020006], [0x2A020001], 'forbidden_one')
        patch_words(eboot, 'EBOOT', 0x51620,
                    [0x27BDFFF0, 0xAFBF000C, 0x0C00BE4A, 0, 0x3C030003, 0x00431821, 0x90621961, 0x8FBF000C, 0x30420001, 0x03E00008, 0x27BD0010],
                    [0x03E0C821,    # move t9, ra
                     0,
                     0x0C00BE4A,    # jal  0x2F928 (save base)
                     0,
                     0x3C030003, 0x00431821, 0x90621961,   # v0 = unlock byte
                     0x30420011,    # andi v0, v0, 0x11
                     0x03200008,    # jr   t9
                     0x0002102B,    # sltu v0, zero, v0
                     0], 'forbidden_one')
        eboot_changed = True
        print('forbidden-card allowance: after one finished story')
    return {k: bytes(v) for k, v in mods.items()}, eboot_changed

def main():
    C = cards.load()
    byname = {v.lower(): k for k, v in C.items()}
    eboot = bytearray(open(export_decks.EBOOT, 'rb').read())
    assert len(eboot) == EBOOT_SIZE
    changed = build_decks(eboot, C, byname)
    mods, eboot_patched = patch_modules(eboot)
    write_eboot = changed or eboot_patched or FEATURE('plain_eboot')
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
        # modules: write the patched ones, put the original back for the others (the ISO copy may hold older patches)
        for p in glob.glob(os.path.join(MODDIR, '*.prx')):
            name = os.path.basename(p)[:-4]
            isopatch.replace_in_place(f, f'/PSP_GAME/USRDIR/gmodule/{name}.prx', mods.get(name) or open(p, 'rb').read())
        if mods: print('modules patched:', ', '.join(sorted(mods)))
        # Story script + text (stadium singles). Always put back the original directory records first, so turning the
        # feature off (or a smaller rebuild) restores the original files; then relocate the rebuilt ones past the end.
        script_paths = ['/PSP_GAME/USRDIR/script/story_scr_b.ehp'] + [f'/PSP_GAME/USRDIR/script/story_scr_{l}.ehp' for l in stadium_singles.LANGS]
        orig_sectors = os.path.getsize(ORIG_ISO) // 2048
        with open(ORIG_ISO, 'rb') as o:
            for path in script_paths: isopatch.restore(f, o, path, orig_sectors)
        if FEATURE('stadium_singles'):
            story, texts, sinfo = stadium_singles.build()
            at = orig_sectors
            for path, data in zip(script_paths, [story] + [texts[l] for l in stadium_singles.LANGS]):
                at = isopatch.relocate(f, path, data, at)[2]
            print(f"stadium singles: {sinfo['duels']} duel setups, {sinfo['lines']} lines, {sinfo['new_lines']} new text lines; "
                  f"script and text relocated (image now {at} sectors)")
        else:
            print('story script: original')
        # game icon / background recoloured so the two builds are easy to tell apart in PPSSPP
        with open(ORIG_ISO, 'rb') as o:
            for path in ('/PSP_GAME/ICON0.PNG', '/PSP_GAME/PIC1.PNG'):
                _, lba, size = isopatch.find_record(o, path); o.seek(lba * 2048); png = o.read(size)
                isopatch.replace_in_place(f, path, isoicon.duotone(png) if TEST else isoicon.black_and_white(png))
        print('icon:', 'purple/amber (test build)' if TEST else 'black and white (stable build)')
    print('wrote', OUT_ISO)

if __name__ == '__main__':
    main()
