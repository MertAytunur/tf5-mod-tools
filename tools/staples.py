"""Staples pass ("mix and mash") for the NPC decks that did not get an Edison list.
Owner, 2026-12-12: "match them by theme then we do other ones based on staples mix and mash", "yes no skip i will do the
manual edits later".
  python staples.py            dry run: summary + a few example decks
  python staples.py --apply    write decks/ and changes/<date>_staples_pass.md
Card quality = share of Edison archetypes (Format Library lists in ../formatlibrary) that play a card. Per deck:
- protected: the forbidden card, tuners (when the deck has Synchros), cards whose name shares a word with 2+ other
  cards in the deck (its archetype), and cards Edison decks play (share >= 5 %);
- the rest is filler, weakest first; level 01 decks get up to 4 swaps, 02: 8, 03: 12, 04: 16 (same for 11-14);
- monsters are replaced by monster staples, spells/traps by spell/trap staples, by share, within Edison limits
  (custom_banlist.txt) and at most 3 copies; Chaos Sorcerer only with LIGHT and DARK monsters, Chimeratech Fortress
  Dragon only with Cyber Dragon;
- the extra deck is filled to 15 with the most-played Edison Synchros (Dark Strike Fighter excluded: owner).
Skips decks 000-001 (owner's) and decks that carry an Edison list. Deterministic."""
import sys, os, re, glob, json, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cards, ydk_import, export_decks, add_forbidden as af
ROOT = os.path.join(HERE, '..'); FL = os.path.join(ROOT, 'formatlibrary')
C, BY, P = af.C, af.BY, af.P
N = af.N

MON_POOL = ['Gorz the Emissary of Darkness', 'Sangan', 'Card Trooper', 'Tragoedia', 'Cyber Dragon', 'Spirit Reaper', 'Battle Fader',
            'Necro Gardna', 'Super-Nimble Mega Hamster', 'Ryko, Lightsworn Hunter', 'Caius the Shadow Monarch', 'Chaos Sorcerer']
ST_POOL = ['Heavy Storm', 'Mirror Force', 'Mystical Space Typhoon', 'Brain Control', 'Torrential Tribute', 'Trap Dustshoot',
           'Solemn Judgment', 'Bottomless Trap Hole', 'Dimensional Prison', 'Book of Moon', 'Call of the Haunted', 'Pot of Avarice',
           'Phoenix Wing Wind Blast', 'Starlight Road', 'Mind Control', 'Dust Tornado', 'Compulsory Evacuation Device',
           'Giant Trunade', 'Raigeki Break', 'Enemy Controller', 'Smashing Ground']
EXTRA_POOL = ['Stardust Dragon', 'Black Rose Dragon', 'Goyo Guardian', 'Brionac, Dragon of the Ice Barrier', 'Chimeratech Fortress Dragon',
              'Ally of Justice Catastor', 'Colossal Fighter', 'Thought Ruler Archfiend', 'Magical Android', 'Mist Wurm', 'Armory Arm',
              'Red Dragon Archfiend', 'Dark End Dragon', 'Ancient Fairy Dragon', 'Iron Chain Dragon', 'Arcanite Magician', 'Junk Archer',
              'Drill Warrior', 'Nitro Warrior']
STOP = {'the', 'of', 'a', 'and', 'to', 'from', 'dragon', 'monster', 'card', 'trap', 'magic', 'spell', 'lv', 'king', 'lord',
        'warrior', 'magician', 'hole', 'force', 'light', 'dark', 'black', 'white', 'red', 'blue', 'great', 'mystic', 'mystical',
        'soul', 'master', 'call', 'shield', 'storm', 'heavy', 'giant', 'chaos', 'cyber'}

def limits():
    txt = open(os.path.join(ROOT, 'custom_banlist.txt'), encoding='utf-8').read(); out = {}
    for sec, l in (('[Forbidden]', 0), ('[Limited]', 1), ('[Semi-Limited]', 2)):
        part = txt.split(sec)[1].split('[')[0]
        for line in part.splitlines():
            if line.strip() and not line.startswith('//'): out[N(line.strip())] = l
    return out
LIM = limits()

def share():
    meta = json.load(open(os.path.join(FL, 'picked.json'), encoding='utf-8')); Pm = ydk_import.passcode_map()
    arch = collections.defaultdict(set)
    for i, m in meta.items():
        p = os.path.join(FL, 'ydk', f'{i}.ydk')
        if not os.path.exists(p): continue
        s = ydk_import.read_list(p)
        for c in {Pm[x] for x in s['main'] + s['extra'] if x in Pm}: arch[c].add(m['deckTypeName'])
    n = len({m['deckTypeName'] for m in meta.values()})
    return collections.defaultdict(float, {c: len(v) / n for c, v in arch.items()})
Q = share()

def words(name): return {w for w in re.findall(r"[a-z']+", name.lower()) if len(w) > 2 and w not in STOP}

def level(name):
    m = re.search(r'(\d+)$', name)
    return int(m.group(1)) % 10 if m else 2

def protected(d):
    main = d['main']; distinct = set(main)
    wc = collections.Counter(w for c in distinct for w in words(C[c]))
    theme = {w for w, k in wc.items() if k >= 3}
    synchro = any(P[c]['kind'] in (0x23, 0x25, 0x27, 0x2B) for c in d['extra'])
    keep = set()
    for c in distinct:
        if c in af.FORB or Q[c] >= 0.05 or (synchro and P[c]['kind'] in af.TUNER) or words(C[c]) & theme: keep.add(c)
    return keep, theme

def staple_deck(i, name, d):
    main, extra = list(d['main']), list(d['extra'])
    keep, theme = protected(d)
    mons = [c for c in main if af.is_mon(c)]
    attr = collections.Counter(P[c]['attr'] for c in mons)
    filler = sorted((c for c in main if c not in keep), key=lambda c: (Q[c], P[c]['atk'] + P[c]['df'] // 2 if af.is_mon(c) else 0, C[c]))
    n = {1: 4, 2: 8, 3: 12, 4: 16}.get(level(name), 8)
    swaps = []
    for out in filler:
        if len(swaps) >= n: break
        pool = MON_POOL if af.is_mon(out) else ST_POOL
        cnt = collections.Counter(main)
        for nm in pool:
            c = N(nm)
            if nm == 'Chaos Sorcerer' and not (attr[af.LIGHT] >= 3 and attr[af.DARK] >= 3): continue
            if cnt[c] >= min(3, LIM.get(c, 3)): continue
            if cnt[c] >= 1 and any(cnt[N(x)] == 0 and min(3, LIM.get(N(x), 3)) > 0 for x in pool[:len(pool)//2]): continue   # spread first
            main[main.index(out)] = c; swaps.append((out, c)); break
    added = []
    for nm in EXTRA_POOL:
        if len(extra) >= 15: break
        c = N(nm)
        if nm == 'Chimeratech Fortress Dragon' and N('Cyber Dragon') not in main: continue
        if c in af.FORB or c in extra: continue
        extra.append(c); added.append(c)
    return main, extra, swaps, added, theme

def targets():
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks', '*.txt'))):
        i = int(os.path.basename(p)[:3]); txt = open(p, encoding='utf-8').read()
        if i in af.SKIP or '# Edison list:' in txt: continue
        yield i, os.path.basename(p)[4:-4], af.build.parse_txt(p, C, BY), p

def main():
    apply = '--apply' in sys.argv; sys.stdout.reconfigure(encoding='utf-8')
    lines, ins, outs, ex = [], collections.Counter(), collections.Counter(), collections.Counter()
    show = {int(x) for x in sys.argv[1:] if x.isdigit()} or {4, 26, 52, 120, 233, 310}
    total = 0
    for i, name, d, path in targets():
        m, e, swaps, added, theme = staple_deck(i, name, d); total += 1
        for a, b in swaps: outs[C[a]] += 1; ins[C[b]] += 1
        for c in added: ex[C[c]] += 1
        lines.append(f'- {i:03d} {name}: ' + (', '.join(f'-{C[a]} +{C[b]}' for a, b in swaps) or 'no swaps') + (f'; extra +{len(added)}' if added else ''))
        if i in show:
            print(f'\n{i:03d} {name}  theme words: {sorted(theme)}')
            for a, b in swaps: print(f'   - {C[a]:40} + {C[b]}')
            if added: print('   extra +', ', '.join(C[c] for c in added))
        if apply:
            txt = open(path, encoding='utf-8').read(); head = txt.split('\n', 1)[0][2:]
            open(path, 'w', encoding='utf-8').write(export_decks.fmt(head, m, e, d['side'], C))
    print(f'\n{total} decks; {sum(ins.values())} main swaps, {sum(ex.values())} extra cards added')
    print('in :', ', '.join(f'{k} {n}' for n, k in ins.most_common(20)))
    print('out:', ', '.join(f'{k} {n}' for n, k in outs.most_common(20)))
    if apply:
        p = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_staples_pass.md')
        open(p, 'w', encoding='utf-8').write('# Staples pass\n\n' + '\n'.join(lines) + '\n'); print('wrote', p)

if __name__ == '__main__':
    main()
