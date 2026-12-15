#!/usr/bin/env python3
"""rofi 1.7 misreads quotes inside a /* comment */ that follows a property on the same line
(build 71's Launchpad showed "Error while parsing theme" instead of the apps).
usage: python3 tests/test_rofi_themes.py"""
import glob, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "includes.chroot",
                    "usr", "share", "mangos", "rofi")
bad = 0
files = sorted(glob.glob(os.path.join(ROOT, "*.rasi")))
for f in files:
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        code = line.split("/*", 1)[0]
        comment = line.split("/*", 1)[1] if "/*" in line else ""
        if code.strip() and re.search(r"[\"']", comment):
            print(f"FAIL {os.path.basename(f)}:{n}: quotes in a comment after a property: {line.strip()}")
            bad += 1
        if re.search(r'transparency:\s*"real"', code):
            print(f"FAIL {os.path.basename(f)}:{n}: \"real\" stays opaque under xfwm4, use \"screenshot\"")
            bad += 1
print(f"{len(files)} themes, {bad} problems")
sys.exit(1 if bad or not files else 0)
