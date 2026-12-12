"""Match every NPC deck to the closest Edison archetype by card overlap (report only, writes nothing but the plan file).
Each NPC's original deck (decks_original/) shows its theme. Score against every downloaded Edison list
(../formatlibrary/ydk/*.ydk): sum over shared distinct main-deck cards of idf = log(N / lists containing the card),
so archetype cards count and staples (Pot of Avarice, Mirror Force...) barely do; divided by the NPC deck's own idf
total. Output: ../formatlibrary/theme_plan.json  {deck number: {archetype, list id, score, shared}}.
usage: python theme_match.py [threshold]"""
import os, sys, re, glob, json, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ydk_import, build
ROOT = os.path.join(HERE, '..')
FL = os.path.join(ROOT, 'formatlibrary')
OWNER_DECKS = ydk_import.OWNER_DECKS

def load_edison(P):
    meta = json.load(open(os.path.join(FL, 'picked.json'), encoding='utf-8'))
    lists = {}
    for p in glob.glob(os.path.join(FL, 'ydk', '*.ydk')):
        i = os.path.splitext(os.path.basename(p))[0]
        if i not in meta: continue
        s = ydk_import.read_list(p)
        main = [P[c] for c in s['main'] if c in P]
        extra = [P[c] for c in s['extra'] if c in P]
        missing = sum(1 for c in s['main'] + s['extra'] if c not in P)
        lists[i] = dict(meta[i], main=main, extra=extra, missing=missing)
    return lists

def npc_decks(C, byname):
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'decks_original', '*.txt'))):
        n = int(os.path.basename(p)[:3])
        out[n] = (os.path.basename(p)[4:-4], build.parse_txt(p, C, byname)['main'])
    return out

def main():
    thr = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
    C = cards.load(); byname = {v.lower(): k for k, v in C.items()}
    P = ydk_import.passcode_map()
    L = load_edison(P)
    df = collections.Counter(c for x in L.values() for c in set(x['main']))
    N = len(L)
    idf = lambda c: math.log(N / df[c]) if df[c] else math.log(N)   # cards no Edison list plays: weight like the rarest
    plan, rows = {}, []
    for n, (name, main) in npc_decks(C, byname).items():
        if n in OWNER_DECKS: continue
        own = set(main); total = sum(idf(c) for c in own)
        best = max(((sum(idf(c) for c in own & set(x['main'])) / total, i) for i, x in L.items()), default=(0, None))
        sc, i = best
        x = L[i]
        shared = sorted({C[c] for c in own & set(x['main'])}, key=lambda s: -idf(byname[s.lower()]))[:6]
        rows.append((n, name, sc, x['deckTypeName'], i, shared))
        if sc >= thr: plan[n] = {'name': name, 'archetype': x['deckTypeName'], 'list': i, 'score': round(sc, 3), 'shared': shared}
    json.dump(plan, open(os.path.join(FL, 'theme_plan.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    sys.stdout.reconfigure(encoding='utf-8')
    for n, name, sc, t, i, sh in rows:
        print(f'{n:03d} {name[:22]:22} {sc:.2f} {"*" if sc >= thr else " "} {t[:22]:22} {", ".join(sh[:4])}')
    print(f'{len(plan)} of {len(rows)} NPC decks matched at score >= {thr}; {N} Edison lists')
    print('cards missing in TF5 across lists:', sum(x['missing'] for x in L.values()))

if __name__ == '__main__':
    main()
