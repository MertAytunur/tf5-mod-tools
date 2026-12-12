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

- EBOOT 0x2F928 returns the save base (leaf, uses only v0/v1: `*(0x3409F0) * 4 + 0x30F018`) – read.
- **DP**: s32 at `base + 0x22864`; lifetime DP earned at `base + 0x22868`. **0x506CC `addDP(delta)`**: adds, clamps to
  0..999,999,999, positive deltas also go to the lifetime total (same as TF3 0x50BA0) – read. Getter just before it (0x506A0…).
  Callers: `rel_duel_mgr` 0x9974 (duel reward), `rel_shop` 0x15148 (purchase), `rel_umd_replace` 0x1F1C/0x208C/0x21FC/0x2368.
- **Unlock byte** at `base + 0x31961` (as TF3's): bit 0 = one forbidden card allowed (setter 0x515DC, getter **0x51620**),
  bit 1 setter 0x5164C, bit 4 = a story was finished (setter **0x517A8**, getter 0x517EC) – read.
- Current partner: EBOOT 0x50BF4 reads a saved u16 (8-bit field in bits 4–11 = partner character, + a 4-bit field),
  0x50C3C sets it; `rel_shop` puts partner packs on sale only while partnered with their characters (pack roster from
  the owner) – read.
- PPSSPP save folders `ULUS105550001` (DATA0 + download files `YGTFnnn.YGL/.YGR/.YGC`) and `ULUS10555DAT`
  (`FILE1–508.DAT`, not examined).

## 4. NPC decks and characters

- **Deck archive** (confirmed): EHP inside the decrypted EBOOT at file **0x113404**, 120,896 bytes, tag `'NOT '`,
  412 entries: `RCP000.ydc`–`RCP405.ydc` (**406 decks**) + `recipe_name_{e,f,g,i,j,s}.bin` (e = English names, used by
  `tools/export_decks.py`; j = Japanese, 17 KB, probably unused in this US build – guess).
  - **No slack**: the next EHP starts right at 0x130C44, and `ehp.pack()` rebuilds the archive byte-identical (no dead
    bytes, unlike TF6). Each deck's data is padded to 16 bytes, so small edits often fit for free.
  - Sharing identical decks (`dedup`) gives 116,608 bytes (4,288 free ≈ 2,100 cards). Emptying the j/f/g/i/s name
    tables frees ≈ 55 KB more. Both are test-only (`TEST_FEATURES` `dedup`, `blank_names`), not tried in game.
  - `recipe_name_j.bin` (Japanese names, 17,092 bytes) emptied by `blank_j` (**confirmed in play**, both builds since 2026-12-12): archive 106,832 bytes with
    the 109 Edison decks (~14 KB free; 2,356 empty NPC extra-deck slots would need 4,712).
  - Build test (off-line): a temporary +1 card in deck 003 changed only `RCP003.ydc`; unchanged decks → output = input.
- `.ydc` format as TF3/TF6 (all 406 parse, every id a known card). Starting decks: **000 Starting Deck 1, 001 Starting
  Deck 2** (owner's, never auto-edit). **A new game's card collection = all cards of deck 000 + all cards of deck 001** (main,
  extra and side). **Confirmed in play** by the owner (2026-12-12): a changed deck 000 gave the changed cards. Where the
  new-game code reads them is not located (not needed). Then character decks named "<character> 01…", e.g. 002–009 Yusei Fudo.
- `deck/all_{e,f,g,i,s}.ehp` (3.3 MB each), `deckswap.ehp`, `recipe_view.ehp`, `tutorial.ehp`: deck-editor screens
  (not examined).

## 5. Cards

- `duelsys/cardinfo_eng.ehp` (and `_fra/_ger/_ita/_spa`): `CARD_Prop.bin` 8 bytes per card, same layout as TF3/TF6
  (id in bits 0–13 of the first u32). **4,799 cards, ids 3600–9214** (confirmed). Text files `CARD_Name_E`,
  `CARD_Indx_E`, `CARD_Desc_E` + `CARD_Huff_E` + `DICT_E` (decoded by `tools/cardtext.py`: confirmed, 4,799 texts),
  `CARD_Genre`, `CARD_IntID`, `CARD_Pass` (u32 real-life passcode per card, same order as `CARD_Prop`, 0 = none; 4,511 of 4,800 have one; e.g. index 248 = 89631139 = Blue-Eyes, id 4007 – confirmed; used by `tools/ydk_import.py`), `CARD_Sort_E`, `CARD_SamePict_E`, `CARD_Top_E`, `DLG_*`; `duelsys/CARD_Link.bin`.
- Card kinds (`CARD_Prop` second u32 bits 0–5), counts in TF5: 0x05 / 0x07 Fusion (54 / 108), 0x23 Synchro normal (2),
  0x25 Synchro (119), 0x27 Synchro Tuner (2), 0x29 Dark Tuner (7), 0x2B Dark Synchro (7), 0x15 Token (72). No Xyz.
  Extra-deck kinds: 0x05 0x07 0x23 0x25 0x27 0x2B (confirmed by name lookup).
- **Art**: `card/cardm_e.cip` (and `_f/_g/_i/_s`), same layout as TF6's `cardm_j.cip`: 1 sector per id, raw 64×64 PSP DXT1
  picture of the whole card. `tools/extract_art.py` → `card_art/` (4,799, none missing; confirmed visually).
  Also `cardh_{e..s}.cip` and `cardj256_a.cip` (219 MB; large pictures, not examined).

## 6. Forbidden / Limited lists

- **`.YGL` download lists** (confirmed by round trip): same format as TF3 (see `tools/ygl.py`), names `YuGiTF5`, `YGTF`,
  `.YGL`, `.YGR`, `.YGC` at EBOOT file 0xE8C34. **Only the file-checksum seed differs: 885** (TF3 14160); header seed
  18004, payload seed 22599 and the LCG scrambler are unchanged. The game's own `YGTF000.YGL` (Sep 2010 list, 138 cards,
  key 0x480B) decodes fully and `ygl.encode` rebuilds it byte-identical. Mod list `YGTF001.YGL` (key 0x5446) = Edison
  (March 2010), 132 cards, from Format Library (`tools/edison_banlist.py`). **Confirmed in game** by the owner (2026-12-12). The built-in list is labelled "2010/03" in game (48/73/20).
- **Forbidden-card allowance**: deck checks call EBOOT 0x51620 (`rel_deck` 0x352C 0x441C 0x4F80 0xA954 0xAF88,
  `rel_decktutorial` ×5, `rel_limitlist` 0x3228; EBOOT 0x59F68). `rel_story` 0x104C (runs when a story is cleared)
  counts finished stories over characters 2..144 in s0: `slti v0, s0, 6` at **0x10D8** gates the bit-0 setter; with
  s0 > 0 it sets bit 4 (0x1104). Mod patch `forbidden_one` (**confirmed in play**, both builds): 0x10D8 → `slti v0, s0, 1`, and the getter
  0x51620 rewritten to return `(byte & 0x11) != 0` (ra kept in t9; jal left in place). Same as TF3.
- **Built-in list** (read, from data shape): decrypted EBOOT file **0x79634**, 141 × (u16 card id, u16 limit 0/1/2),
  **no terminator** (a table of pointers follows at 0x79868; the count must be stored elsewhere – not found). 48 forbidden,
  73 limited, 20 semi-limited; starts with Chaos Emperor Dragon, ends with Dewloren. Dumped to `tools/banlist_ids.json`.
  79 of the 406 NPC decks break it (as shipped).
- `database/limitlist.ehp` holds only UI (GIMs, `strTbl_*.bin`, window layouts); module `rel_limitlist.prx`.
  Built-in list: not located (in TF6 it is in the EBOOT). Download-file support not located.

## 7. Packs and shop

- **Pack table** (confirmed by data): 61 packs × 12 bytes (`u32 a` = cards-per-pack<<2 | saved state, filled at run time;
  `u16 price`; `u16 type`; `u32 ptr` → 4 rarity tiers of (u32 list vaddr, u32 count) → u16 card ids). **Four identical
  copies**: EBOOT vaddr 0xEC978, `rel_shop` 0x2303C, `rel_story` 0x1FC64 and 0x23EE8 (vaddr; file = +0x54). Keep them
  identical (`tools/packs5.py`). Three list pointers are shared between packs (packs 59/60 are the same pack).
  As shipped: 4,688 distinct cards in packs; 39 playable cards in none (Goyo Guardian, Black Rose, Ancient Fairy,
  Power Tool, Scrap Dragon, Dark Armed Dragon, the three Gods, Malefics …) and the 72 tokens. 2,841 entries are spare
  copies (a card also in another list).
- `rel_shop` 0xB030: fills each table entry's state from the saved state (getter = EBOOT 0x540B0, setter 0x5405C via
  stubs 0x1CA58 / 0x1CA50): saved 4 → 2 (on sale, permanent), else state & 3 (0 hidden, 1 not on sale, 2 on sale).
  0xBA30: re-evaluates on every visit: pack n+1.. unlocked by progress on earlier packs (0xB8DC, e.g. `>= 900`),
  pack 46 by five checks of EBOOT 0x542E4, pack 47 by a save flag (byte at module 0x2F1AE bit 0), packs 48+ by the
  story-progress field (section 3), some set back to 1 when out of their period – read.
- **Pack names and unlock rules** (from the owner, 2026-12-12; order matches the table): `tools/pack_names.json`.
  0–11 "…for Dummies" chain (30/50/70 % of the previous pack, checked with 0xB8DC in per-mille: 300/500/700);
  12–22, 24–34, 48–56 partner packs ("partner with …": the saved value read by EBOOT 0x50BF4 is the **current
  partner**, not story progress); 23, 35, 43, 44, 57, 59 completion packs; 36–42 one per weekday; 45 from the start;
  46 Picking Flowers = three vending-machine meals (the five EBOOT 0x542E4 checks); 47 High Noon Constellation =
  button code on the pack screen (the module flag); 58 Generation Gap = older Tag Force UMD recognised (checks
  0x1C720 / 0x1C730 / 0x1C740 at `rel_shop` 0xC65C); 60 = second copy of 59 (same lists).
- Mod patches – **confirmed in play by the owner 2026-12-12, in both builds**: Picking Flowers on sale from the start (`rel_shop` 0xBFC0/0xBFD0/0xBFE0/0xBFF0/0xC000 `beq` → nop); Generation Gap always on sale (`rel_shop` 0xC684 `beql` → nop, part of
  `packs_on_sale`); `packs_on_sale` 0xB098–0xB0AC → `(state != 0) * 2` (once unlocked, always on
  sale); `half_price` (u16 price at +4, all copies). `all_cards` (**confirmed**: owner pulled Dark Armed Dragon): each missing card replaces a spare copy in tier 1–2
  of packs 42, 23, 35, 48, 49, 51, 52, 57 (lists keep their size).

## 8. Story script

- `script/story_scr_b.ehp` = `EveB.bin` (86,420 records `u16 op,a,b,c,d`) + `EveBI.bin` (19,146 event start
  indices): same format as TF3 (confirmed 2026-12-12). Header record `1 group sub n`, end `0`.
  Text per language: `story_scr_{e,f,g,i,s}.ehp` = `EveI?.bin` (u32 offsets in UTF-16 units, 25,956 lines, same count
  in every language) + `EveL?.bin` (UTF-16LE, `\0\0`-terminated). Text records carry the line id in the last field.
  Also `story_stage.ehp`, `story_talk.ehp`.
- `rel_story` dispatcher at 0xC850: index = op - 0xC351 (< 203), jump table at 0x1B91C. If-blocks are skipped by
  0x10DC4 with a generic depth counter (any properly nested if-ops; 0x10FDC = is opener, 0x1102C = is closer).
- Flags (`c3aa f,1|2` set/clear, `c367 f,1|2` if set/clear, closed by `c388`): valid 1-64, 129-192 (0x11D8C).
  Used by the original script: 1-9, 11-13, 20-22, 24, 25, 27, 28, 129, 131-152. Used by the mod: 159.
  Storage (0x11D8C): 1-32 and 33-64 at (ptr 0x34FEC)+12/+16, 129-160 and 161-192 at (ptr 0x34FF4)+0/+4. Flag 60 set in
  the stadium reception read as clear in the next event (33-64 all 0 in memory): treat 33-64 as scratch.
- Opcodes confirmed from handlers: `c3c7 x` single opponent (0xA084; 0xFFFF = random char 2-96, excluding
  partner/23/current), `c3c8 x` / `c3c9 x` tag opponents 1/2 (0xFFFF = random), `c3ca` the player's partner as
  team mate (0xA650, uses the partner getter 0xBBF4), `c3d1 m n k` duel kind (0xA984: m = 1 single, 2 tag),
  `c3d2` rules, `c3d3/4/5 g,s,n` win/lose/draw event, `c40f 0,2` ... `c410` if the player has no partner (0x10960),
  `c375 ch,1|2` if ch is / is not the partner (closed by `c396`), `c405 d,1` ... `c406` weekday case (0 = Sunday),
  `c3da g,s,n` jump, `c3a6 n` give DP, `c3ee` map load (setup pass, as in TF3).
- **Duel Stadium** (group 133; receptionist char 116, MC 110): reception 133.1.1 (refuses players without a partner;
  rank menu by flags 132-147; Sunday -> 133.5.10), rounds 133.1.10-16 Novice, .20-25 Intermediate, .30-35 Advanced,
  .40-45 Champion (one opponent pair per weekday, `c3d2` rule per day), 133.5.10-30 Sunday elimination (random pairs).
  Tag Duel Tournament with the partner: groups 630-695, 706-711 (one per partner, announcement only).

## 9. Duel result and DP reward

- `rel_duel_mgr` ~0x98C0–0x9974: sums the result categories into s3, applies bonuses, then (unless a flag at
  `*(0x18594 result) + 2256` is set) subtracts 20 % → s2; both paths `move a0, s2` (0x9948 in a `bnel` delay slot,
  0x9970) then `jal addDP` (stub 0x1A0F4 → EBOOT 0x506CC) – read.
- Mod patch `dp_x2` (**confirmed in play**, both builds): both `move a0, s2` (0x02402021) → `sll a0, s2, 1` (0x00122040).
  The result screen still shows the undoubled figure (as TF3).

## 9b. Tag duels: who is human (found at run time, 2026-12-12)

- Found with PPSSPP's remote debugger (`tools/ppdbg.py`) in a tag duel: snapshots on the owner's turn and the
  partner's turn compared. Module bases in that duel: `modduel_eng` 0x09B11200, `modduel_draw` 0x0976FD00,
  `modduel_mgr` 0x08E50A00, EBOOT 0x08804000. Memory address = module base + vaddr.
- The engine runs a tag duel as **two sides** (side state blocks of 0xB3C bytes at `rel_duel_eng` vaddr 0x34E5C0,
  indexed `side & 1`); team-mates share side 0. Per side, two u32 arrays hold an **"is CPU" flag**:
  **vaddr 0x326848[side] = the active duelist's flag, 0x326850[side] = the benched duelist's flag** (0x326858 /
  0x326860 hold a second per-duelist value). The tag-swap routine at 0x851F8–0x85268 exchanges [side] of each pair
  (and toggles a word with `xori 1`). Duel start 0x3F4E8–0x3F4F8 sets 0x326850 and 0x326854 to 1. 0x326848 is read
  at 154 places (the engine's "is the current duelist CPU" checks). Values seen: owner's turn 0x326848 = {0, 1},
  0x326850 = {1, 1}; partner's turn {1, 1} / {0, 1} (side 0, side 1) – **confirmed**.
- Writing 0 to both side-0 flags (memory 0x09E37A48 and 0x09E37A50) during the partner's turn gave the owner control
  of the partner – **confirmed in play** (2026-12-12).
- **Cheat "Control Tag Partner (TF5 mod)"** (`cheats/ULUS10555_tf5mod.ini`, added to PPSSPP's
  `PSP/Cheats/ULUS10555.ini`): guard `0xC13506F0 0xAC437A50` = the relocated instruction at duel_eng vaddr 0x3F4F0
  (`sw v1, 0x7A50(v0)`) must be in place, i.e. the duel engine is loaded at 0x09B11200; then 32-bit writes of 0 to
  0x09E37A48 and 0x09E37A50. If the engine loads elsewhere the guard fails and nothing is written (safe; the field
  module occupies the same range outside duels). Whether the base is the same in every kind of duel: being tested.
- TF6's known "Control Tag Partner" code (`0xC1619BE4 1` / `0x01619BE4 0`, TF6 memory 0x09E19BE4) is the same kind of
  flag; TF6's "Patner Control & Edit characters decks" code patches the per-card save-record getter, unrelated.

## 10. Input (buttons)

- US release: presumably Cross confirms already (no TF6-style swap needed) – guess, owner to confirm.

## 11. Other

- Game icon: `PSP_GAME/ICON0.PNG`, `PIC1.PNG`.

## 12. Open questions

- Whether an edited deck archive works in game (first deck edit will tell); whether `dedup` / `blank_names` are safe.
- Where the built-in list's entry count (141) is stored.
- Character id → name mapping. Stadium singles: confirmed working in play (2026-12-12).
- Where TF5's YGL parser is (not needed so far).
