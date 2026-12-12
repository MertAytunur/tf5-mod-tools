# Tag Force 5 mod – changelog

All changes to the mod (tools, decks, game files) are recorded here, newest first.
The original ISO is never modified.

## 2026-12-12

### Duel Stadium singles confirmed and promoted to stable
- Owner: "it works, singles tournament went fine" (test ISO, flag 159 version).
- `stadium_singles` moved from `TEST_FEATURES` to `STABLE_FEATURES`; stable ISO rebuilt.

### Test: Duel Stadium singles, fix for the first try's crash
- Owner: "crashed". Read over PPSSPP's debugger: the script was in round 1 (133.1.10) on the original line
  "Go! Go! 《PLAYER》! Go! Go! 《PARTNER》!", i.e. the solo flag (60) read as clear and the partner line ran with no
  partner. Flags 33-64 were all 0 in memory and the original script never uses them: they look like scratch flags that
  do not survive into the next event. The solo flag is now 159 (129-160 hold the stadium's rank unlocks, so they
  persist; 159 is unused by the original). Test ISO rebuilt; files read back and match. Not yet tested in play.

### Test: Duel Stadium singles (first try; crashed in round 1)
- Owner: "can we setup single player tournaments" / "showgirl in stadium every day" / "can you check binary to see
  if it can be done". TF5's daily stadium tournament (receptionist in the stadium) is Tag Duel only and turns away a
  player who comes without a partner.
- New `tools/stadium_singles.py` (test feature `stadium_singles` in `build.py`): come to the stadium **without a
  partner** and the receptionist enters you anyway ("Oh, you're on your own today? Then you'll compete in a singles
  tournament instead!"); every round is then a 1-on-1 duel against the first opponent of that day's pair (Sunday:
  random opponents). With a partner the tournament is unchanged. Script flag 60 remembered which mode was chosen (wrong range, see the fix above).
  130 duel setups and 105 lines changed; 21 new text lines (partner/pair/team wording without the partner), appended
  to all five languages. Script +13 KB; the six script/text files are moved past the end of the image.
- Built into `TF5_mod_test.iso`; the six relocated files were read back from the ISO and match. Not tested in play.

- 16:30 rebuilt `TF5_mod_stable.iso` from deck editor: note: emptied recipe_name_j.bin (Japanese deck names)

- 16:28 rebuilt `TF5_mod_stable.iso` from deck editor: note: emptied recipe_name_j.bin (Japanese deck names)

### Cheat: control the tag partner
- Owner: "we need figure one more thing ... its not a mod but a cheat (option) to control the partner npc in a tag duel".
  Known codes: none for TF5 US; TF6's "Control Tag Partner" (owner: "there is one but doesnt work").
- New `tools/ppdbg.py`: client for PPSSPP's remote debugger (localhost websocket). With the owner in a tag duel:
  memory snapshots on the owner's and the partner's turn (`research/runtime/`, git-ignored), then the duel engine's
  per-side "is CPU" flags found (binary notes section 9b). Writing 0 to the partner's flag live: owner "it works i can
  control my partner".
- Cheat "Control Tag Partner (TF5 mod)" in `cheats/ULUS10555_tf5mod.ini`, appended (off) to PPSSPP's
  `PSP/Cheats/ULUS10555.ini` (backup of that file in `research/runtime/`). Guarded so it only writes while the duel
  engine is loaded at the address seen. Not yet tested as a cheat.

### Test: new starting cards (deck 000)
- Owner: "can you do completely different 40" -> chose "40 cards not in it now"; "its a test do not worry about it".
- Deck 000 Starting Deck 1: main replaced by 40 singletons none of which were in the deck (Beast beatdown: Berserk
  Gorilla, Ape Fighter, King Tiger Wanghu ... + Forest, Beast Fangs and Edison staples); extra and side unchanged.
  Purpose: check that a new game starts with deck 000's cards. Only the test ISO rebuilt. Original in
  `decks_original/`.
- Owner: "the started deck is all the cards in one and all the cards in two the change works" - a new game's
  collection is decks 000 + 001 together; editing them works (binary notes section 4).

- Owner: starting cards = deck 000 ("its deck 0"); noted in the binary notes, section 4.

### Every NPC deck an Edison list (replaces the theme-only pass and the staples idea)
- Owner: "i still see some decks really bad the number of decks do not correspond please make them all edison power
  level we will munally add jank decks later on". The staples pass (`tools/staples.py`) was only dry-run, never applied.
- Downloaded more lists (`fetch_formatlibrary.py`, PER 5 -> 12): 432 Edison lists, OTK still excluded.
- New `tools/assign_all.py`: all 404 NPC decks (all but 000-001) get an Edison list: own theme (105), character theme
  (92), owner overrides (32: Jack Atlas Dragon Beat, Leo Machina Gadget, Luna Fairy / Lightsworn Fairy, Akiza 01/02/11/12
  plant decks - owner: "yeah your suggestions are good"), else one archetype per character chosen for variety (175).
  56 archetypes, 334 different lists; higher deck levels get the better-placed lists. Per deck:
  `changes/2026-12-12_edison_all.md`. Owner's hand edits of 002/018 are replaced ("no skip").
- Signature cards per main character were proposed, then dropped (owner: "i changed my mind nvm" - "signature cards").
- Forbidden pass run again on all 404 decks (one card each; `changes/2026-12-12_forbidden_pass.md`; the first run's
  list kept as `..._v1_superseded.md`). Deck editor: 0 decks flagged.
- Both ISOs rebuilt: deck archive 111,312 of 120,896 bytes. Not played yet.

### Deck editor: one forbidden card is legal; Edison list
- Owner: "can you edit the editor so 1 forbidden card is not a illegal deck i will make some illegal deck manually later
  but for now each npc will have a forbidden card".
- `deck_editor.py` / `.html`: a deck may hold one copy of one forbidden card; two or more are flagged ("N forbidden
  cards (only 1 allowed)"), limited / semi-limited counts as before. The editor now reads its limits from
  `custom_banlist.txt` (the Edison list installed in the game) instead of the game's built-in list. Checked through
  the server code: 48 decks flagged before the Edison-for-all pass (mostly the game's own level-04 decks).

### One Edison-forbidden card in every NPC deck
- Owner: "we also need to add one forbidden card to each deck lets change up those to create unique decks", then
  "some of them are combo cards such as last turn lets confirm tose before adding them" and "mscientiest cyber stein
  temple thousand eyes metamorphosis victory dragon philosopher stone fiber jar ex disk commander dark magician of chaos
  butterfly dagger dark strike card of safe return all bad".
- New `tools/add_forbidden.py` (port of TF3's): one card from the Edison Forbidden list that suits the deck replaces a
  flex card (spare Swords of Revealing Light / MST / Bottomless Trap Hole / Dimensional Prison / Shrink ...). Wider
  pool than TF3 and popular picks weigh less, so decks differ; a character's decks avoid repeats. Excluded: the
  owner's list above plus Last Turn, Exchange of the Spirit and the unconfirmed setup cards Yata-Garasu, Time Seal,
  Dimension Fusion, Makyura, Last Will.
- 369 decks changed (24 different cards; most common Monster Reborn 30, Pot of Greed 29, Graceful Charity 27). Skipped:
  decks 000-001, 002, 018 (owner's) and 33 decks that already held a forbidden card as shipped. Per-deck list:
  `changes/2026-12-12_forbidden_pass.md`. Both ISOs rebuilt (archive 106,832 of 120,896 bytes). Not played yet.
- Owner: "magician of faith and witch is too fair as well" -> both excluded; the 17 decks that had got one were re-picked
  card for card (list at the end of the changes file).
- Owner: "yusei one and akiza one is still unedited" -> 002 Yusei Fudo 01 (+The Forceful Sentry, -Scapegoat) and 018 Akiza
  Izinski 01 (+Change of Heart, -Mystical Space Typhoon) also get one; the owner's extra-deck additions are kept.
  Only 000-001 are skipped now.
- Left as shipped (owner: "leave those four as they are"): 4 original NPC decks that hold excluded cards (077 Lester 04, 081 Jakob 04,
  201 Kaia 04, 285 Giry 04); two original decks are forbidden-card themed (15 and 22 forbidden cards).

- 15:23 rebuilt `TF5_mod_stable.iso` from deck editor: note: emptied recipe_name_j.bin (Japanese deck names)

### Stable ISO: Edison decks, all cards in packs, Japanese names emptied
- Owner on the Turbo decks (Tethys/Phantom/Vaskii/Assault Turbo, 7 NPC decks): "keep turbo decks ai is not that bad".
- Owner: "got dark armed dragon for it and deck recipes seem fine" (Dark Armed Dragon, one of the 39 added cards, from
  A Little Bit of Everything; deck recipes / names fine with `recipe_name_j.bin` emptied).
- Promoted to `STABLE_FEATURES`: `all_cards`, `blank_j` (with `dp_x2`, `packs_on_sale`, `half_price`, `forbidden_one`).
  Test-only now: `plain_eboot`, `dedup`, `blank_names`.
- Built `TF5_mod_stable.iso`: 111 changed decks (109 Edison + owner's 002, 018), archive 106,832 of 120,896 bytes;
  046 left as the original (16 extra-deck cards; built with `--skip-bad-decks`).
- Owner removed the extra card from 046 ("sorry removed it"): the deck is now identical to the original. Stable ISO
  rebuilt without `--skip-bad-decks`; the deck editor's Build button works again.

### Room for full extra decks: Japanese deck names emptied (test build)
- Owner: "you can remove the sides that will save lots of bytes" - only Primo 04 has a side deck besides the owner's
  starting decks (30 bytes), so not enough. Owner: "17 kb should allow for all full extra decks for npcs right" - yes:
  filling every NPC extra deck to 15 needs 4,712 bytes on top of today's 1,392 overflow.
- New test feature `blank_j`: always empties `recipe_name_j.bin` (Japanese deck names, 17,092 bytes; the US game offers
  only E/F/G/I/S). Test ISO rebuilt: deck archive 106,832 of 120,896 bytes (~14 KB free) without sharing decks.
  Not played yet: check that NPC deck names still show (English).

### QoL features confirmed and promoted to stable
- Owner tested the test ISO: "1 forbidden card in the deck works double dp works and halved prices as well as the two
  packs and pack being availible at start works".
- `build.py`: new `STABLE_FEATURES` = `dp_x2`, `packs_on_sale` (incl. Picking Flowers and Generation Gap), `half_price`,
  `forbidden_one`. Still test-only: `all_cards` (new cards in packs not seen yet), `dedup`, `blank_names`, `plain_eboot`.
- The stable ISO is not rebuilt yet: with the 109 Edison decks the deck archive only fits with `dedup` (test-only).

### Picking Flowers on sale from the start (test build)
- Owner: "make picking flowers availible at start as well". `packs_on_sale` now also turns the five meal checks for
  pack 46 (`rel_shop` 0xBFC0 0xBFD0 0xBFE0 0xBFF0 0xC000, `beq v0, zero` -> nop) into no-ops, so the pack is put on
  sale on the first shop visit. Test ISO rebuilt. Not played yet.

### Pack roster; Generation Gap on sale (test build)
- Owner pasted the TF5 pack roster with unlock rules -> `tools/pack_names.json`, binary notes section 7. It explained
  the unknowns: packs 48+ depend on the current partner (not story progress), pack 46 on vending-machine meals,
  pack 47 on a button code, pack 58 Generation Gap on recognising an older Tag Force UMD.
- `packs_on_sale` now also puts Generation Gap on sale (impossible to unlock in PPSSPP otherwise; TF3 did the same
  for its UMD packs). Test ISO rebuilt. Not played yet.

### Edison decks by theme (test build)
- Owner: "yes go ahead, match them by theme then we do other ones based on staples mix and mash do not download otk
  decks as ai wont be able to play them well".
- `tools/fetch_formatlibrary.py`: Format Library's Edison index (1,482 decks, 108 archetypes) and 269 .ydk lists: up to
  5 best-placed per archetype, OTK archetypes (Frog OTK, Fish OTK) and untyped decks left out; 1.5 s between requests.
- `tools/theme_match.py`: scores every NPC's original deck against every list by shared distinctive cards (idf
  weighted, so staples count little). 110 of 404 NPC decks match an archetype at score >= 0.25 (e.g. Crow/Duelua
  Blackwing, Dean Gladiator Beast, Lioside Ancient Gear Machina, Naomi/Dueluka Lightsworn, Reyna Zombie, Walter X-Saber,
  Tasha Six Samurai, Jaime Alien, Pearl Ojama, Yusei 04 Quickdraw Plant).
- `tools/theme_apply.py` wrote **109 NPC decks** (each notes its Format Library source). Skipped: decks 000-001 and
  decks the owner edited (046 Mina 01 matched Lightsworn but keeps the owner's version). Side decks dropped.
  The other ~295 NPC decks are unchanged, for the "staples mix and mash" round.
- `ydk_import.py`: alternate-art passcodes mapped to TF5's (Monster Reborn, Harpie's Feather Duster, Ring of
  Destruction, Foolish Burial, Ultimate Offering, Black Rose Dragon, Cyber Dragon, Reinforcement of the Army - the
  last identified by the owner).
- Room: the decks fit only with `dedup` (test build: 116,416 of 120,896 bytes). **The stable build now refuses** (1,392
  bytes over) until `dedup` is confirmed and promoted. New `--skip-bad-decks` build option leaves an invalid deck as
  the original for that build (used for 046, 16 extra-deck cards).
- Test ISO rebuilt with all of the above and the QoL features. Not played yet.
- Owner: "forbidden limited list works no issue" (custom Edison list `YGTF001.YGL` shows and works in game).

### Quality-of-life features from TF3 (test build)
- Owner: "meanwhile lets do qol updates we did on tf3".
- New test features in `tools/build.py` (all re-found in TF5's code, binary notes sections 3, 6, 7, 9):
  `dp_x2` duel DP x2 (`rel_duel_mgr`); `packs_on_sale` a pack once unlocked stays on sale (`rel_shop`);
  `half_price`; `all_cards` the 39 playable cards that were in no pack are put into packs (swapped for spare copies,
  all four pack-table copies identical); `forbidden_one` one forbidden card allowed after one finished story (TF3: 6).
  Tested off-line: every patch finds the exact original code; the four table copies stay identical; only tokens
  remain outside packs. **Not built into an ISO yet** (deck 046 has 16 extra-deck cards, which stops the build) and not
  tried in game.
- Custom Forbidden/Limited list: TF5 reads the same `YGTFnnn.YGL` files as TF3 (only one checksum seed differs).
  `tools/ygl.py` adapted (round trip on the game's own list is byte-identical); new `tools/edison_banlist.py` writes
  `custom_banlist.txt` from Format Library's Edison list (March 2010, 132 cards) and installed it as
  `YGTF001.YGL` in the TF5 save folder (new file; nothing else in the save changed). Not checked in game yet.
- New research helpers: `tools/re5.py` (disassemble, callers, module import stubs), `tools/packs5.py`.
- Owner: "lets add a special thanks to format library for the data in the repo" -> README "Special thanks".
- Tournament rotation not ported yet (story script; memory limit).

### Edison decklists from formatlibrary.com (checked)
- Owner: "https://formatlibrary.com/decks/89865 lets see if this website works". robots.txt only disallows `/ads`.
- The site's own API gives real decklists: `/api/decks/download/<id>` = .ydk, `/api/decks/<id>` = details (archetype,
  event, placing), `/api/decks?page=&limit=&sort=publishDate:desc&filter=format:eq:Edison` = search
  (`/api/decks/count?filter=...` = 1,482 Edison decks on 2026-12-12). Deck 89865 (Jinzo Machina, 2nd at ELCQ26C)
  imports fully in a dry run: 40/15/15, no card missing in TF5. Downloads kept in `formatlibrary/` (git-ignored).
  No NPC deck changed.

### Edison decklists from edisonformat.com (sample)
- Owner: "https://www.edisonformat.com/historic-decklists.html can you check this one". That site's robots.txt does not
  block Anthropic's crawlers and allows `/historic-decklists.html` and `/decks/` (it disallows other pages, not used).
- The page links 20 decklists from SJC Edison 2010 (top 16 + 4 notable). Each list is only a picture. Read the 1st-place
  list (Quickdraw Dandywarrior) from the picture: all 41 main-deck cards identified and found in TF5 by name; counts
  match the picture's (21/9/11). Side and extra deck too blurry to read reliably: left out.
  Saved as `edison_decks/sjc2010-01-quickdraw-dandywarrior.txt` (not yet in any NPC deck). Downloaded pages and
  pictures kept in `edison_com/` (git-ignored).

### Decklist importer (.ydk / ydke)
- Owner: "this games format is edison its a widely accepted format with a wide play https://edisonformat.net/deckbuilder?event=structure&deck=Diva%20Zombie can you scrap this website".
- Not scraped: the site's robots.txt blocks Anthropic's crawlers from the whole site (and sets `ai-train=no`). Four
  files fetched before I read it (page, two scripts, one .ydk) were deleted unused.
- Instead, new `tools/ydk_import.py`: puts a decklist the owner saved (.ydk file or ydke:// link) into an NPC deck,
  mapping passcodes to TF5 ids via `CARD_Pass.bin`; reports cards TF5 lacks; refuses decks 000-001; `--dry-run`.
  Tested with a hand-made .ydk and ydke link (dry run, no deck changed).

### Deck edits (deck editor)
- 16:28 deck 001 Starting Deck 2 (40/8/0) — main: -1 Beast King Barbaros, -1 Light and Darkness Dragon, -1 Yellow Gadget, -1 D.D. Warrior Lady, -1 X-Saber Galahad, -1 Chaosrider Gustaph, -1 Green Gadget, -1 Koa'ki Meiru Powerhand, -1 Doomcaliber Knight, -1 Steamroid, -1 D.D. Assailant, -1 Diskblade Rider, -1 Slate Warrior, -1 Anarchist Monk Ranshin, -1 Black Veloci, -1 Breaker the Magical Warrior, -1 Thunder King Rai-Oh, -1 Kycoo the Ghost Destroyer, -1 Red Gadget, -1 Banisher of the Radiance, -1 Burden of the Mighty, -1 Smashing Ground, -1 Shrink, -1 Fissure, -1 Twister, -1 Rush Recklessly, -1 Trap Hole, -1 Compulsory Evacuation Device, -1 Blast with Chain, -1 Kunai with Chain, -1 Raigeki Break, -1 Trap Stun, -1 Power Frame, -1 Phoenix Wing Wind Blast, -1 Metalmorph, -1 Sakuretsu Armor, +1 Blazing Inpachi, +1 Darkfire Soldier #1, +1 Darkfire Soldier #2, +2 Horus the Black Flame Dragon LV4, +1 Solar Flare Dragon, +1 Sacred Phoenix of Nephthys, +2 Horus the Black Flame Dragon LV6, +1 Horus the Black Flame Dragon LV8, +1 Volcanic Rocket, +1 Jurrac Iguanon, +1 Flamvell Firedog, +1 Flamvell Grunika, +1 Flamvell Dragnov, +2 Flamvell Archer, +1 Flamvell Magician, +1 Jurrac Velo, +1 Jurrac Stauriko, +1 Jurrac Ptera, +1 Jurrac Dino, +1 Enemy Controller, +1 Double Summon, +1 Hammer Shot, +1 Nobleman of Crossout, +1 Nobleman of Extermination, +2 Shield Crush, +1 Seven Tools of the Bandit, +1 Forced Back, +1 Divine Wrath, +1 Bottomless Trap Hole, +1 Dimension Wall, +1 Jar of Greed, +1 Michizure; extra: +1 Flamvell Uruquizas, +1 Jurrac Meteor, +1 Jurrac Giganoto, +1 Black Brutdrago, +1 Jurrac Velphito, +1 Lavalval Dragon, +1 Scrap Dragon, +1 X-Saber Wayne; side: -1 Dokurorider, -1 D.D. Warrior, -1 King Tiger Wanghu, -1 Fossil Dyna Pachycephalo, -1 Jowgen the Spiritualist, -1 Dimensional Fissure, -1 Revival of Dokurorider, -1 My Body as a Shield, -1 D.D. Trap Hole, -1 Giant Trap Hole, -1 Dark Trap Hole, -1 Treacherous Trap Hole, -1 Adhesion Trap Hole, -1 Macro Cosmos, -1 Acid Trap Hole
- 16:20 deck 000 Starting Deck 1 (40/10/0) — main: -1 Berserk Gorilla, -1 Mad Dog of Darkness, -1 Flamvell Firedog, -1 Ape Fighter, -1 Dark Zebra, -1 Voltic Kong, -1 Sunlight Unicorn, -1 King Tiger Wanghu, -1 Giant Rat, -1 Bazoo the Soul-Eater, -1 Gazelle the King of Mythical Beasts, -1 Regulus, -1 Mystic Horseman, -1 Des Wombat, -1 D.D. Crazy Beast, -1 Silver Fang, -1 Synchar, -1 The Fabled Cerburrel, -1 Big-Tusked Mammoth, -1 Gravity Behemoth, -1 Ancient Crimson Ape, -1 Forest, -1 Beast Fangs, -1 Heavy Storm, -1 Mystical Space Typhoon, -1 Book of Moon, -1 Brain Control, -1 Smashing Ground, -1 Enemy Controller, -1 Nobleman of Crossout, -1 Mirror Force, -1 Torrential Tribute, -1 Bottomless Trap Hole, -1 Dimensional Prison, -1 Solemn Judgment, -1 Trap Dustshoot, -1 Call of the Haunted, +1 Blizzard Dragon, +1 Elemental Hero Bubbleman, +1 Mermaid Knight, +3 Mother Grizzly, +3 A Legendary Ocean, +1 Amphibious Bugroth MK-3, +2 Warrior of Atlantis, +1 Giga Gagagigo, +1 Cyber Shark, +1 Orca Mega-Fortress of Darkness, +1 Cranium Fish, +1 Sea Serpent Warrior of Darkness, +1 Aqua Madoor, +2 Salvage, +2 Moray of Greed, +1 Aqua Spirit, +1 Deep Sea Diva, +1 Abyss Soldier, +1 Michizure, +1 Trap Hole, +1 Reckless Greed, +1 Raigeki Break, +1 Fissure, +1 Hammer Shot, +1 Share the Pain, +1 Rush Recklessly, +1 My Body as a Shield, +1 Burden of the Mighty, +1 Malevolent Nuzzler, +1 United We Stand; extra: -1 Master of Oz, -1 Koalo-Koala, -1 Lightning Tricorn, -1 X-Saber Urbellum, -1 Voltic Bicorn, -1 X-Saber Wayne, +1 Dewloren, Tiger King of the Ice Barrier, +1 Magical Android, +1 Gungnir, Dragon of the Ice Barrier, +1 Gaia Knight, the Force of Earth, +1 Ally of Justice Field Marshal, +1 Ally of Justice Decisive Armor, +1 Arcanite Magician, +1 Psychic Lifetrancer; side: -1 Big Koala, -1 Green Baboon, Defender of the Forest, -1 X-Saber Anu Piranha, -1 Vampire Koala, -1 Des Koala, -1 Uni-Horned Familiar, -1 Playful Possum, -1 Nimble Musasabi, -1 Nimble Momonga, -1 XX-Saber Ragigura, -1 Beast Rage, -1 The Big March of Animals, -1 Polymerization, -1 Beast Soul Swap, -1 Howl of the Wild
- 15:23 deck 046 Mina Simington 01 (42/15/0) — extra: -1 Ancient Sacred Wyvern
- 14:44 deck 018 Akiza Izinski 01 (40/7/0) — extra: +1 Splendid Rose, +1 Queen of Thorns
- 14:43 deck 046 Mina Simington 01 (42/16/0) — extra: +1 Ancient Sacred Wyvern
- 14:43 deck 002 Yusei Fudo 01 (40/15/0) — extra: +1 Stardust Dragon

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
- Owner opened the deck editor in the browser: "decke ditor works".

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
