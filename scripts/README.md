# scripts

Stdlib-only where possible. Run the Python with `python3 -I` if you keep them next
to downloaded/extracted files.

| Script | What it does |
|---|---|
| [`patch_lk2nd_dtb.py`](patch_lk2nd_dtb.py) | Rewrite an `lk2nd-msm8909.img`'s DTB `qcom,msm-id`/`qcom,board-id` to the MP02 values so `fastboot boot` matches. See [docs/02](../docs/02-lk2nd-partition-access.md). |
| [`patch_install_gate.py`](patch_install_gate.py) | Flip the one-byte `xor→or` in `PackageManagerShellCommand.isAllowed()` in a de-quickened `services` dex, then fix the dex checksum + signature. See [docs/03](../docs/03-sideloading-gate-patch.md). |
| [`deploy_to_system.sh`](deploy_to_system.sh) | Copy the system image, swap in the patched `services.jar`, delete the stale `oat`, fix perms + SELinux context, `e2fsck`. |

### External tools (not bundled)
- [`vdexExtractor`](https://github.com/anestisb/vdexExtractor) — de-quicken `services.vdex`.
  Build it from source; run with `--ignore-crc-error`.
- `adb`, `fastboot` — Android platform-tools.
- `e2fsprogs` (`debugfs`, `e2fsck`) — `brew install e2fsprogs` on macOS.
- An `lk2nd-msm8909` image from [lk2nd](https://github.com/msm8916-mainline/lk2nd/releases).

Nothing here downloads or contains vendor firmware. You supply your own dumps
(made with lk2nd `fastboot fetch`).
