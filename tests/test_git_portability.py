"""Clone generated projects with Windows checkout settings on any Git host."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

GENERATOR = Path(__file__).resolve().parents[1] / "game-dev/scripts/gameflow.py"


class GitPortability(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "New game"
        self.root.mkdir()

    def initialize(self):
        subprocess.run([sys.executable, "-B", str(GENERATOR), "--root", str(self.root),
                        "init", "--title", "Fixture"], check=True, capture_output=True, timeout=30)

    def checkout(self):
        # Keep user-specific Git filters, signing and line endings out of this fixture.
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1")
        for args in (["init", "-q"], ["config", "core.autocrlf", "false"], ["add", "."],
                     ["-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "Fixture"],
                     ["clone", "-q", "--no-local", "--config", "core.autocrlf=true", ".", "../Windows copy"]):
            subprocess.run(["git", *args], cwd=self.root, env=env, check=True, capture_output=True, timeout=30)
        clone = self.root.parent / "Windows copy"
        status = subprocess.run(["git", "status", "--porcelain"], cwd=clone, env=env,
                                check=True, capture_output=True, timeout=30)
        self.assertEqual(status.stdout, b"")
        return clone

    def workflow(self, root, command, fail=False):
        result = subprocess.run([sys.executable, "-B", "tools/gameflow.py", command],
                                cwd=root, capture_output=True, encoding="utf-8", timeout=30)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode == 0, not fail, result.stderr)
        return result.stdout

    def test_autocrlf_clone_preserves_inputs_and_still_detects_edits(self):
        inputs = {"Game/Text/Dialogue.custom": b"one\ntwo\n",
                  "Game/Text/Story": b"chapter\n",
                  "Game/Text/Legacy": b"old\r\nformat\r\n",
                  "Game/Text/Note.txt": b"text\n",
                  "Game/Content/Scene.custom": b"binary\0\r\n\xff\n"}
        for name, body in inputs.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        # A recognized text file is normalized to LF, the neighboring unknown file is not.
        (self.root / "Game/Text/Note.txt").write_bytes(b"text\r\n")
        self.initialize()
        self.workflow(self.root, "check")
        baseline = self.root / "workflow/implementation.json"
        original = baseline.read_bytes()
        self.assertEqual(json.loads(original)["files"],
                         {name: hashlib.sha256(body).hexdigest() for name, body in inputs.items()})
        clone = self.checkout()
        attributes = (clone / ".gitattributes").read_bytes()
        self.assertNotIn(b"\r", attributes)
        self.assertEqual(attributes, (self.root / ".gitattributes").read_bytes())
        self.assertEqual(json.loads(self.workflow(clone, "changes"))["changes"], {})
        self.workflow(clone, "check")
        for name, body in inputs.items():
            self.assertEqual((clone / name).read_bytes(), body, name)
        (clone / "Game/Text/Story").write_bytes(b"edited\n")
        (clone / "Game/Content/Scene.custom").write_bytes(b"binary\0\n\xff\n")
        self.assertEqual(set(json.loads(self.workflow(clone, "changes"))["changes"]),
                         {"Game/Text/Story", "Game/Content/Scene.custom"})
        self.workflow(clone, "check", fail=True)
        self.assertEqual((clone / "workflow/implementation.json").read_bytes(), original)

    def test_existing_attributes_and_lfs_rules_survive_init(self):
        attributes = self.root / ".gitattributes"
        custom = (b"* text=auto eol=lf\n*.cmd text eol=crlf\n"
                  b"*.uasset filter=lfs diff=lfs merge=lfs -text\n")
        attributes.write_bytes(custom)
        (self.root / "Launch.cmd").write_bytes(b"@echo off\r\n")
        self.initialize()
        self.assertEqual(attributes.read_bytes(), custom)
        clone = self.checkout()
        self.assertEqual((clone / ".gitattributes").read_bytes(), custom)
        self.assertEqual((clone / "Launch.cmd").read_bytes(), b"@echo off\r\n")
        self.workflow(clone, "check")
