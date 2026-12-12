"""Download Edison decklists (.ydk) from formatlibrary.com into ../formatlibrary/ydk/<id>.ydk.
Needs ../formatlibrary/edison_index.json (the site's deck search, format:eq:Edison). Per archetype (deckTypeName) it takes
the PER best-placed tournament lists (newest first among equal placings). Skips OTK archetypes (owner, 2026-12-12:
"do not download otk decks as ai wont be able to play them well") and untyped decks. Already-downloaded files are kept.
robots.txt of formatlibrary.com only disallows /ads. One request every 1.5 s."""
import json, os, time, urllib.request, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'formatlibrary')
PER = 12
SKIP_TYPES = {None, 'None', 'Other'}

def wanted(index):
    by = collections.defaultdict(list)
    for x in index:
        t = x['deckTypeName']
        if t in SKIP_TYPES or 'OTK' in t.upper(): continue
        by[t].append(x)
    pick = []
    for t, xs in by.items():
        xs.sort(key=lambda x: (x['placement'] or 999, x['origin'] != 'event', -int(x['publishDate'][:10].replace('-', ''))))
        pick += xs[:PER]
    return pick

if __name__ == '__main__':
    index = json.load(open(os.path.join(D, 'edison_index.json'), encoding='utf-8'))
    pick = wanted(index)
    os.makedirs(os.path.join(D, 'ydk'), exist_ok=True)
    meta = {}
    for i, x in enumerate(pick):
        meta[x['id']] = {k: x[k] for k in ('deckTypeName', 'placement', 'eventAbbreviation', 'builderName', 'publishDate', 'origin')}
        p = os.path.join(D, 'ydk', f"{x['id']}.ydk")
        if os.path.exists(p): continue
        req = urllib.request.Request(f"https://formatlibrary.com/api/decks/download/{x['id']}", headers={'User-Agent': 'Mozilla/5.0'})
        try:
            data = urllib.request.urlopen(req, timeout=30).read()
            open(p, 'wb').write(data)
        except Exception as e:
            print('failed', x['id'], e)
        if i % 25 == 0: print(f'{i}/{len(pick)}', flush=True)
        time.sleep(1.5)
    json.dump(meta, open(os.path.join(D, 'picked.json'), 'w', encoding='utf-8'), indent=0)
    print('done', len(pick), 'decks,', len(set(m['deckTypeName'] for m in meta.values())), 'archetypes')
