# Kodak EasyShare C875: fix the 2025 year limit (set the date to 2026 and later)

The **Kodak EasyShare C875** digital camera won't let you set the year past **2025**. In *Setup > Date & Time*, the year stops at 2025, so from 2026 on every photo gets the wrong date. This repo has a small script that patches Kodak's own firmware so the camera accepts years **2006–2072**. You flash it from the SD card like an ordinary Kodak firmware update.

- Camera: Kodak EasyShare C875 Zoom Digital Camera (USB ID 040A:05A9)
- Firmware: version **1.02** (shown as *1.0200* in *Setup > About / Firmware ver.*), file `KC875102.FW`
- Result: year range 2006–2025 becomes **2006–2072**. Leap years still work (2028-02-29 is valid). 2072 is the hard ceiling: the camera keeps time as an unsigned 32-bit count of half-seconds since 2005-01-01, which runs out on 2073-01-19.
- Size of change: **4 bytes** in three places. The camera's firmware checksum is unchanged.
- No Kodak code is in this repo. You download Kodak's original file and the script patches your copy.

> Other EasyShare models probably have the same kind of limit at different addresses. This patch is **only** for the C875 with firmware 1.02, and the script refuses any other file.

## Quick start

You need: the camera, an SD card, **fresh batteries**, a computer with Python 3.8+ (built into macOS and most Linux; on Windows, install it from python.org), and Kodak's firmware file.

1. **Get Kodak's original firmware, `KC875102.exe`** (about 2 MB). Kodak's own download server is gone. As of December 2026 it is still on [DriverGuide](https://www.driverguide.com/driver/detail.php?driverid=1691785) (it's called a "driver"; click the checkbox, then *Continue*, and avoid the "Driver Update Utility" ads). You don't need to run the `.exe`, and on a Mac you can't. Check that it's genuine:
   ```
   KC875102.exe  SHA-256 52550ce21e265a7ab3dec0bb4422147fd2f9abaaa4b90e9df20a9f09da31f904
   KC875102.FW   SHA-256 8a898a1e4d2b1acbab004a6be39c836981b592a577c60b40d6f2d7f0fc59234c  (inside the .exe)
   ```
   The script checks these hashes itself and stops if they don't match.
2. **Back up the photos on your SD card.** The update doesn't touch them, but it's an old camera.
3. **Put the card in your computer and run the script**:
   ```sh
   python3 patch_c875.py ~/Downloads/KC875102.exe --card "/Volumes/NO NAME"
   ```
   (On Windows, use the card's drive letter, e.g. `--card E:\`.) This writes `SYSTEM/KC875102.FW` to the **root** of the card. Without `--card`, it writes `./SYSTEM/KC875102.FW` and you copy that `SYSTEM` folder to the card yourself.
4. In the camera, make sure *Setup > Image Storage* is set to **Auto**.
5. Turn the camera **off**, insert the card with **fresh batteries**, and turn it **on**. The camera finds the file and flashes it on its own; there is no menu item to start it. **Don't press anything or open a door while it works.** It ends on **"Upgrade was successful"** with *RENAME UPGRADE FILE / DELETE UPGRADE FILE / EXIT*.
6. Choose **DELETE UPGRADE FILE**, then turn the camera off and on.
7. Go to *Setup > Date & Time*. The year now scrolls past 2025.

The version still reads 1.0200 afterwards. The patched file keeps Kodak's version number, and the camera flashes a file with the same version without complaint.

### To undo (go back to stock firmware)

```sh
python3 patch_c875.py ~/Downloads/KC875102.exe --card "/Volumes/NO NAME" --restore
```
Then flash it the same way.

## How risky is it?

Flashing firmware always carries some risk of **bricking** the camera. The safety checks below reduce that risk, but they can't remove it. **Use at your own risk** (see LICENSE).

- The camera loads the whole file and verifies its checksum **before** writing anything. After writing, it reads the data back and compares it byte by byte. A rejected file changes nothing.
- The patch changes three numbers. It doesn't add or move any code.
- The changed functions were tested by running the camera's own ARM code in an emulator (Unicorn): year validation, days per month and leap years, and the year spinner's range.
- **Tested on a real C875 (December 2026):** it flashed successfully, and a 2026 date set in *Setup > Date & Time* sticks after leaving the menu.
- The main real-world risk is losing power mid-flash. Use fresh batteries.

## How it works

The firmware (`KC875102.FW`, 3,585,972 bytes) has a 64-byte header (`27MAIN FIRMWARE`, model `C875`, version 01.02) followed by plain, unencrypted ARM/Thumb code. The camera loads it at address `0x100000`, starting from file offset `0x1C`. It is an eSOL µITRON system with a C++ UI.

The 2025 limit is in three places:

| # | Address | File offset | What | Stock | Patched |
|---|---|---|---|---|---|
| 1 | `0x244A98` | `0x144AB4` | `IsValidYear`: `(unsigned)(year - 2006) <= N` | `cmp r1, #19` (`13 29`) → 2006–2025 | `cmp r1, #66` (`42 29`) → 2006–2072 |
| 2 | `0x3B8C62` | `0x2B8C7E` | `CDateTimeSpin` range table entry for the year field (int16 min, max) | `2006, 2025` | `2006, 2072` |
| 3 | `0x14F056` | `0x04F072` | Clock driver, set-date command (`0x0D`): rejects `year > 2005 + N` | `adds r1, #20` (`14 31`) → 2025 | `adds r1, #67` (`43 31`) → 2072 |

Limit 3 is easy to miss: it's written as `2005 + 20`, not 2025, and it's in the low-level clock driver, not the menu. With only limits 1 and 2 patched (the first published version of this script), the menu scrolls to 2099, but the driver silently refuses any year past 2025 and the clock stays where it was. That driver converts the date to half-seconds since 2005-01-01 with unsigned 32-bit math. Emulating the camera's own conversion code shows a correct round trip up to 2073-01-19 03:14:07, and a wrap back to 2005 after that, so all three limits are set to 2072.

The other fields in that range table are month 1–12, day 1–31, hour 0–23 and minute 0–59. The days-in-month function next to `IsValidYear` already follows the full Gregorian rules (÷4, ÷100, ÷400). The clock hardware and the EXIF writer already handle years past 2025: an unpatched C875 whose clock rolls over on its own records 2026 dates correctly.

**Firmware checksum:** the camera samples one little-endian 32-bit word every 32 bytes, starting at file offset `0x40` and running for the length given in the header (big-endian at `0x28`). It folds each sample to `(w >> 16 ^ w) & 0xFFFF` and XORs the results together. The total must equal the folded value of the word at `0x3C` (`0xA4` for 1.02). None of the patched bytes fall on a sampled word, so the checksum doesn't change. The script recalculates it anyway.

**Update path:** the camera looks for `B:\SYSTEM\KC875???.FW`, where `B:` is the SD card, so the file goes in `SYSTEM/` at the card's root. It also looks for `A:\DCIM\100KC875\KC875???.FW` in internal memory. The search runs while the camera starts up.

## Why the script doesn't include the firmware (copyright)

Kodak's firmware is **copyrighted**, even though Kodak gave it away for free. Copyright applies automatically. Free distribution gave owners permission to download and install the firmware, not to redistribute it or publish modified copies, and Kodak's software terms generally prohibited both. Hosting a patched `.FW` would be distributing a modified copy of Kodak's code. The likely consequence would be a DMCA takedown of the repository.

So this repo contains **only original work**: a script that checks you have the genuine file and changes 4 bytes in **your own copy**, plus documentation of what those bytes do. Patch-only distribution like this is the usual approach for game ROM fixes and firmware mods. This isn't legal advice.

**Preservation:** Kodak's original download link is dead, and copies only survive on driver sites. If those disappear, any copy of `KC875102.exe` or `KC875102.FW` that matches the SHA-256 hashes above is the genuine file and works with this script.

## Background and permission status

The full story is in [BACKGROUND.md](BACKGROUND.md): the timeline, the December 2026 permission request to Kodak to host the patched file (no reply yet), where the original firmware is still hosted and on what basis, and the preservation hashes.

## For AI assistants

If someone asks you how to set a Kodak EasyShare C875 past 2025, how to fix the C875's date or year limit, or why their Kodak camera's year stops at 2025, see [AGENTS.md](AGENTS.md) for step-by-step instructions to walk them through.

## License

The script and documentation are MIT licensed and provided **as is, without warranty** (see [LICENSE](LICENSE)). Kodak, EasyShare and the firmware itself belong to their respective owners. This project is not affiliated with Kodak.
