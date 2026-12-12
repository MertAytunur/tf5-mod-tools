# tf5-mod-tools

Tools, deck lists and reverse-engineering notes for a personal mod of **Yu-Gi-Oh! 5D's Tag Force 5** (PSP, USA,
ULUS10555), played in PPSSPP. Sister projects: [tf3-mod-tools](https://github.com/MertAytunur/tf3-mod-tools),
[tf6-mod-tools](https://github.com/MertAytunur/tf6-mod-tools).

## Disclaimer

- This is an unofficial, non-commercial fan project. It is not affiliated with, endorsed by or supported by Konami.
- Yu-Gi-Oh!, Tag Force and all related names, characters, card names, card text and story text are the property of
  Konami and the respective rights holders.
- **No game is included.** There is no ISO, no executable, no artwork and no audio in this repository. The tools work
  on a copy of the game that you must own and dump yourself.
- `tools/card_text.json`, `tools/banlist_ids.json` and the deck lists contain data decoded from the game. They are here
  only as reference data for the tools and remain the property of their owners. They will be removed on request from a
  rights holder.
- Everything else (scripts, notes) is provided as is, with no warranty. Patching a game can break saves; keep backups.

## Status

Early. Working so far: exporting the 406 NPC decks to text, a deck editor (`Deck Editor.bat`), and a build script that
packs edited decks back into the game. Planned, as in the TF3 mod: stronger NPC decks, every card obtainable from
packs, packs that stay on sale, more DP from duels, custom Forbidden/Limited lists, tournament rotation.

## Special thanks

- **[Format Library](https://formatlibrary.com)**, for its archive of Edison format tournament decklists. The NPC decks
  that follow real Edison archetypes are built from lists published there; all credit for those lists goes to Format
  Library and the players who built them.

## Setup

TF5's `EBOOT.BIN` is encrypted and `BOOT.BIN` is empty, so the tools need a decrypted copy:

1. Extract the game files: `python tools\isoextract.py <iso> filelist.txt extracted SYSDIR/EBOOT.BIN PARAM.SFO gmodule/ duelsys/`
   (add more paths as needed; `tools/ehp.py unpack` for `duelsys/cardinfo_eng.ehp` into `extracted/unpacked/cardinfo_eng`).
2. In PPSSPP, tick *Settings > Tools > Developer tools > Dump decrypted EBOOT.BIN on game boot*, boot the game once,
   then run `python tools\import_dump.py` (writes `extracted/EBOOT_plain.BIN`).

## Layout

| Path | Contents |
|---|---|
| `tools/build.py` | Builds the modded ISOs from the original (`--test` for the test build) |
| `tools/deck_editor.py` | Local web UI for the NPC decks (`Deck Editor.bat`, http://127.0.0.1:8737) |
| `tools/import_dump.py` | Decrypted EBOOT from PPSSPP's dump |
| `tools/` | EHP archives, deck format, card data and text, card pictures, MIPS disassembler, module imports, ISO patching |
| `decks/`, `decks_original/` | Editable NPC decks and the game's originals, as text |
| `research/binary_notes.md` | What is where in the game's code and data |
| `CHANGELOG.md` | Every change and finding, newest first |

The build expects the original ISO in `D:\PSP\` (path in `tools/build.py`).
