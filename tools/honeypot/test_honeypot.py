"""Tests for the standalone decoy honeypot.  No admin rights needed.

    python -m unittest discover -s tools/honeypot -v
"""

import io
import json
import os
import re
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import honeypot as h  # noqa: E402


def sandbox(td: str) -> Path:
    root = Path(td)
    for d in ("Desktop", "Documents", "AppData/Local", "AppData/Roaming"):
        (root / d).mkdir(parents=True)
    return root


class PlanAndPlant(unittest.TestCase):
    def test_plan_writes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            out = io.StringIO()
            with redirect_stdout(out):
                code = h.main(["plan", "--root", td])
            self.assertEqual(code, 0)
            self.assertIn("would plant", out.getvalue())
            self.assertIn("Nothing was written", out.getvalue())
            self.assertFalse((root / "Desktop" / "passwords.txt").exists())
            self.assertFalse((root / ".aba-honeypot" / "manifest.json").exists())

    def test_plant_then_status_then_remove(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(h.main(["plant", "--root", td, "--yes"]), 0)
            man = json.loads((root / ".aba-honeypot" / "manifest.json").read_text())
            self.assertGreater(len(man["files"]), 5)
            for rec in man["files"]:
                self.assertTrue(Path(rec["path"]).exists())
                self.assertTrue(Path(rec["path"]).resolve().is_relative_to(root.resolve()))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(h.main(["status", "--root", td]), 0)
                self.assertEqual(h.main(["remove", "--root", td, "--yes"]), 0)
            left = [r for r in man["files"] if Path(r["path"]).exists()]
            self.assertEqual(left, [])

    def test_never_overwrites_a_real_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            real = root / "Desktop" / "passwords.txt"
            real.write_text("my real passwords")
            with redirect_stdout(io.StringIO()):
                h.main(["plant", "--root", td, "--yes"])
            self.assertEqual(real.read_text(), "my real passwords")

    def test_remove_keeps_a_changed_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            with redirect_stdout(io.StringIO()):
                h.main(["plant", "--root", td, "--yes"])
            man = json.loads((root / ".aba-honeypot" / "manifest.json").read_text())
            keeper = Path(man["files"][0]["path"])
            keeper.write_bytes(b"the real app moved in")
            with redirect_stdout(io.StringIO()):
                h.main(["remove", "--root", td, "--yes"])
            self.assertTrue(keeper.exists())
            self.assertIn("the real app moved in", keeper.read_text())

    def test_ssh_and_browser_profiles_are_opt_in(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            (root / "AppData" / "Local" / "Google" / "Chrome" / "User Data").mkdir(parents=True)
            with redirect_stdout(io.StringIO()):
                h.main(["plan", "--root", td])
            self.assertFalse((root / ".ssh" / "id_rsa").exists())
            env = h.user_env(root)
            ids = {t.id for t in h.build_targets(env, drives=False)}
            self.assertNotIn("ssh-key", ids)
            self.assertNotIn("chrome-logins", ids)
            ids = {t.id for t in h.build_targets(env, drives=False, ssh=True, browser_profiles=True)}
            self.assertIn("ssh-key", ids)
            self.assertIn("chrome-logins", ids)

    def test_discord_token_text_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            with redirect_stdout(io.StringIO()):
                h.main(["plant", "--root", td, "--yes"])
            for p in (root / "Desktop" / "discord_token.txt",
                      root / "AppData" / "Roaming" / "discord" / "token.txt"):
                self.assertTrue(p.exists())
                self.assertRegex(p.read_text(), r"\.[A-Za-z0-9]{6}\.")

    def test_env_decoys_contain_fake_api_keys(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            with redirect_stdout(io.StringIO()):
                h.main(["plant", "--root", td, "--yes"])
            text = (root / ".env").read_text()
            for key in ("OPENAI_API_KEY", "GITHUB_TOKEN", "AWS_ACCESS_KEY_ID", "DISCORD_BOT_TOKEN"):
                self.assertIn(key, text)
            self.assertIn("FAKE", text)
            self.assertIn("invalid", text)

    def test_discord_token_shape(self):
        token = h.fake_discord_token()
        self.assertRegex(token, r"^[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{6,10}\.[A-Za-z0-9_-]{38}$")
        self.assertNotIn("FAKE", token)  # shape only: it must not be a valid signature

    def test_cookies_are_real_sqlite(self):
        data = h.moz_cookies()
        self.assertTrue(data.startswith(b"SQLite format 3\x00"))


class Watch(unittest.TestCase):
    def test_read_is_detected(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            with redirect_stdout(io.StringIO()):
                h.main(["plant", "--root", td, "--yes"])
            man = json.loads((root / ".aba-honeypot" / "manifest.json").read_text())
            recs = man["files"]
            base = {}
            for r in recs:
                st = Path(r["path"]).stat()
                base[r["path"]] = (st.st_atime_ns, st.st_mtime_ns, st.st_size)
            time.sleep(0.02)
            victim = Path(recs[0]["path"])
            victim.read_bytes()
            # Some file systems keep the old access time.  A future access
            # time is exactly what a read leaves behind, so make it explicit.
            st = victim.stat()
            os.utime(victim, ns=(st.st_atime_ns + 2_000_000_000, st.st_mtime_ns))
            events = h.watch_once(recs, base)
            self.assertTrue(any(e == "read" and Path(r["path"]) == victim for e, r in events))

    def test_write_is_detected(self):
        with tempfile.TemporaryDirectory() as td:
            root = sandbox(td)
            with redirect_stdout(io.StringIO()):
                h.main(["plant", "--root", td, "--yes"])
            man = json.loads((root / ".aba-honeypot" / "manifest.json").read_text())
            recs = man["files"]
            base = {r["path"]: (Path(r["path"]).stat().st_atime_ns,
                                Path(r["path"]).stat().st_mtime_ns,
                                Path(r["path"]).stat().st_size) for r in recs}
            Path(recs[0]["path"]).write_bytes(b"changed")
            events = h.watch_once(recs, base)
            self.assertTrue(any(e == "modified" for e, _ in events))


if __name__ == "__main__":
    unittest.main()
