#!/usr/bin/env python3
"""IPS patch applier for the Ranma 1/2 Chinese patches (亂馬1/2 朱貓團的秘寶).

Record layout (standard IPS):
    3 bytes offset (24-bit big-endian, ABSOLUTE address in the target ROM)
    2 bytes length
    N bytes data
    length == 0 means an RLE record: 2 bytes count + 1 byte value
    file starts with "PATCH" and ends with "EOF"

IMPORTANT -- the patch does NOT apply to the 1.5 MB cartridge image as-is.
The translation adds Chinese font tiles and helper code to banks that a
1.5 MB cartridge does not have, so the ROM has to be expanded to 4 MB (the
added 2.5 MB are zero bytes) BEFORE the patch is applied:

    1.5 MB clean JP ROM  ->  + 2.5 MB of zeros  ->  4 MB  ->  IPS  ->  4 MB

The offsets in these patches are absolute file offsets, not deltas from the
previous record.

No third-party dependencies -- python3 only.

Usage:
    python3 ips_tool.py apply <base.sfc> <patch.ips> <out.sfc>
    python3 ips_tool.py info  <patch.ips>
    python3 ips_tool.py verify <rom.sfc>
"""
import hashlib
import sys
import zlib

BASE_SIZE = 1572864
TARGET_SIZE = 4194304

# The clean Japanese cartridge image these patches were made against.
BASE_CRC32 = 0xB473F453
BASE_SHA256 = "98a7d94481ba3caae94693c2d3a28dd54a4388a9d459975999d473becef477b6"

# The patched 4 MB images.
OUT = {
    "Ranma_ZH-CN_v2.10.ips": (0x899A35EC, "38c455011983f6f60230564e0ba9e1652ad3ffbd8bb35c5f7ecea956a0f79b0d"),
    "Ranma_ZH-TW_v2.10.ips": (0x135C128F, "d210226927f55e4696a74687ca78fc7f7b4353180910991ac630626adf358b2d"),
}


def parse_ips(path):
    d = open(path, "rb").read()
    if d[:5] != b"PATCH":
        raise ValueError("not an IPS file: missing PATCH magic")
    recs = []
    i = 5
    while i < len(d):
        if d[i:i + 3] == b"EOF":
            break
        off = int.from_bytes(d[i:i + 3], "big")
        i += 3
        size = int.from_bytes(d[i:i + 2], "big")
        i += 2
        if size == 0:
            cnt = int.from_bytes(d[i:i + 2], "big")
            val = d[i + 2]
            i += 3
            data = bytes([val]) * cnt
        else:
            data = d[i:i + size]
            i += size
        recs.append((off, data))
    return recs


def apply(base, recs):
    if len(base) == BASE_SIZE:
        # Expand to 2 MB with zero bytes before patching.
        base = base + bytes(TARGET_SIZE - BASE_SIZE)
    rom = bytearray(base)
    for off, data in recs:
        need = off + len(data)
        if need > len(rom):
            rom.extend(bytes(need - len(rom)))
        rom[off:need] = data
    return bytes(rom)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    if cmd == "apply":
        if len(sys.argv) != 5:
            print("usage: ips_tool.py apply <base.sfc> <patch.ips> <out.sfc>")
            return 2
        base_path, ips_path, out_path = sys.argv[2], sys.argv[3], sys.argv[4]
        base = open(base_path, "rb").read()
        crc = zlib.crc32(base) & 0xFFFFFFFF
        if crc != BASE_CRC32:
            print("base ROM CRC32 is %08x, expected %08x" % (crc, BASE_CRC32))
            print("This is probably not the clean Japanese dump.")
            if len(sys.argv) > 5 and sys.argv[5] == "--force":
                pass
            else:
                return 1
        rom = apply(base, parse_ips(ips_path))
        open(out_path, "wb").write(rom)
        print("wrote %s (%d bytes) crc32=%08x" %
              (out_path, len(rom), zlib.crc32(rom) & 0xFFFFFFFF))
        return 0
    if cmd == "info":
        recs = parse_ips(sys.argv[2])
        size = os_size = 0
        print("patch: %s" % sys.argv[2])
        print("records: %d" % len(recs))
        last = 0
        for off, data in recs:
            last = max(last, off + len(data))
        print("highest offset: 0x%06X (%d bytes)" % (last, last))
        return 0
    if cmd == "verify":
        rom = open(sys.argv[2], "rb").read()
        crc = zlib.crc32(rom) & 0xFFFFFFFF
        sha = hashlib.sha256(rom).hexdigest()
        print("size   : %d" % len(rom))
        print("crc32  : %08x" % crc)
        print("sha256 : %s" % sha)
        for name, (want_crc, want_sha) in OUT.items():
            if crc == want_crc and sha == want_sha:
                print("matches: %s" % name)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
