#!/usr/bin/env python3
"""
patch_lk2nd_dtb.py — make an lk2nd-msm8909 image bootable on the Punkt MP02 (1st gen).

The MP02's LK bootloader matches the appended DTB's qcom,msm-id / qcom,board-id
against the hardware before booting. A stock lk2nd image carries msm8909 DTBs with
the wrong IDs, so `fastboot boot lk2nd.img` prints "dtb not found".

This rewrites the FIRST pair of qcom,msm-id and qcom,board-id in EVERY embedded DTB
to the MP02 values (same length, in place), so whichever DTB the LK scans matches.

MP02 match IDs (defaults):
    qcom,msm-id   = <0x000000f5 0x00020000>
    qcom,board-id = <0x0001000b 0x0000000c>

Usage:
    python3 patch_lk2nd_dtb.py in.img out.img
    python3 patch_lk2nd_dtb.py in.img out.img --msm-rev 0x20000 --board0 0x1000b --board1 0xc

If `fastboot boot out.img` still says "dtb not found" on your unit, brute-force:
try --msm-rev in {0, 1, 0x10000, 0x20000} and --board1 in {0xc, 0x9, 0}; each
`fastboot boot` is ~1s and non-destructive ("Booting" = match).
"""
import argparse
import struct
import sys

FDT_MAGIC = b"\xd0\x0d\xfe\xed"
SOC_ID = 0x000000F5  # msm8909, fixed


def find_id_props(data):
    """Yield (file_offset_of_value, length, name) for root qcom,msm-id / board-id."""
    i = 0
    while True:
        o = data.find(FDT_MAGIC, i)
        if o < 0:
            break
        i = o + 4
        try:
            (totalsize, off_struct, off_strings, _off_mem, _ver,
             _last, _boot, size_str, size_struct) = struct.unpack_from(">9I", data, o + 4)
        except struct.error:
            continue
        if totalsize <= 0 or o + totalsize > len(data):
            continue
        base = o
        strings = data[base + off_strings: base + off_strings + size_str]
        p = base + off_struct
        depth = 0
        end = base + off_struct + size_struct
        while p + 4 <= end:
            tok = struct.unpack_from(">I", data, p)[0]
            p += 4
            if tok == 1:  # FDT_BEGIN_NODE
                e = data.index(b"\x00", p)
                p = e + 1
                p = (p + 3) & ~3
                depth += 1
            elif tok == 2:  # FDT_END_NODE
                depth -= 1
            elif tok == 3:  # FDT_PROP
                ln, noff = struct.unpack_from(">II", data, p)
                p += 8
                name = strings[noff:strings.index(b"\x00", noff)].decode(errors="replace")
                valoff = p
                p += ln
                p = (p + 3) & ~3
                if depth == 1 and name in ("qcom,msm-id", "qcom,board-id"):
                    yield valoff, ln, name
            elif tok == 9:  # FDT_END
                break


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("infile")
    ap.add_argument("outfile")
    ap.add_argument("--soc-id", type=lambda x: int(x, 0), default=SOC_ID)
    ap.add_argument("--msm-rev", type=lambda x: int(x, 0), default=0x00020000)
    ap.add_argument("--board0", type=lambda x: int(x, 0), default=0x0001000B)
    ap.add_argument("--board1", type=lambda x: int(x, 0), default=0x0000000C)
    args = ap.parse_args()

    data = bytearray(open(args.infile, "rb").read())
    n = 0
    for valoff, _ln, name in find_id_props(data):
        if name == "qcom,msm-id":
            struct.pack_into(">II", data, valoff, args.soc_id, args.msm_rev)
        else:  # qcom,board-id
            struct.pack_into(">II", data, valoff, args.board0, args.board1)
        n += 1
    if n == 0:
        sys.exit("no qcom,msm-id/board-id properties found — is this an lk2nd/DTB image?")
    open(args.outfile, "wb").write(data)
    print(f"patched {n} ID properties -> {args.outfile}")
    print(f"  msm-id   = <0x{args.soc_id:08x} 0x{args.msm_rev:08x}>")
    print(f"  board-id = <0x{args.board0:08x} 0x{args.board1:08x}>")
    print("now: adb reboot bootloader && fastboot boot " + args.outfile)


if __name__ == "__main__":
    main()
