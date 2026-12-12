"""Make ../extracted/EBOOT_plain.BIN (the decrypted game executable every other tool reads) from PPSSPP's dump.
TF5's EBOOT.BIN is encrypted and BOOT.BIN is all zeros. In PPSSPP, tick Settings > Tools > Developer tools >
"Dump decrypted EBOOT.BIN on game boot" and boot the original game once; it writes
Documents/PPSSPP/PSP/SYSTEM/DUMP/ULUS10555_modehsys.BIN. That dump is padded to the encrypted file's size, so it is
cut to the ELF size stored at 0x28 of the encrypted EBOOT's ~PSP header (1,575,076 bytes).
usage: python import_dump.py [dump path]"""
import os, sys, struct, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
DUMP = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(r'~\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULUS10555_modehsys.BIN')
enc = open(os.path.join(ROOT, 'extracted', 'PSP_GAME', 'SYSDIR', 'EBOOT.BIN'), 'rb').read()
assert enc[:4] == b'~PSP', 'extracted EBOOT.BIN is not the encrypted original'
size = struct.unpack_from('<I', enc, 0x28)[0]
d = open(DUMP, 'rb').read()
assert d[:4] == b'\x7fELF', 'dump is not a plain ELF'
out = d[:size]
open(os.path.join(ROOT, 'extracted', 'EBOOT_plain.BIN'), 'wb').write(out)
print(f'wrote extracted/EBOOT_plain.BIN, {size} bytes, sha1 {hashlib.sha1(out).hexdigest()}')
