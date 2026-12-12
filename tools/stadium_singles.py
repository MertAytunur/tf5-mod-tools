"""Duel Stadium singles: enter the daily stadium tournament without a partner and play it as 1-on-1 duels.

The stadium (script group 133; receptionist = char 116, MC = char 110) is a Tag Duel tournament. The reception event
133.1.1 refuses a player who has no partner (`c40f 0 2` = "if the player has no partner" ... `c410`). The round events
(133.1.10-45: Novice/Intermediate/Advanced/Champion, one opponent pair per weekday; 133.5.10-30: Sunday elimination,
random opponents) set up each duel with

    c375/c396 partner substitution, c3c8 A (opponent 1), c3c9 B (opponent 2), c3ca (the player's partner), c3d1 2 1 1 (tag)

Single duels in the story use `c3c7 X` + `c3d1 1 n 1` (rel_story: c3c7 -> 0xA084, which also handles 0xFFFF = a random
opponent, like c3c8; c3d1 -> 0xA984, a0 = 1 single / 2 tag).

Edit (no code patches, no new events):
  - reception: `c3aa SOLO 2` first; the "no partner" block no longer refuses, it sets `c3aa SOLO 1` and says the
    tournament will be singles.
  - each duel setup in group 133:   if SOLO clear: <original tag setup>   if SOLO set: c3c7 A; c3d1 1 1 1
    (A = the first c3c8 opponent, i.e. who opponent 1 is when no substitution applies; with no partner none applies).
  - every stadium line that names the partner / pair / team gets a solo version (new text ids appended to the text
    tables of every language), chosen the same way.
The round events that load the map (c3ee) are only changed after their setup part, so the map-setup pass is unaffected
(see the TF3 notes: never put flag logic before the first non-setup opcode of such an event)."""
import struct, os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ehp
SCRIPT = os.path.join(HERE, '..', 'extracted', 'PSP_GAME', 'USRDIR', 'script')
LANGS = 'efgis'
GROUP = 133
SOLO = 159                   # script flag, unused by the original. Not 33-64: those read back as 0 in the next event
                             # (flag 60 crashed: the partner-name line ran with no partner). 129-160 hold the stadium rank
                             # unlocks (132-147), so they persist.
IF_SET, IF_CLEAR, ENDIF = (0xC367, SOLO, 1, 0, 0), (0xC367, SOLO, 2, 0, 0), (0xC388, 0, 0, 0, 0)
TEXT_OPS = {0xC351, 0xC352, 0xC358, 0xC359}
SETUP_OPS = {0xC375, 0xC396, 0xC3C8, 0xC3C9, 0xC3CA}

SOLO_TEXT = [            # (pattern, replacement) applied in order to the English line
    ('The team of 《PLAYER》 & 《PARTNER》 has', '《PLAYER》 has'),
    ('Go! Go! 《PLAYER》!\nGo! Go! 《PARTNER》!', 'Go! Go! 《PLAYER》!\nGo! Go! Go!'),
    ('《PLAYER》! 《PLAYER》!\n《PARTNER》! 《PARTNER》!', '《PLAYER》! 《PLAYER》!\n《PLAYER》! 《PLAYER》!'),
    ('《PLAYER》 & 《PARTNER》 are the winners', '《PLAYER》 is the winner'),
    ('《PLAYER》 & 《PARTNER》 are the champions', '《PLAYER》 is the champion'),
    ('《PLAYER》 & 《PARTNER》 have been declared the victors', '《PLAYER》 has been declared the victor'),
    ('《PLAYER》 & 《PARTNER》 have', '《PLAYER》 has'),
    ('《PLAYER》 & 《PARTNER》', '《PLAYER》'),
    ('The pair that wins', 'The duelist who wins'),
    ('this victorious pair', 'this victorious duelist'),
    ('powerful teams', 'powerful duelists'),
]
NEW_RECEPTION = ["Oh, you're on your own today?", "Then you'll compete in a singles\ntournament instead!"]

def load_text(lang):
    b = open(os.path.join(SCRIPT, f'story_scr_{lang}.ehp'), 'rb').read()
    files = [(n, b[d:d + s]) for n, d, s in ehp.parse(b)]
    return b, files

def strings(I, L):
    idx = struct.unpack(f'<{len(I) // 4}I', I)
    out = []
    for o in idx:
        e = L.find(b'\0\0', o * 2)
        while e % 2: e = L.find(b'\0\0', e + 1)
        out.append(L[o * 2:e].decode('utf-16-le'))
    return out

def solo_line(t):
    s = t
    for a, b in SOLO_TEXT: s = s.replace(a, b)
    return s if s != t else None

def build():
    """-> (story_scr_b bytes, {lang: story_scr_<lang> bytes}, info dict)"""
    bb = open(os.path.join(SCRIPT, 'story_scr_b.ehp'), 'rb').read()
    bfiles = [(n, bb[d:d + s]) for n, d, s in ehp.parse(bb)]
    fd = dict(bfiles)
    B, BI = fd['EveB.bin'], fd['EveBI.bin']
    idx = list(struct.unpack(f'<{len(BI) // 4}I', BI))
    recs = [struct.unpack_from('<5H', B, i * 10) for i in range(len(B) // 10)]
    events = [recs[idx[i]:(idx[i + 1] if i + 1 < len(idx) else len(recs))] for i in range(len(idx))]

    # --- text: English decides which lines get a solo version; the new lines are appended to every language ---
    _, efiles = load_text('e'); ed = dict(efiles)
    etext = strings(ed['EveIe.bin'], ed['EveLe.bin'])
    new_lines, solo_id, seen = [], {}, {}
    def add(line):
        if line not in seen:
            new_lines.append(line); seen[line] = len(etext) + len(new_lines) - 1
        return seen[line]
    for ev in events:
        if ev[0][1] != GROUP: continue
        for r in ev:
            if r[0] in TEXT_OPS and r[4] not in solo_id:
                s = solo_line(etext[r[4]])
                if s is not None: solo_id[r[4]] = add(s)
    reception_ids = [add(t) for t in NEW_RECEPTION]

    # --- events ---
    stats = {'duels': 0, 'lines': 0}
    def rewrite(ev):
        out, i = [], 0
        hdr = ev[0]
        if (hdr[1], hdr[2], hdr[3]) == (GROUP, 1, 1):           # reception
            k = next(j for j, r in enumerate(ev) if r[0] == 0xC40F and r[2] == 2)
            end = next(j for j in range(k, len(ev)) if ev[j][0] == 0xC410)
            body = ev[k + 1:end]
            assert [r[0] for r in body] == [0xC352, 0xC352, 0xC352, 0xC3E1], body
            new_body = [(0xC3AA, SOLO, 1, 0, 0), (0xC352, 116, 4, 0, reception_ids[0]), (0xC352, 116, 7, 0, reception_ids[1])]
            ev = ev[:k] + [(0xC3AA, SOLO, 2, 0, 0), ev[k]] + new_body + ev[end:]
        while i < len(ev):
            r = ev[i]
            if r[0] == 0xC3D1 and r[1] == 2:                       # a tag-duel setup ends here
                j = len(out)
                while j > 0 and out[j - 1][0] in SETUP_OPS: j -= 1
                tag = out[j:] + [r]
                a = next(x[1] for x in tag if x[0] == 0xC3C8)
                out[j:] = [IF_CLEAR] + tag + [ENDIF, IF_SET, (0xC3C7, a, 0, 0, 0), (0xC3D1, 1, 1, 1, 0), ENDIF]
                stats['duels'] += 1
            elif r[0] in TEXT_OPS and r[4] in solo_id:
                s = (r[0], r[1], r[2], r[3], solo_id[r[4]])
                out += [IF_CLEAR, r, ENDIF, IF_SET, s, ENDIF]
                stats['lines'] += 1
            else:
                out.append(r)
            i += 1
        return out
    new_events = [rewrite(ev) if ev[0][1] == GROUP else ev for ev in events]
    nidx, nrecs = [], []
    for ev in new_events:
        nidx.append(len(nrecs)); nrecs += ev
    NB = b''.join(struct.pack('<5H', *r) for r in nrecs)
    NBI = struct.pack(f'<{len(nidx)}I', *nidx)
    story = ehp.pack([(n, NB if n == 'EveB.bin' else NBI if n == 'EveBI.bin' else d) for n, d in bfiles], bb[8:12])

    texts = {}
    for lang in LANGS:
        b, files = load_text(lang); d = dict(files)
        I, L = d[f'EveI{lang}.bin'], bytearray(d[f'EveL{lang}.bin'])
        offs = list(struct.unpack(f'<{len(I) // 4}I', I))
        assert len(offs) == len(etext), (lang, len(offs))
        if len(L) % 2: L += b'\0'
        for line in new_lines:
            offs.append(len(L) // 2); L += line.encode('utf-16-le') + b'\0\0'
        NI = struct.pack(f'<{len(offs)}I', *offs)
        texts[lang] = ehp.pack([(n, NI if n == f'EveI{lang}.bin' else bytes(L) if n == f'EveL{lang}.bin' else x) for n, x in files], b[8:12])
    info = dict(stats, new_lines=len(new_lines), added_records=len(nrecs) - len(recs))
    return story, texts, info

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    story, texts, info = build()
    print(info, 'story_scr_b', len(story), {k: len(v) for k, v in texts.items()})
