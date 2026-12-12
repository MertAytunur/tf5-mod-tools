# Tag Force 5 mod – project rules

Personal mod of Yu-Gi-Oh! 5D's Tag Force 5 (PSP, USA, ULUS10555) for PPSSPP.
The original ISO `D:\PSP\Yu-Gi-Oh! 5D's - Tag Force 5 (USA) (En,Fr,De,Es,It).iso` is never modified. Sister projects:
`D:\PSP\TF3_mod` and `D:\PSP\TF6_mod` (same engine; their `research/binary_notes.md` are the best guide to where
things probably are here). Start from the TF6 project when porting: it is the newest and the closest engine.

1. **Changelog.** After every change to decks, tools or game files, add an entry to `CHANGELOG.md` (newest first, dated):
   what changed, why (quote the owner's request), and whether it was tested.
2. **Binary documentation.** Every finding about the game's code or data (addresses, structures, file formats, opcodes,
   limits, crash causes) is written into `research/binary_notes.md` in the same session, in the matching section, with
   its status (confirmed / read / guess). Update or delete entries that turn out to be wrong, and keep the
   "Open questions" list current. The changelog records when and why; the notes record what is where.
   Read `research/binary_notes.md` before starting any reverse-engineering or patching work.
   When a TF3 or TF6 finding is carried over, re-check it in TF5 before marking it anything but "guess": addresses all differ.
3. **Two ISOs.** `TF5_mod_stable.iso` (`python tools\build.py`, black-and-white icon) only gets changes the owner has
   confirmed in play. New or risky changes go to `TF5_mod_test.iso` (`--test`, purple/amber icon) first (`TEST_FEATURES`).
4. **Memory limit.** Anything that makes a RAM-resident game file bigger (story script above all) must be tested by the
   owner on a story-ending duel with a save before it goes to stable (lesson from TF3, binary notes section 2 there).
5. **Owner's decks.** Decks 000–001 (the starting decks) are the owner's; never auto-edit them (same rule as TF6).
6. **Git.** Commit only when asked, and push to `origin` (public: github.com/MertAytunur/tf5-mod-tools) after every
   commit. The repo is public: check new files for personal data before committing. No git identity is configured: use
   `-c user.name="TF5 mod" -c user.email="tf5mod@localhost"`.
7. **Decrypted EBOOT.** All tools read `extracted/EBOOT_plain.BIN` (from PPSSPP's dump via `tools/import_dump.py`;
   never committed). Code addresses: vaddr = file offset − 0x54.
8. **Shell.** Use `python -I`. In Git Bash, write multi-line Python that contains backslashes through the Write tool or a
   raw string. Set `MSYS_NO_PATHCONV=1` when passing arguments that start with `/`. Give Python Windows paths
   (`D:/PSP/...`), not `/d/PSP/...`.
