"""Give EVERY NPC deck (all but the owner's 000-001) an Edison tournament list from Format Library.
Owner, 2026-12-12: "i still see some decks really bad ... please make them all edison power level we will munally add
jank decks later on" and, before that, "no skip".
  python assign_all.py            dry run: archetype per character + counts
  python assign_all.py --apply    write decks/ and changes/<date>_edison_all.md
Choice per deck:
 1. its own theme (score >= DECK_T against the deck's original cards, see theme_match.py);
 2. else the archetype of its character (best summed score over the character's decks, if >= CHAR_T on average);
 3. else one archetype for the whole character, the least-used one so far among archetypes with enough lists.
Within an archetype lists are ranked by placing (newest first); each list is used once while unused ones remain and
higher deck levels get the better lists. OTK archetypes were never downloaded. Side decks are dropped."""
import sys, os, re, glob, json, math, collections, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cards, ydk_import, export_decks, build, theme_match
ROOT = os.path.join(HERE, '..'); FL = os.path.join(ROOT, 'formatlibrary')
OWNER = {0, 1}
DECK_T, CHAR_T = 0.25, 0.15
# Owner-approved overrides (2026-12-12, "yeah your suggestions are good"): archetypes cycled over the character's decks.
CHAR_OVERRIDE = {'Jack Atlas': ['Dragon Beat'], 'Leo': ['Machina Gadget'], 'Luna': ['Fairy', 'Lightsworn Fairy']}
DECK_OVERRIDE = {18: 'Amaryllis', 19: 'Gigavise', 22: 'Cat Plant', 23: 'Amaryllis'}   # Akiza 01, 02, 11, 12: plant decks

def main():
    apply = '--apply' in sys.argv; sys.stdout.reconfigure(encoding='utf-8')
    C = cards.load(); BY = {v.lower(): k for k, v in C.items()}; P = ydk_import.passcode_map()
    L = theme_match.load_edison(P)
    L = {i: x for i, x in L.items() if len(x['main']) >= 40}
    df = collections.Counter(c for x in L.values() for c in set(x['main'])); NL = len(L)
    idf = lambda c: math.log(NL / df[c]) if df[c] else math.log(NL)
    by_arch = collections.defaultdict(list)
    for i, x in L.items(): by_arch[x['deckTypeName']].append(i)
    for t in by_arch: by_arch[t].sort(key=lambda i: (L[i]['placement'] or 999, -int(L[i]['publishDate'][:10].replace('-', ''))))
    npc = {n: v for n, v in theme_match.npc_decks(C, BY).items() if n not in OWNER}
    score = {}
    for n, (name, main) in npc.items():
        own = set(main); tot = sum(idf(c) for c in own) or 1
        best = collections.defaultdict(float)
        for i, x in L.items():
            s = sum(idf(c) for c in own & set(x['main'])) / tot
            if s > best[x['deckTypeName']]: best[x['deckTypeName']] = s
        score[n] = best
    char = lambda name: re.sub(r'\s*\d+$', '', name)
    chars = collections.defaultdict(list)
    for n, (name, _) in npc.items(): chars[char(name)].append(n)
    choice, why = {}, {}
    use = collections.Counter()
    # 1 + 2: theme by deck, then by character
    char_arch = {}
    for ch, ns in chars.items():
        tot = collections.Counter()
        for n in ns:
            for t, s in score[n].items(): tot[t] += s
        t, s = max(tot.items(), key=lambda kv: kv[1]) if tot else (None, 0)
        if t and s / len(ns) >= CHAR_T: char_arch[ch] = t
    for n, (name, _) in npc.items():
        t, s = max(score[n].items(), key=lambda kv: kv[1])
        if s >= DECK_T: choice[n], why[n] = t, f'theme {s:.2f}'
        elif char(name) in char_arch: choice[n], why[n] = char_arch[char(name)], 'character theme'
    for ch, ts in CHAR_OVERRIDE.items():
        for k, n in enumerate(sorted(chars.get(ch, []))): choice[n], why[n] = ts[k % len(ts)], 'owner override'
    for n, t in DECK_OVERRIDE.items():
        if n in npc: choice[n], why[n] = t, 'owner override'
    for n, t in choice.items(): use[t] += 1
    # 3: the rest - one archetype per character, least used first (archetypes with at least as many lists as decks)
    for ch, ns in sorted(chars.items(), key=lambda kv: -len(kv[1])):
        rest = [n for n in ns if n not in choice]
        if not rest: continue
        cands = sorted((t for t in by_arch if len(by_arch[t]) >= min(len(rest), 4)), key=lambda t: (use[t] / len(by_arch[t]), t))
        t = cands[0]
        for n in rest: choice[n], why[n] = t, 'variety'
        use[t] += len(rest)
    # lists: per archetype, higher levels first, each list once while possible
    lvl = lambda name: (int(re.search(r'(\d+)$', name).group(1)) % 10) if re.search(r'(\d+)$', name) else 0
    per = collections.defaultdict(list)
    for n, t in choice.items(): per[t].append(n)
    lines, rows = [], []
    for t, ns in per.items():
        ns.sort(key=lambda n: (-lvl(npc[n][0]), n))
        for k, n in enumerate(ns):
            i = by_arch[t][k % len(by_arch[t])]; x = L[i]
            name = npc[n][0]
            g = glob.glob(os.path.join(ROOT, 'decks', f'{n:03d} *.txt'))[0]
            head = open(g, encoding='utf-8').readline().rstrip('\n')[2:]
            src = (f"# Edison list: {t}, place {x['placement']} at {x['eventAbbreviation']} by {x['builderName']} "
                   f"(https://formatlibrary.com/decks/{i}, Format Library)")
            txt = export_decks.fmt(head, x['main'], x['extra'][:15], [], C).replace('\n\n[main]', f'\n{src}\n\n[main]', 1)
            rows.append((n, name, t, why[n], i))
            lines.append(f'- {n:03d} {name}: {t} ({why[n]}), list {i}')
            if apply: open(g, 'w', encoding='utf-8').write(txt)
    rows.sort()
    bych = collections.defaultdict(list)
    for n, name, t, w, i in rows: bych[char(name)].append(f'{name[len(char(name)):].strip() or name}:{t}')
    for ch in sorted(bych): print(f'{ch:16} ' + ', '.join(bych[ch]))
    c = collections.Counter(t for _, _, t, _, _ in rows)
    print(f'\n{len(rows)} decks, {len(c)} archetypes, {len({r[4] for r in rows})} different lists;', collections.Counter(w.split()[0] for *_, w, _ in rows))
    print('archetypes:', ', '.join(f'{t} {k}' for t, k in c.most_common()))
    if apply:
        p = os.path.join(ROOT, 'changes', f'{datetime.date.today()}_edison_all.md')
        open(p, 'w', encoding='utf-8').write('# Every NPC deck an Edison list\n\n' + '\n'.join(sorted(lines)) + '\n'); print('wrote', p)

if __name__ == '__main__':
    main()
