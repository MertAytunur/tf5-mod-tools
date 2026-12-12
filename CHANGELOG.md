# Tag Force 5 mod – changelog

All changes to the mod (tools, decks, game files) are recorded here, newest first.
The original ISO is never modified.

## 2026-12-12

### Decrypted EBOOT, deck export, build script, deck editor, both ISOs
- Owner: "gon on yes do it for both" (go ahead with the decrypted EBOOT and make a public GitHub repo).
- Turned on PPSSPP's "Dump decrypted EBOOT.BIN on game boot" (PPSSPP was closed), booted the original game once, turned
  the setting off again. New `tools/import_dump.py` cuts the dump to the ELF size from the `~PSP` header ->
  `extracted/EBOOT_plain.BIN` (binary notes section 1).
- Found the deck archive at decrypted EBOOT 0x113404 (406 decks, no free space) and the built-in Forbidden/Limited
  list at 0x79634 (141 cards) -> `tools/banlist_ids.json`. Exported the decks to `decks/` and `decks_original/`,
  `deck_index.tsv`, `card_list.tsv`. Starting decks are 000-001 (left alone).
- `tools/build.py` ported: packs `decks/*.txt` into the decrypted EBOOT; when the EBOOT changed it writes the plain ELF
  over the encrypted EBOOT.BIN (and into the empty BOOT.BIN), as TF3 did; otherwise it keeps the original encrypted one.
  TF6's button swap removed (US game). Extra deck = Fusion/Synchro kinds (no Xyz in TF5). Test features: `plain_eboot`
  (always write the decrypted EBOOT), `dedup` and `blank_names` (more room for decks, only used when needed).
  Tested off-line: unchanged decks -> EBOOT identical to the decrypted original; a temporary +1 card in deck 003 changed
  only that entry (undone).
- Built `TF5_mod_stable.iso` (black-and-white icon, original encrypted EBOOT, no deck changes) and `TF5_mod_test.iso`
  (purple/amber icon, decrypted EBOOT, no deck changes). The test ISO boots in PPSSPP to the opening movie (checked by
  me with a window capture); owner: "it works". No edited deck has been played yet.
- Deck editor checked through its API: 4,727 cards (tokens excluded), 406 decks, 79 flagged for breaking the built-in list.

### Project set up
- Owner: "look at this project we will do the same for tag force 5" (meaning the TF3 mod in `D:\PSP\TF3_mod`; the TF6
  port in `D:\PSP\TF6_mod` was used as the template, being the same 5D's engine).
- Workspace `D:\PSP\TF5_mod` with `CLAUDE.md` (project rules as in TF3/TF6), this changelog and
  `research/binary_notes.md`. Local git repository (no remote yet).
- `filelist.txt`: listing of the ISO (2,449 files). `extracted/`: EBOOT, BOOT, PARAM.SFO, icons, all 28 `gmodule`
  modules, `deck/`, `duelsys/`, `script/`, `shop/`, `database/limitlist.ehp`; `extracted/unpacked/cardinfo_eng/`.
- Found: `EBOOT.BIN` is encrypted and `BOOT.BIN` is all zeros, so there is no plain executable on the disc. The NPC
  decks are not in any data file, so they are most likely inside the EBOOT, as in TF3 and TF6. **Blocked on a
  decrypted EBOOT** (PPSSPP can dump one on game boot).
- Tools copied from TF6. Changed for TF5: `cards.py` / `cardtext.py` read `cardinfo_eng` (`_E` files);
  `extract_art.py` reads `card/cardm_e.cip` from the TF5 ISO; deck editor renamed to TF5, port 8737.
  `build.py` and `export_decks.py` still hold TF6 offsets: not usable until the EBOOT is decrypted.
- `tools/card_text.json` (4,799 effect texts) and `card_art/` (4,799 pictures, checked visually) generated.
  No game file changed; no ISO built.
