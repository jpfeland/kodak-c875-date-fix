# Background, permissions and status

This file records how the fix came about, what has been asked of Kodak, and why the repo is set up the way it is, so the context isn't lost.

## Timeline

- **2006:** Kodak releases the EasyShare C875. Firmware 1.02 (`KC875102.FW`, dated 2006-09-01) limits the clock to years 2006–2025.
- **2012:** Kodak leaves the camera business. EasyShare cameras are discontinued and no longer supported. Kodak's support site says support emails about them won't get a reply.
- **Later:** Kodak's firmware download server (`download.kodak.com`) goes offline. The Wayback Machine never saved the C875 files.
- **December 2026:** the clock on a C875 can't be set to 2026. The firmware is taken apart, both year limits are found, a 3-byte patch is written and tested in an emulator, and then it's flashed to a real camera. *Setup > Date & Time* now scrolls past 2025. This repo is published with the script only.
- **2026-12-07:** on the real camera, a year past 2025 scrolled in the menu but didn't stick. A third limit was found in the clock driver (`2005 + 20` at `0x14F056`). It was patched too, and all three limits were lowered to 2072, because the driver's 32-bit half-second counter from 2005 overflows in January 2073.
- **2026-12-06:** a permission request is emailed to Kodak (see below).

## Request to Kodak (pending)

- **Sent:** 2026-12-06, to `copyright@kodak.com`, the copyright agent in Kodak's Legal Division. Kodak doesn't publish a contact for legacy camera firmware or general licensing, so this was the closest fit.
- **Asked:** whether Kodak would allow the patched `KC875102.FW` to be hosted in this repo, or would host it on Kodak's own support site.
- **Points made:** the change is 3 bytes (the year validity check and the year menu's range). No code is added or moved, the checksum is unchanged, and the camera can be restored to stock at any time. The camera dates from 2006, and Kodak hasn't made cameras since 2012, so the fix only keeps old cameras usable. The original and patched files were attached for Kodak's reference.
- **Status:** no reply yet. Kodak's support site says EasyShare emails go unanswered, so silence is the likely outcome.
- **If Kodak says yes:** add the patched `.FW` as a GitHub release download, quote or link the permission here and in the README, and remove `*.FW` from `.gitignore` only for that release.
- **If Kodak objects:** the repo contains no Kodak code, so nothing has to be removed. Record the reply here.

Other channels considered:
- Kodak general support says it doesn't respond about EasyShare.
- Kodak PIXPRO / JK Imaging only licenses the Kodak brand for newer cameras and has no rights over EasyShare firmware.
- Kodak's [Brand Licensing request form](https://www.kodak.com/en/company/page/brand-licensing-signup) is web-only and hasn't been submitted.

## Why the repo ships a script, not the firmware

- **Kodak's firmware is copyrighted, even though it was free.** Free distribution let owners download and install it, not redistribute it or publish modified versions. Kodak's software terms typically prohibited both.
- **A patched file is a modified version (a "derivative work").** That gives the owner a stronger claim than an exact copy would, and Kodak can't vouch for modified firmware that might brick a camera. Hosting it without permission would most likely lead to a DMCA takedown of the repo.
- **The repo only contains original work:** a script that verifies the user's own genuine copy and changes 4 bytes in it, plus documentation. Distributing only the patch is the usual practice for ROM fixes and firmware mods.
- This isn't legal advice.

## Where the original firmware lives (and on what basis)

- As of December 2026, the original `KC875102.exe` is hosted by DriverGuide ([listing](https://www.driverguide.com/driver/detail.php?driverid=1691785)). The listing says a DriverGuide staff member uploaded it on 16 Apr 2010, while Kodak's server was still up, and it's marked "Official Source – Manufacturer Website."
- There's no sign that DriverGuide has explicit permission from Kodak. Driver-archive sites usually rely on the DMCA safe harbor (they remove a file when the owner sends a notice) and on manufacturers' tolerance. Unmodified, free files for hardware that's already been sold save the manufacturer support costs, so companies rarely object.
- Other sites (rebyte.me, kodakdriver.net and others) still list the file, but by December 2026 they only linked to Kodak's dead server.

## Preservation hashes

Any copy matching these is the genuine Kodak file and works with `patch_c875.py`:

| File | Size | SHA-256 |
|---|---|---|
| `KC875102.exe` (Windows self-extractor) | 1,994,752 | `52550ce21e265a7ab3dec0bb4422147fd2f9abaaa4b90e9df20a9f09da31f904` |
| `KC875102.FW` (inside the .exe, dated 2006-09-01) | 3,585,972 | `8a898a1e4d2b1acbab004a6be39c836981b592a577c60b40d6f2d7f0fc59234c` |
| Patched `KC875102.FW` (output of this script) | 3,585,972 | `a9cf05968184ef21d229cb37130f88160002e2913d39216d70575cac5861aa06` |

Kodak also released a Mac version, `KC875102.dmg` (about 1.85 MB). It wasn't recovered, and its hash isn't known. It presumably contains the same `.FW`.

If the DriverGuide copy disappears, the Internet Archive is the usual home for preserved abandoned firmware. Uploading there is still technically redistribution, but the Archive handles takedown requests itself. That's a separate decision from this repo.
