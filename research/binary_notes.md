# Tag Force 5 (ULUS10555) – binary notes

Reference for everything reverse-engineered so far. `CHANGELOG.md` says *when and why* something was found or changed;
this file says *what is where*. **Rule: every new finding about the game's code or data goes in here in the same
session it is made** (see `CLAUDE.md`). The TF3 and TF6 notes (`D:\PSP\TF3_mod\research\binary_notes.md`,
`D:\PSP\TF6_mod\research\binary_notes.md`) describe the same engine; treat anything taken from there as a guess until
checked here.

Status words: **confirmed** = seen working in play by the owner or byte-verified; **read** = taken from disassembly,
not exercised; **guess** = inferred.

## 1. Conventions

| Thing | Value |
|---|---|
| Game | Yu-Gi-Oh! 5D's Tag Force 5, USA, ULUS10555, disc version 1.00, PARAM.SFO title "Yu-Gi-Oh! 5D's Tag Force5", languages E/F/G/I/S (confirmed) |
| Main executable | `PSP_GAME/SYSDIR/EBOOT.BIN` is **encrypted** (`~PSP` header, module `modehsys`, 1,575,424 bytes, LBA 656). `BOOT.BIN` (LBA 54192, 1,575,076 bytes) is **all zeros** (confirmed). No plain copy on the disc |
| Decrypted EBOOT | From PPSSPP 1.17.1's "Dump decrypted EBOOT.BIN on game boot": `PSP/SYSTEM/DUMP/ULUS10555_modehsys.BIN`, 1,575,424 bytes = the plain ELF + 348 bytes of trailing data. The real ELF size is the u32 at 0x28 of the `~PSP` header: **1,575,076** (= BOOT.BIN's size). `tools/import_dump.py` cuts it → `extracted/EBOOT_plain.BIN`, sha1 `abd9f357bb550a30150f90c86cc0ef7822abb7fb` (confirmed) |
| ELF layout | Type 0xFFA0 (PRX), **one** program header: file offset **0x54**, vaddr 0, filesz 0x152DD0, memsz 0x59A580; module info at 0x6EC14; section headers at 0x152E24. So vaddr = file offset − 0x54, as in TF3 (confirmed from the header) |
| Booting the plain ELF | `build.py` writes the plain ELF over EBOOT.BIN's sectors (zero padded, directory size = ELF size) and into BOOT.BIN. **Confirmed**: the test ISO built that way boots in PPSSPP to the opening movie (2026-12-12, by me and the owner: "it works") |
| Modules | 28 `USRDIR/gmodule/rel_*.prx`, plain ELFs (not encrypted), lower-case names as in TF3: `rel_story`, `rel_shop`, `rel_duel_mgr`, `rel_limitlist`, `rel_deck` … (confirmed) |
| Addresses | "vaddr" = file offset − first segment offset (read it per file: `tools/prxlink.py` `seg_off()`) |
| Archives | EHP as in TF3/TF6, tag `'NOT '` (confirmed: `tools/ehp.py` parses every extracted archive) |
| Update data | `SYSDIR/UPDATE/` holds a firmware updater – not game data |

## 2. Memory limits

- Not measured. `script/story_scr_b.ehp` is 940,880 bytes (`EveB.bin` 864,200 + `EveBI.bin` 76,584). TF3 crashed when
  saving after a story-ending duel once its story script grew by +263 KB (+21 KB was fine) – guess: same rule applies.

## 3. Save data and player state

- PPSSPP save folders `ULUS105550001` and `ULUS10555DAT` (the game's own save and its extra data). Nothing decoded yet.

## 4. NPC decks and characters

- **Deck archive** (confirmed): EHP inside the decrypted EBOOT at file **0x113404**, 120,896 bytes, tag `'NOT '`,
  412 entries: `RCP000.ydc`–`RCP405.ydc` (**406 decks**) + `recipe_name_{e,f,g,i,j,s}.bin` (e = English names, used by
  `tools/export_decks.py`; j = Japanese, 17 KB, probably unused in this US build – guess).
  - **No slack**: the next EHP starts right at 0x130C44, and `ehp.pack()` rebuilds the archive byte-identical (no dead
    bytes, unlike TF6). Each deck's data is padded to 16 bytes, so small edits often fit for free.
  - Sharing identical decks (`dedup`) gives 116,608 bytes (4,288 free ≈ 2,100 cards). Emptying the j/f/g/i/s name
    tables frees ≈ 55 KB more. Both are test-only (`TEST_FEATURES` `dedup`, `blank_names`), not tried in game.
  - Build test (off-line): a temporary +1 card in deck 003 changed only `RCP003.ydc`; unchanged decks → output = input.
- `.ydc` format as TF3/TF6 (all 406 parse, every id a known card). Starting decks: **000 Starting Deck 1, 001 Starting
  Deck 2** (owner's, never auto-edit). Then character decks named "<character> 01…", e.g. 002–009 Yusei Fudo.
- `deck/all_{e,f,g,i,s}.ehp` (3.3 MB each), `deckswap.ehp`, `recipe_view.ehp`, `tutorial.ehp`: deck-editor screens
  (not examined).

## 5. Cards

- `duelsys/cardinfo_eng.ehp` (and `_fra/_ger/_ita/_spa`): `CARD_Prop.bin` 8 bytes per card, same layout as TF3/TF6
  (id in bits 0–13 of the first u32). **4,799 cards, ids 3600–9214** (confirmed). Text files `CARD_Name_E`,
  `CARD_Indx_E`, `CARD_Desc_E` + `CARD_Huff_E` + `DICT_E` (decoded by `tools/cardtext.py`: confirmed, 4,799 texts),
  `CARD_Genre`, `CARD_IntID`, `CARD_Pass`, `CARD_Sort_E`, `CARD_SamePict_E`, `CARD_Top_E`, `DLG_*`; `duelsys/CARD_Link.bin`.
- Card kinds (`CARD_Prop` second u32 bits 0–5), counts in TF5: 0x05 / 0x07 Fusion (54 / 108), 0x23 Synchro normal (2),
  0x25 Synchro (119), 0x27 Synchro Tuner (2), 0x29 Dark Tuner (7), 0x2B Dark Synchro (7), 0x15 Token (72). No Xyz.
  Extra-deck kinds: 0x05 0x07 0x23 0x25 0x27 0x2B (confirmed by name lookup).
- **Art**: `card/cardm_e.cip` (and `_f/_g/_i/_s`), same layout as TF6's `cardm_j.cip`: 1 sector per id, raw 64×64 PSP DXT1
  picture of the whole card. `tools/extract_art.py` → `card_art/` (4,799, none missing; confirmed visually).
  Also `cardh_{e..s}.cip` and `cardj256_a.cip` (219 MB; large pictures, not examined).

## 6. Forbidden / Limited lists

- **Built-in list** (read, from data shape): decrypted EBOOT file **0x79634**, 141 × (u16 card id, u16 limit 0/1/2),
  **no terminator** (a table of pointers follows at 0x79868; the count must be stored elsewhere – not found). 48 forbidden,
  73 limited, 20 semi-limited; starts with Chaos Emperor Dragon, ends with Dewloren. Dumped to `tools/banlist_ids.json`.
  79 of the 406 NPC decks break it (as shipped).
- `database/limitlist.ehp` holds only UI (GIMs, `strTbl_*.bin`, window layouts); module `rel_limitlist.prx`.
  Built-in list: not located (in TF6 it is in the EBOOT). Download-file support not located.

## 7. Packs and shop

- `shop/all_{e,f,g,i,s}.ehp` (graphics), `rel_shop.prx`. Pack table not located.

## 8. Story script

- `script/story_scr_b.ehp` = `EveB.bin` + `EveBI.bin`, as in TF3/TF6 (format not checked). Text per language:
  `story_scr_{e,f,g,i,s}.ehp`. Also `story_stage.ehp`, `story_talk.ehp`.

## 9. Duel result and DP reward

- Module `rel_duel_mgr.prx` (same name as TF3). Not examined.

## 10. Input (buttons)

- US release: presumably Cross confirms already (no TF6-style swap needed) – guess, owner to confirm.

## 11. Other

- Game icon: `PSP_GAME/ICON0.PNG`, `PIC1.PNG`.

## 12. Open questions

- Whether an edited deck archive works in game (first deck edit will tell); whether `dedup` / `blank_names` are safe.
- Where the built-in list's entry count (141) is stored.
- Character id → name mapping; save base / DP; pack table; shop unlock logic; duel DP reward; story opcode table.
