import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "zongjie" / "scripts" / "render_share_card.py"


class ShareCardTests(unittest.TestCase):
    def test_private_checkpoint_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "checkpoint.json"
            checkpoint.write_text(json.dumps({"shareable_public": False, "report": "private"}), encoding="utf-8")
            result = subprocess.run([sys.executable, str(SCRIPT), "--checkpoint", str(checkpoint), "--out-file", str(Path(directory) / "card.html")], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 2)
            self.assertIn("shareable_public", result.stdout)

    def test_public_checkpoint_renders_self_contained_html(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "checkpoint.json"
            checkpoint.write_text(json.dumps({"shareable_public": True, "title": "阶段成果", "period": "本周", "report": "完成 <demo>"}), encoding="utf-8")
            output = Path(directory) / "card.html"
            result = subprocess.run([sys.executable, str(SCRIPT), "--checkpoint", str(checkpoint), "--out-file", str(output)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            html = output.read_text(encoding="utf-8")
            self.assertIn("阶段成果", html)
            self.assertIn("&lt;demo&gt;", html)
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)


if __name__ == "__main__":
    unittest.main()
