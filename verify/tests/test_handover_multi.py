#!/usr/bin/env python3
# 全量机检自动发现入口（verify.sh glob verify/tests/test_*.py）：D-41.4 附 HM 正反判据
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAIN = ROOT / "verify" / "handover_multi_check.py"

for flag in ([], ["--neg"]):
    r = subprocess.run([sys.executable, str(MAIN)] + flag, capture_output=True, text=True, timeout=120)
    print((r.stdout or "").strip())
    if r.returncode != 0:
        for ln in (r.stdout or "").splitlines():
            if "✗" in ln:
                print("  ✗ " + ln.strip())
        if r.stderr:
            print(r.stderr.strip()[:400])
        sys.exit(1)
print("✓ handover_multi_check 正跑 4/4 + 反例 2/2")
sys.exit(0)
