# The MP02 `boot` partition is not a standard Android boot image

Documented so others don't burn time trying to `magiskboot --unpack` it.

Dump it with lk2nd (`fastboot fetch boot stock-boot.img`) and you'll find:

- **No `ANDROID!` magic anywhere** in the partition. It is not an mkbootimg
  image, so `magiskboot` / `unpackbootimg` can't parse it, and you can't just
  Magisk-patch-and-reflash `boot`.
- Layout, by raw offset (on the unit examined):

  | Offset | Content |
  |---|---|
  | `0x000000` | opaque ~7.1 MB blob (high entropy, no `zImage`/`gzip`/`ELF` magic) — the kernel, in a signed/wrapped form |
  | `0x6c7930` | **FDT** (device tree), 187 690 bytes — plain, parseable |
  | `0x6f5800` | ramdisk #1, `gzip` → `cpio` (`070701`), ~1.67 MB |
  | `0x805800` | ramdisk #2, `gzip` → `cpio` (`070701`), ~1.71 MB |

- The embedded FDT is genuine and identifies the device:
  `model = "Qualcomm Technologies, Inc. MSM8909 QRD SKUE SIM MP02"`,
  `qcom,board-id = <0x0001000b 0x0000000c>` — which is exactly the match the LK
  wants (see [02](02-lk2nd-partition-access.md)).

So the ramdisk and DTB are recoverable, but the **kernel region is opaque**: you
can't drop the stock kernel into a freshly-built standard boot image, and
`magiskboot` won't touch the whole thing. That's why **root via a quick Magisk
`boot` patch is blocked** on this device.

### Consequence
Sideloading (the useful goal) is solved entirely in the **`system`** partition
(see [03](03-sideloading-gate-patch.md)) and needs none of this. Root would
require building a bootable kernel+ramdisk from scratch with the MP02 DTB — an
open problem, not covered here.
