"""Round-trip the packaged helper only on disposable GitHub-hosted macOS runners."""
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import macos_cursor as mac
from models import default_presets

if (sys.platform != "darwin" or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.getenv("GITHUB_ACTIONS") != "true"):
    raise SystemExit("Only for GitHub-hosted macOS runners")

if "--packaged" in sys.argv:
    mac.HELPER = Path("dist/Cursor Studio.app/Contents/MacOS/cursor-helper").resolve()


def describe(entry):
    import struct
    return {**entry, "Representations": [struct.unpack_from(">II", png, 16)
            for png in entry["Representations"]]}


originals = mac._native("snapshot", [name for names in mac.NAMES.values() for name in names])
print("Readable cursor keys:", sorted(originals), flush=True)
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    try:
        for index in (5, 1):
            style = default_presets()[index]
            count = mac.apply_theme(style, root)
            print(style.motion, "verified roles:", count, flush=True)
            if count != len(mac.NAMES):
                raise RuntimeError("Some roles were not verified")
    finally:
        if (root / "previous.cape").exists():
            try:
                mac.restore_theme(root)
            finally:
                restored = mac._native("snapshot", list(originals))
                for name in originals:
                    if name not in restored:
                        raise RuntimeError(f"Missing cursor after restore: {name}")
                    if describe(originals[name]) != describe(restored[name]):
                        print(name, "expected", describe(originals[name]), "got", describe(restored[name]))
                        raise RuntimeError(f"Restored cursor differs: {name}")
            print("Original cursors restored", flush=True)
