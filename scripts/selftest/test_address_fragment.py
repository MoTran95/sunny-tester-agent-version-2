#!/usr/bin/env python3
"""Self-test: the SRS cells filled by the machine keep the part of the address after "#".

Bug this guards (found 2026-12-17): many web apps switch screens with "#" (…/#profile, …/#my-orders). The checker shortened
https://site/#profile to "/", so an SRS row said the user opened "/" and the address stayed "/", while the screenshot
was taken on …/#profile. Run: python -X utf8 scripts/selftest/test_address_fragment.py → RESULT: ALL OK.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = importlib.util.spec_from_file_location("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")
    kbc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kbc)
    got = kbc.dich_buoc("mở https://shop.example.test/#profile")
    check("mở …/#profile ghi là `/#profile`", got == "mở `/#profile`", got)
    got = kbc.dich_buoc("mở https://shop.example.test/")
    check("mở trang chủ vẫn ghi là `/`", got == "mở `/`", got)
    got = kbc.dich_buoc("mở https://shop.example.test/cart?step=2#pay")
    check("giữ cả ?… và #…", got == "mở `/cart?step=2#pay`", got)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
