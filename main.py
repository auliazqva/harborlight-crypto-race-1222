"""Harborlight Macro sandbox entrypoint (predicted-crypto-race-02).

Offline, env_secrets=false: copies the bind-by-receipt PREDICTED.json from
the repository root (/bot) to /output/PREDICTED.json, byte-identical on
every run. The live bot is python/main.py, run outside the sandbox.
"""
import os, shutil, sys
from pathlib import Path

def main() -> int:
    bot = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(bot / "PREDICTED.json", out / "PREDICTED.json")
    except OSError as exc:
        print(f"PREDICTED.json copy failed: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
