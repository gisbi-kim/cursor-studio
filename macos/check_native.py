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

mac.HELPER = Path("dist/Cursor Studio.app/Contents/MacOS/cursor-helper").resolve()
originals = mac._native("snapshot", [name for names in mac.NAMES.values() for name in names])
print("Readable cursor keys:", sorted(originals), flush=True)
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    try:
        for index in (5, 1):
            style = default_presets()[index]
            count = mac.apply_theme(style, root)
            print(style.motion, "verified roles:", count, flush=True)
            if count < 1:
                raise RuntimeError("No verified cursor")
    finally:
        if (root / "previous.cape").exists():
            mac.restore_theme(root)
            print("Original cursors restored", flush=True)
