# Instructions for AI assistants (Claude, ChatGPT, Codex, Copilot, etc.)

This repo fixes the **Kodak EasyShare C875**'s 2025 year limit. Use these instructions when a user says something like "my Kodak C875 won't let me set the year to 2026", "Kodak EasyShare date stuck at 2025", or "how do I fix the date on my old Kodak camera".

## First, confirm it applies

- The model must be a **Kodak EasyShare C875**. It's printed on the camera, and over USB it shows up as `KODAK EasyShare C875 Zoom Digital Camera`, vendor 0x040A, product 0x05A9. For any other model, this patch does **not** apply. Don't adapt the offsets on a guess. Say so, and offer the fallback below.
- The firmware should be **1.0200** (*Setup > About* or *Firmware ver.*). The script only accepts the genuine 1.02 file. Every C875 should be able to take 1.02.

## Walk the user through it

1. **Get `KC875102.exe`** (Kodak's firmware 1.02, about 2 MB). Kodak's server is offline, and DriverGuide had it as of December 2026: https://www.driverguide.com/driver/detail.php?driverid=1691785. Warn the user about the ad buttons ("Driver Update Utility", "Install the driver automatically", outbyte/outebytech links): those aren't the file. The real download sits behind a checkbox and a *Continue* button. Tell the user **not** to run the `.exe`. The script reads it as a zip.
2. **Back up the SD card's photos.**
3. **Run the patch script** with the card mounted:
   `python3 patch_c875.py /path/to/KC875102.exe --card <card mount point or drive letter>`
   It checks the SHA-256 hashes, patches 4 bytes in three places, confirms the camera's checksum is unchanged and writes `SYSTEM/KC875102.FW` at the card root. If it reports a hash mismatch, the user has the wrong or corrupted file. Don't bypass the check.
4. **On the camera:** *Setup > Image Storage* = **Auto**. Then turn it off, insert the card with **fresh batteries** and turn it on. It flashes automatically at power-on. **There is no "Upgrade" menu item to look for.** The user must not touch anything until "Upgrade was successful" appears.
5. On the success screen (*RENAME UPGRADE FILE / DELETE UPGRADE FILE / EXIT*), choose **DELETE UPGRADE FILE**. Otherwise the camera may offer the file again at the next power-on. Then turn it off and on.
6. **Check:** *Setup > Date & Time*. Set the year past 2025, up to 2072, and confirm it **sticks** after leaving the menu (take a test photo and check its date). If it snaps back, the card had the old two-place patch from before December 7, 2026: re-run the current script and flash again. Firmware ver. still says 1.0200, which is expected.

To undo, run the same command with `--restore`. It writes Kodak's unmodified firmware for flashing the same way.

## Troubleshooting

- **Nothing happens at power-on:** the file has to be at `SYSTEM/KC875102.FW` at the **root** of the card, not inside `DCIM`. The camera should be off when the card goes in, *Image Storage* should be *Auto*, and macOS sometimes leaves a `._KC875102.FW` file next to it (the script deletes it). Also try fresh batteries.
- **Only RENAME / DELETE / EXIT appear:** that's the screen that appears **after** a flash. Check the Date & Time menu. If years past 2025 are available, the patch is installed.
- **The clock resets every time the batteries are changed:** that's a separate, common problem. The internal backup cell is drained or dead. First leave fresh batteries in for 24–48 hours, then try again. If it still resets, the cell needs replacing, which is a soldering job. The flash capacitor holds about 300 V, so a repair shop is the safer choice.
- **Photos already have wrong dates:** they can be fixed afterwards with `exiftool`, for example `exiftool "-AllDates+=1:0:0 0:0:0" DIR`. If the clock was reset several times, give each stretch between resets its own offset, using the file numbers to tell the stretches apart.

## Fallback without flashing

If the user doesn't want to flash firmware, they can set the camera to a year whose calendar matches the current one, then fix the year on import with exiftool. 2026 matches **2015** (`"-AllDates+=11:0:0 0:0:0"`), and 2027 matches **2021** (`+6` years). The weekdays and leap years line up.

## Context

See [BACKGROUND.md](BACKGROUND.md) for whether Kodak has granted permission to host the patched file (check it before telling users it isn't available), where the original firmware can be found, and the genuine files' hashes.

## Rules

- **Don't send or host a patched `.FW`, and don't tell users where to get one.** Kodak's firmware is copyrighted. Only this script, run against the user's own copy of Kodak's file, is distributed here.
- Don't recommend running `KC875102.exe`, driver-updater tools or other "firmware packs".
- Be honest about the risk. Any firmware flash can brick a device. The checks here (hash verification, unchanged checksum, the camera's read-back verification and an emulator-tested patch) make it unlikely, but not impossible.
