"""python3 -m unittest discover tests   (standard library only; no network, no real gh)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "pr-screenshots"
TRAILER = "🤖 Generated with [Claude Code](https://claude.com/claude-code)"


class PrScreenshots(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        for d in ("bin", "state", "shots"):
            (self.dir / d).mkdir()
        gh = self.dir / "bin" / "gh"
        gh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE / "fake_gh.py"}" "$@"\n')
        gh.chmod(0o755)
        self.body = self.dir / "state" / "body.md"
        self.body.write_text(f"What changed.\n\n{TRAILER}\n")
        self.env = {**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}",
                    "FAKE_GH": str(self.dir / "state"), "SKILL_EVENTS_DIR": str(self.dir / "events")}

    def shot(self, name, content=b"png"):
        path = self.dir / "shots" / name
        path.write_bytes(content)
        return str(path)

    def run_script(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                           env=self.env, cwd=self.dir)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def calls(self):
        return [json.loads(line) for line in (self.dir / "state" / "calls.jsonl").read_text().splitlines()]

    # -- file names ---------------------------------------------------------------------------

    def test_names_with_spaces_commas_and_parentheses(self):
        names = ["admin health, backup ok (phone).png", "half (open.png", "100% done #2.png", "a[1] <b>.png"]
        self.run_script("--pr", "7", *[self.shot(n) for n in names])
        body = self.body.read_text()
        self.assertEqual(body.count("user-attachments/assets/"), 4, body)
        self.assertNotIn("shots/", body)
        self.assertIn("**admin health, backup ok (phone)**\n\n![admin health, backup ok (phone)](https://", body)
        self.assertTrue(body.rstrip().endswith(TRAILER), "nothing may be appended after the trailer")

    def test_folder_with_spaces(self):
        (self.dir / "shots" / "2 TB drive").mkdir()
        self.run_script("--pr", "7", self.shot("2 TB drive/after.png"))
        self.assertIn("![after](https://", self.body.read_text())

    def test_caption_with_brackets_keeps_the_image(self):
        self.run_script("--pr", "7", "--caption", "Menu [beta] ]", self.shot("a.png"))
        self.assertIn(r"![Menu \[beta\] \]](https://", self.body.read_text())

    def test_video_is_a_bare_url(self):
        self.run_script("--pr", "7", self.shot("demo clip.mp4"))
        self.assertRegex(self.body.read_text(), r"(?m)^https://github.com/user-attachments/assets/0$")

    # -- captions attached to the file ----------------------------------------------------------

    def test_caption_written_onto_the_file(self):
        a, b, c = self.shot("a.png"), self.shot("b.png"), self.shot("c.png")
        self.run_script("--pr", "7", "--replace", f"{a}=Closed (x=1&y=0)", f"{b}#Open #2", f"{c}:Half open")
        for caption in ("**Closed (x=1&y=0)**", "**Open #2**", "**Half open**"):
            self.assertIn(caption, self.body.read_text())

    def test_double_colon_caption_and_short_repo_flag(self):
        self.run_script("--pr", "12", "-R", "octo/site", f"{self.shot('a.jpg')}::Buy: or build")
        self.assertIn("**Buy: or build**", self.body.read_text())

    def test_a_real_file_name_wins_over_the_caption_syntax(self):
        self.shot("a.png")
        self.run_script("--pr", "7", self.shot("a.png=b.png"))
        self.assertIn("**a.png=b**", self.body.read_text())

    def test_missing_file(self):
        r = self.run_script("--pr", "7", "nope.png=Caption", ok=False)
        self.assertIn("No such file: nope.png", r.stderr)

    # -- which PR -------------------------------------------------------------------------------

    def test_pr_url_works_outside_a_clone(self):
        (self.dir / "state" / "no-git").touch()
        self.run_script("--pr", "https://github.com/octo/site/pull/12", self.shot("a.png"))
        edit = next(c for c in self.calls() if c[:2] == ["pr", "edit"] and "--attach" in c)
        self.assertEqual(edit[2:5], ["12", "--repo", "octo/site"])

    def test_outside_a_clone_says_what_to_pass(self):
        (self.dir / "state" / "no-git").touch()
        r = self.run_script("--pr", "12", self.shot("a.png"), ok=False)
        self.assertIn("--repo owner/name", r.stderr)

    # -- the section ----------------------------------------------------------------------------

    def test_append_then_replace(self):
        self.run_script("--pr", "7", self.shot("one.png"))
        self.run_script("--pr", "7", self.shot("two.png"))
        body = self.body.read_text()
        self.assertEqual(body.count("## Screenshots"), 1)
        self.assertLess(body.index("**one**"), body.index("**two**"))
        self.run_script("--pr", "7", "--replace", self.shot("three.png"))
        body = self.body.read_text()
        self.assertNotIn("**one**", body)
        self.assertIn("**three**", body)
        self.assertTrue(body.startswith("What changed."))

    def test_dry_run_changes_nothing(self):
        before = self.body.read_text()
        r = self.run_script("--pr", "7", "--dry-run", self.shot("one.png"))
        self.assertIn("## Screenshots", r.stdout)
        self.assertEqual(self.body.read_text(), before)

    def test_a_failed_upload_leaves_no_broken_image(self):
        r = self.run_script("--pr", "7", self.shot("good.png"), self.shot("bad one.png", b"FAIL"), ok=False)
        body = self.body.read_text()
        self.assertIn("![good](https://", body)
        self.assertNotIn("bad one", body)
        self.assertEqual(body.count("!["), 1, body)
        self.assertIn("bad one.png", r.stderr)

    def test_when_every_upload_fails_the_section_goes_too(self):
        before = self.body.read_text().strip()
        self.run_script("--pr", "7", self.shot("bad.png", b"FAIL"), ok=False)
        self.assertEqual(self.body.read_text().strip(), before)

    # -- the event log --------------------------------------------------------------------------

    def events(self):
        return [json.loads(x) for x in (self.dir / "events" / "pr-screenshots.jsonl").read_text().splitlines()]

    def test_no_events_folder_means_no_log(self):
        self.run_script("--pr", "7", self.shot("a.png"))
        self.assertFalse((self.dir / "events").exists())

    def test_events_hold_counts_and_no_names(self):
        (self.dir / "events").mkdir()
        self.run_script("--pr", "7", "--caption", "Secret caption", self.shot("private name.png"), self.shot("b.mp4"))
        self.run_script("--pr", "7", "missing file.png", ok=False)
        good, bad = self.events()
        self.assertEqual((good["skill"], good["op"], good["ok"], good["images"], good["videos"]),
                         ("pr-screenshots", "append", True, 1, 1))
        self.assertIsInstance(good["ms"], int)
        self.assertRegex(good["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual((bad["ok"], bad["error"]), (False, "no_such_file"))
        for word in ("private", "Secret", "missing", "octo", str(self.dir)):
            self.assertNotIn(word, json.dumps([good, bad]))

    def test_an_unwritable_log_breaks_nothing(self):
        (self.dir / "events").mkdir()
        (self.dir / "events" / "pr-screenshots.jsonl").mkdir()
        self.run_script("--pr", "7", self.shot("a.png"))


if __name__ == "__main__":
    unittest.main()
