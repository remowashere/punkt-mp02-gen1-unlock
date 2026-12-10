# 02 — lk2nd & full partition access (no EDL)

The stock LK can't dump partitions, and software EDL is closed on this device.
The trick is **lk2nd**: a small secondary bootloader for msm8916/msm8909. Once
it runs, its fastboot implementation exposes `fetch`, `flash`, `oem read-partition`
and `oem reboot-edl` — i.e. read/write access to every partition over plain USB.

The only obstacle is that the MP02's LK matches the **appended DTB** against the
hardware before booting. A stock lk2nd image carries msm8909 DTBs, but with the
wrong `msm-id`/`board-id` for this exact board, so `fastboot boot lk2nd.img`
prints `dtb not found`. We fix that by rewriting the IDs inside lk2nd's DTBs.

## The MP02 DTB match IDs

```
qcom,msm-id   = <0x000000f5 0x00020000>    # soc 245, soc_rev 2.0
qcom,board-id = <0x0001000b 0x0000000c>    # QRD (0x0b), version-major 1, subtype 12
```

(The stock boot image's own DTB lists several `msm-id` pairs including
`0x000000f5 0x00000000`; the LK matches leniently on `soc_rev`. `board-id`
`0x0001000b 0x0000000c` is the decisive, exact match.)

## 1. Get an lk2nd-msm8909 image

Download `lk2nd-msm8909.img` from the
[lk2nd releases](https://github.com/msm8916-mainline/lk2nd/releases) (tested with
23.1).

## 2. Patch its DTB IDs to the MP02 values

```bash
python3 scripts/patch_lk2nd_dtb.py lk2nd-msm8909.img lk2nd-mp02.img
```

This rewrites the first `qcom,msm-id`/`qcom,board-id` pair of **every** embedded
DTB to the MP02 values, so whichever one the LK scans will match. (See the script
for the exact byte surgery — it's a same-length, in-place overwrite.)

## 3. Boot it

```bash
adb reboot bootloader
fastboot boot lk2nd-mp02.img
```

- Match ✓ → the LK prints `Booting` and lk2nd runs. Confirm:
  ```bash
  fastboot getvar product        # lk2nd-msm8909
  fastboot getvar lk2nd:version  # e.g. 23.1
  fastboot oem help              # lists fetch / flash / oem read-partition / oem reboot-edl / ...
  ```
- Mismatch ✗ → `FAILED (remote: 'dtb not found')`. This is **non-destructive**;
  the device stays in fastboot. If your unit differs, brute-force candidates:
  re-run `patch_lk2nd_dtb.py --msm-rev <hex> --board0 <hex> --board1 <hex>` and
  `fastboot boot` again, watching for `Booting` vs `dtb not found`. Each attempt
  is ~1 s and harmless.

## 4. Dump your partitions (make a backup!)

With lk2nd running:

```bash
fastboot fetch boot    stock-boot.img
fastboot fetch system  stock-system.img
fastboot fetch recovery stock-recovery.img
# fastboot getvar partition-size:system   → 0x38400000 (900 MB)
```

Keep `stock-system.img` — it's your undo button. If anything you flash later
bootloops the phone, boot lk2nd again and `fastboot flash system stock-system.img`.

## Why this matters
- `fetch` reads partitions the running Android would deny you (SELinux enforcing,
  `boot` unreadable by shell).
- `flash` + unlocked (dm-verity off) = you can modify `system` and boot it.
- No EDL, no firehose, no disassembly.

Continue to [03 — the sideloading gate patch](03-sideloading-gate-patch.md).
