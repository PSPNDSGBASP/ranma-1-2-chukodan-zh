#!/usr/bin/env python3
"""Regenerate src/patch_data.h from the bundled IPS patches.

The executable carries the two translation patches so the player only needs
the original cartridge image: the picker applies the right patch at run
time. This script turns patches/*.ips into a C header.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def emit(path, name):
    data = open(path, "rb").read()
    lines = [
        "/* Auto-generated from %s — do not hand-edit." % os.path.basename(path),
        " * Regenerate with scripts/gen_patch_data.py.",
        " */",
        "#pragma once",
        "",
        "static const unsigned char %s[] = {" % name,
    ]
    for i in range(0, len(data), 16):
        lines.append("  " + ", ".join("0x%02x" % b for b in data[i:i + 16]) + ",")
    lines.append("};")
    lines.append("static const unsigned long %sLen = %dUL;" % (name, len(data)))
    lines.append("")
    return "\n".join(lines)


def main():
    cn = os.path.join(ROOT, "patches", "Ranma_ZH-CN_v2.10.ips")
    tw = os.path.join(ROOT, "patches", "Ranma_ZH-TW_v2.10.ips")
    out = os.path.join(ROOT, "src", "patch_data.h")
    with open(out, "w", encoding="utf-8") as f:
        f.write(emit(cn, "kIpsZhCn"))
        f.write("\n")
        f.write(emit(tw, "kIpsZhTw"))
    print("wrote", out)


if __name__ == "__main__":
    main()
