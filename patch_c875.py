#!/usr/bin/env python3
"""
Kodak EasyShare C875 date fix: lets the camera's clock be set to 2026-2072.

Stock firmware 1.02 only accepts years 2006-2025 in Setup > Date & Time.
This script patches Kodak's own firmware file (which you download yourself)
and writes a ready-to-flash KC875102.FW. No Kodak code is included here.

Usage:
  python3 patch_c875.py KC875102.exe                      # writes ./SYSTEM/KC875102.FW
  python3 patch_c875.py KC875102.exe --card /Volumes/SD   # writes onto the SD card
  python3 patch_c875.py KC875102.exe --card /Volumes/SD --restore   # stock firmware, to undo

The input can be Kodak's KC875102.exe (a self-extracting zip; it is never run)
or the KC875102.FW extracted from it. Requires only Python 3.8+.
"""
import argparse
import hashlib
import io
import os
import struct
import sys
import zipfile

# Genuine Kodak files (firmware 1.02, file dated 2006-09-01).
SHA256_EXE = "52550ce21e265a7ab3dec0bb4422147fd2f9abaaa4b90e9df20a9f09da31f904"
SHA256_FW = "8a898a1e4d2b1acbab004a6be39c836981b592a577c60b40d6f2d7f0fc59234c"
# Expected result of this patch.
SHA256_PATCHED = "a9cf05968184ef21d229cb37130f88160002e2913d39216d70575cac5861aa06"

FW_NAME = "KC875102.FW"
LOAD_BASE = 0x100000  # firmware is loaded at 0x100000 from file offset 0x1C
FILE_OFF = 0x1C


def a2o(addr):
    return addr - LOAD_BASE + FILE_OFF


# (description, file offset, original bytes, patched bytes)
PATCHES = [
    (
        "IsValidYear at 0x244A98: cmp r1,#19 -> cmp r1,#66 (year-2006 <= 66, i.e. 2006-2072)",
        a2o(0x244A98), bytes([0x13, 0x29]), bytes([0x42, 0x29]),
    ),
    (
        "Year spinner range table at 0x3B8C60: max 2025 -> 2072",
        a2o(0x3B8C62), struct.pack("<h", 2025), struct.pack("<h", 2072),
    ),
    (
        "Clock driver set-date check at 0x14F056: adds r1,#20 -> adds r1,#67 (year <= 2005+67 = 2072)",
        a2o(0x14F056), bytes([0x14, 0x31]), bytes([0x43, 0x31]),
    ),
]


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def kodak_checksum(fw):
    """The camera's own check: XOR of (w>>16 ^ w)&0xFFFF for one LE word every 32 bytes."""
    size = struct.unpack(">I", fw[0x28:0x2C])[0]
    x = 0
    for p in range(0x40, 0x40 + size, 0x20):
        w = struct.unpack("<I", fw[p:p + 4])[0]
        x ^= ((w >> 16) ^ w) & 0xFFFF
    return x


def stored_checksum(fw):
    s = struct.unpack("<I", fw[0x3C:0x40])[0]
    return ((s >> 16) ^ s) & 0xFFFF


def load_original(path):
    data = open(path, "rb").read()
    if data[:2] == b"MZ":  # Kodak's Windows self-extractor (WinZip SFX); read as a zip, never executed
        if sha256(data) != SHA256_EXE:
            sys.exit(f"error: {path} is not the genuine KC875102.exe (SHA-256 mismatch).")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            data = z.read(FW_NAME)
    if sha256(data) != SHA256_FW:
        sys.exit(f"error: firmware is not the genuine Kodak C875 1.02 file (SHA-256 mismatch).\n"
                 f"  expected {SHA256_FW}\n  got      {sha256(data)}")
    if data[2:15] != b"MAIN FIRMWARE" or data[0x2C:0x30] != b"C875":
        sys.exit("error: unexpected firmware header.")
    return bytearray(data)


def patch(fw):
    before = kodak_checksum(fw)
    for desc, off, old, new in PATCHES:
        if fw[off:off + len(old)] != old:
            sys.exit(f"error: unexpected bytes at 0x{off:X} ({desc}).")
        fw[off:off + len(new)] = new
        print(f"  patched 0x{off:06X}: {old.hex()} -> {new.hex()}  {desc}")
    after = kodak_checksum(fw)
    if after != before or after != stored_checksum(fw):
        sys.exit("error: checksum changed; refusing to write.")
    print(f"  camera checksum still valid (0x{after:04X})")
    if sha256(fw) != SHA256_PATCHED:
        sys.exit("error: patched file hash mismatch; refusing to write.")
    return fw


def main():
    ap = argparse.ArgumentParser(description="Patch Kodak EasyShare C875 firmware 1.02 to allow years up to 2072.")
    ap.add_argument("input", help="KC875102.exe from Kodak, or the KC875102.FW inside it")
    ap.add_argument("--card", help="SD card mount point; writes SYSTEM/KC875102.FW there")
    ap.add_argument("--out", default=".", help="output folder when --card is not given (default: .)")
    ap.add_argument("--restore", action="store_true", help="write the unmodified Kodak firmware instead (undo)")
    args = ap.parse_args()

    fw = load_original(args.input)
    print(f"Genuine Kodak C875 firmware 1.02 found (SHA-256 {SHA256_FW[:16]}...).")
    if args.restore:
        print("Restore mode: writing the stock firmware unchanged.")
    else:
        fw = patch(fw)

    root = args.card or args.out
    if args.card and not os.path.isdir(args.card):
        sys.exit(f"error: {args.card} is not a folder (is the card mounted?).")
    dest_dir = os.path.join(root, "SYSTEM")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, FW_NAME)
    with open(dest, "wb") as f:
        f.write(fw)
        f.flush()
        os.fsync(f.fileno())
    # macOS may leave a ._ metadata file next to it; harmless but remove it for tidiness.
    junk = os.path.join(dest_dir, "._" + FW_NAME)
    if os.path.exists(junk):
        os.remove(junk)
    print(f"Wrote {dest} ({sha256(fw)[:16]}...).")
    if args.card:
        print("Next: eject the card, put it in the camera with fresh batteries, and turn the camera on.")
        print("The camera flashes it at power-on and shows 'Upgrade was successful'. Then choose")
        print("DELETE UPGRADE FILE, power off and on, and check Setup > Date & Time.")


if __name__ == "__main__":
    main()
