"""Write the Edison lists chosen by theme_match.py into the NPC decks (../formatlibrary/theme_plan.json).
Skips the owner's decks (000-001) and any deck the owner has edited (decks/ differs from decks_original/).
Each archetype's lists are ranked by placing (then newest); a character's highest deck level gets the best list and
NPC decks sharing an archetype get different lists where there are enough. Side decks are dropped (NPCs do not use
them). Lists from formatlibrary.com (Format Library); the source is noted in each deck file.
usage: python theme_apply.py [--dry-run]"""
import sys, os, re, glob, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ydk_import, export_decks
ROOT = os.path.join(HERE, '..'); FL = os.path.join(ROOT, 'formatlibrary')

def edited(n):
    a = glob.glob(os.path.join(ROOT, 'decks', f'{n:03d} *.txt')); b = glob.glob(os.path.join(ROOT, 'decks_original', f'{n:03d} *.txt'))
    return open(a[0], encoding='utf-8').read() != open(b[0], encoding='utf-8').read()

def main():
    dry = '--dry-run' in sys.argv
    plan = {int(k): v for k, v in json.load(open(os.path.join(FL, 'theme_plan.json'), encoding='utf-8')).items()}
    meta = json.load(open(os.path.join(FL, 'picked.json'), encoding='utf-8'))
    C, P = cards.load(), ydk_import.passcode_map()
    ranked = collections.defaultdict(list)
    for i, m in meta.items(): ranked[m['deckTypeName']].append(i)
    for t in ranked: ranked[t].sort(key=lambda i: (meta[i]['placement'] or 999, -int(meta[i]['publishDate'][:10].replace('-', ''))))
    # order NPC decks of each archetype: highest level first (deck name ends in its level number)
    by_type = collections.defaultdict(list)
    skipped = []
    for n, v in plan.items():
        if n in ydk_import.OWNER_DECKS or edited(n): skipped.append(n); continue
        lvl = int(re.search(r'(\d+)$', v['name']).group(1)) if re.search(r'(\d+)$', v['name']) else 0
        by_type[v['archetype']].append((lvl % 10, -v['score'], n))
    out = []
    for t, decks in by_type.items():
        decks.sort(key=lambda x: (-x[0], x[1]))
        for k, (_, _, n) in enumerate(decks):
            i = ranked[t][k % len(ranked[t])]
            s = ydk_import.read_list(os.path.join(FL, 'ydk', f'{i}.ydk'))
            main = [P[c] for c in s['main'] if c in P]; extra = [P[c] for c in s['extra'] if c in P][:15]
            lost = [c for c in s['main'] + s['extra'] if c not in P]
            g = glob.glob(os.path.join(ROOT, 'decks', f'{n:03d} *.txt'))[0]
            head = open(g, encoding='utf-8').readline().rstrip('\n')[2:]
            m = meta[i]
            src = (f"# Edison list: {t}, place {m['placement']} at {m['eventAbbreviation']} by {m['builderName']} "
                   f"(https://formatlibrary.com/decks/{i}, Format Library)")
            txt = export_decks.fmt(head, main, extra, [], C).replace('\n\n[main]', f'\n{src}\n\n[main]', 1)
            if len(main) < 40: print(f'  {n:03d}: list {i} has only {len(main)} main cards - skipped'); continue
            out.append((n, t, i, len(main), len(extra), lost))
            if not dry: open(g, 'w', encoding='utf-8').write(txt)
    sys.stdout.reconfigure(encoding='utf-8')
    for n, t, i, a, b, lost in sorted(out): print(f'{n:03d} {t:24} list {i}  {a}/{b}' + (f'  (left out {lost})' if lost else ''))
    print(f'{len(out)} decks {"would be " if dry else ""}written; skipped (owner or edited): {sorted(skipped)}')

if __name__ == '__main__':
    main()
