# Hardware / OS profile — Punkt MP02 (1st gen)

Verified on one retail 1st-generation unit.

## SoC / board
- Qualcomm **msm8909go** (Snapdragon 205 class), board `msm8909`
- 32-bit **armeabi-v7a**, Cortex-A7
- `soc_id` = **245** (`0xf5`), revision **2.0**, `hw_platform` = **QRD**
- `platform_subtype_id` = 12, `raw_id` = 2400, build id `8909A-DAASANAZA-40000000`
- DTB model: `Qualcomm Technologies, Inc. MSM8909 QRD SKUE SIM MP02`

## OS
- **Android 8.1.0 Go (SDK 27)**
- Build fingerprint family: `qcom/msm8909go/…:8.1.0/OPM1.171019.026/…`
- Security patch level: 2021-04-05
- `ro.build.type=user`, `ro.secure=1`, `ro.debuggable=0`, **SELinux enforcing**
- Based on a **BlackBerry ODM BSP** — note partitions `blackberry_ro`/`blackberry_rw`,
  `prdid`, `boardid`; build host `punkt_192-168-129-103_12481_docker`
- Launcher is AOSP `launcher3`; the full `com.android.settings` is present but
  hidden. No Google / GMS / Play.

## Partitions (non-A/B)
| Name | Device | Notes |
|---|---|---|
| boot | `mmcblk0p5` | non-standard image format (see boot-image-format.md) |
| recovery | `mmcblk0p9` | stock recovery, no adbd |
| system | `mmcblk0p6` | ext4, ~885 MB used of 900 MB partition |
| aboot (bootloader) | `mmcblk0p20` | LK 0.5, "QRD eMMC" |

(Partition numbers from one unit; always address partitions by **name** via
`fastboot`/lk2nd, not by number.)

## USB identities
- Normal ADB: `18D1:4EE7`
- Fastboot (stock LK *and* lk2nd): `18D1:D00D`
- Declares `android.hardware.usb.host` (USB-OTG host mode supported) and
  `android.hardware.bluetooth` + `_le` (so a USB-OTG or Bluetooth mouse can drive
  touch UIs — handy, since the 320×240 screen is not a touchscreen and the keypad
  is only UP/DOWN/BACK/PHONE).

## Bootloader
- LK **version 0.5**, variant "QRD eMMC"
- `fastboot getvar`: `unlocked:no`, `secure:yes` out of the box
- **`ro.oem_unlock_supported=true`** → the device permits OEM unlock (the NG does
  not). `sys.oem_unlock_allowed` becomes `1` once you enable the **"OEM unlocking"**
  toggle in Developer options — it is not set at the factory. With it on, the
  bootloader unlocks in software (no test point needed).
- `fastboot boot` is permitted; it matches the appended DTB and prints
  `dtb not found` on a mismatch.
- No `oem help` / dump commands on the stock LK.
- Software EDL is **not** reachable (`adb reboot edl` just reboots;
  `fastboot oem edl` hangs). `secure:yes` implies a signed-firehose requirement,
  so even hardware EDL is uncertain — happily, you don't need it.
