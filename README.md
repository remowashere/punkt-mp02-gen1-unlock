# Punkt MP02 (1st generation) — unlock & sideloading

Notes and reproducible scripts for opening up a **first-generation Punkt MP02**
(Qualcomm `msm8909go`, Android 8.1 Go) so the owner can do what the stock firmware
forbids: **unlock the bootloader, read/write every partition, and `adb install`
arbitrary apps** (including a CalDAV/CardDAV client such as DAVx5).

<img width="601" height="669" alt="Scherm­afbeelding 2026-12-10 om 16 53 33" src="https://github.com/user-attachments/assets/eee137dc-0aa3-4c48-9002-a1a325182088" />

> **This is for the 1st-gen MP02, not the "NG".** The 1st gen ships with ADB
> enabled and, in Developer options, a **working "OEM unlocking" toggle**
> (`ro.oem_unlock_supported=true`) — so the bootloader can actually be unlocked.
> The NG locks these down.

Everything here was done on the owner's own, deliberately expendable device.
No Punkt/Qualcomm/Google firmware is redistributed — only original scripts and
documentation. You bring your own device and your own firmware.

---

## ⚠️ Read this first

- **Unlocking the bootloader wipes all user data** and sets `verifiedbootstate`
  to `orange`. This is irreversible in the sense that you can't un-see it.
- **Brick risk is real.** You are flashing system partitions on a phone with a
  non-standard, signed boot image. Treat the device as expendable.
- You modify **your own** device. Don't redistribute vendor firmware.
- Nothing here needs an exploit or a Punkt account — it's bootloader unlock +
  standard `fastboot`/`adb` + an offline edit of the `system` partition.

---

## TL;DR — the five findings

1. **The bootloader unlocks.** The 1st gen exposes a working **"OEM unlocking"**
   toggle in Developer options (`ro.oem_unlock_supported=true` — the NG closes
   this off). Enable it, then `fastboot flashing unlock` → `OKAY`. No EDL, no
   test points, no soldering. See [docs/01](docs/01-bootloader-unlock.md).

2. **`fastboot boot` works**, and the LK bootloader matches the appended DTB
   against the hardware. The MP02's DTB match IDs are:
   - `qcom,msm-id`   = `<0x000000f5 0x00020000>`
   - `qcom,board-id` = `<0x0001000b 0x0000000c>` (QRD, subtype 12)
   - model string: `Qualcomm Technologies, Inc. MSM8909 QRD SKUE SIM MP02`

3. **lk2nd boots on the MP02** once its DTBs carry those IDs. A running
   `lk2nd-msm8909` gives you a full fastboot with **`fetch`, `flash`,
   `oem read-partition`, `oem reboot-edl`** — i.e. read/write access to every
   partition over USB, *without* EDL/firehose. See
   [docs/02](docs/02-lk2nd-partition-access.md).

4. **The sideload block is a single guard in `services.jar`.** `adb install`
   fails with `INSTALL_FAILED_NOT_SUPPORT` because Punkt added an `isAllowed()`
   check to `PackageManagerShellCommand` that returns *false* on `user` builds.
   A **one-byte** dex patch (`xor-int/lit8` → `or-int/lit8`) makes it always
   return true. See [docs/03](docs/03-sideloading-gate-patch.md).

5. **The stock boot image is non-standard** (no `ANDROID!` header; an opaque
   ~7 MB kernel blob, then the DTB, then two `cpio.gz` ramdisks), so plain
   Magisk `magiskboot` cannot unpack it. You don't need to: patching the
   `system` partition is enough for sideloading. See
   [docs/boot-image-format.md](docs/boot-image-format.md).

**Result:** `adb install <any.apk>` → `Success`. Install F-Droid, DAVx5, etc.
DAVx5 then syncs CalDAV/CardDAV into the phone's native (keypad-friendly)
Contacts & Calendar in the background.

---

## What you need

| Thing | Notes |
|---|---|
| A **1st-gen Punkt MP02** | Expendable. Unlock wipes it. |
| A USB-C cable | For `adb`/`fastboot`. (A USB-C OTG adapter lets you attach a mouse for on-device use.) |
| `adb` + `fastboot` | Android platform-tools. |
| `python3` | For the DTB and dex patch scripts (stdlib only; `androguard` optional, for verification). |
| [`vdexExtractor`](https://github.com/anestisb/vdexExtractor) | To de-quicken `services.vdex`. Built from source. |
| `e2fsprogs` (`debugfs`, `e2fsck`) | To edit the `system` ext4 image offline. On macOS: `brew install e2fsprogs`. |
| An **lk2nd-msm8909** image | From the [lk2nd](https://github.com/msm8916-mainline/lk2nd) releases. You patch its DTB IDs with our script. |

Tested host: macOS (Apple Silicon). Linux works identically.

---

## The path, end to end

```
unlock bootloader           (fastboot flashing unlock — wipes data)
   │
   ├─ patch lk2nd DTB IDs    (scripts/patch_lk2nd_dtb.py)
   │     → fastboot boot lk2nd-mp02.img   → lk2nd runs
   │
   ├─ dump partitions        (fastboot fetch system stock-system.img, …)  ← your backup
   │
   ├─ de-quicken services    (vdexExtractor -i services.vdex -o out/ --ignore-crc-error)
   ├─ patch the gate         (scripts/patch_install_gate.py)
   ├─ rebuild services.jar   (classes.dex back into the jar)
   ├─ edit system.img        (scripts/deploy_to_system.sh — debugfs)
   │
   └─ fastboot flash system system-patched.img   (via lk2nd)
         → reboot → adb install works
```

Full walkthroughs are in [`docs/`](docs/). Scripts are in [`scripts/`](scripts/).

---

## Status / caveats

- The DTB IDs and `board-id` come from one retail MP02 (1st gen). They should be
  identical across 1st-gen units (same `QRD SKUE SIM MP02` product), but verify
  on yours: a mismatched DTB makes `fastboot boot` print `dtb not found`
  (harmless, non-destructive — you can brute-force candidates by re-running).
- First boot after flashing the patched `system` is slower: the runtime
  recompiles `services.jar` into `/data` because the prebuilt `oat` was removed.
- `pm install-create` with *no arguments* still prints `INSTALL_FAILED_NOT_SUPPORT`
  via a separate path; it's cosmetic. `adb install` and `cmd package install*`
  work.
- Root is a separate, unsolved problem here (the boot image format blocks a quick
  Magisk flash). Sideloading does **not** need root.

## License

Scripts and docs: [MIT](LICENSE). Not affiliated with or endorsed by Punkt.
"Punkt" and "MP02" are trademarks of their respective owner.
