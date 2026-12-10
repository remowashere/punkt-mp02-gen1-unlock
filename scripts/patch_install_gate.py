#!/usr/bin/env python3
"""
patch_install_gate.py — defeat the MP02's INSTALL_FAILED_NOT_SUPPORT sideload gate.

Input: a de-quickened services dex (from
    vdexExtractor -i services.vdex -o out/ --ignore-crc-error
    -> out/services_classes.dex ).

The gate lives in PackageManagerShellCommand.isAllowed(), which returns
    (ro.build.type == "user") XOR 1   -> false on retail "user" builds.
It is compiled (in smali) as:
    const/4 v0, 1           ; 12 10
    xor-int/lit8 v0, v0, 1  ; df 00 00 01
    return v0               ; 0f 00
i.e. the byte sequence  12 10 df 00 00 01 0f 00 .

We flip the single opcode 0xdf (xor-int/lit8) to 0xde (or-int/lit8). Then
`v0 | 1` is 1 for every input, so isAllowed() always returns true. Same length,
instruction boundaries intact, verifier-clean. Afterwards we recompute the dex
header's Adler-32 checksum (offset 8) and SHA-1 signature (offset 12) so the dex
is self-consistent.

Usage:
    python3 patch_install_gate.py services_classes.dex classes.dex
"""
import hashlib
import sys
import zlib

PATTERN = bytes.fromhex("1210df0000010f00")  # const/4 v0,1 ; xor-int/lit8 v0,v0,1 ; return v0
XOR_OFF = 2                                   # index of the 0xdf opcode within PATTERN


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, "rb").read())

    if data[:8] != b"dex\n037\0" and data[:4] != b"dex\n":
        sys.exit("input does not look like a dex file (expected 'dex\\n037\\0' magic)")

    hits = [i for i in range(len(data)) if data[i:i + len(PATTERN)] == PATTERN]
    if len(hits) != 1:
        sys.exit(f"expected exactly one gate pattern, found {len(hits)} "
                 f"at {[hex(h) for h in hits]} — aborting (locate manually).")

    off = hits[0] + XOR_OFF
    assert data[off] == 0xDF, hex(data[off])
    data[off] = 0xDE  # xor-int/lit8 -> or-int/lit8
    print(f"patched xor-int/lit8 -> or-int/lit8 at file offset 0x{off:x}")

    # dex header: signature = SHA-1 over bytes[32:]  (offset 12, 20 bytes)
    #             checksum  = Adler-32 over bytes[12:] (offset 8, 4 bytes)
    data[12:32] = hashlib.sha1(data[32:]).digest()
    chk = zlib.adler32(data[12:]) & 0xFFFFFFFF
    data[8:12] = chk.to_bytes(4, "little")

    open(dst, "wb").write(data)
    print(f"wrote {dst} ({len(data)} bytes); checksum=0x{chk:08x}")
    print("next: zip it back into services.jar as classes.dex, then "
          "deploy_to_system.sh")


if __name__ == "__main__":
    main()
