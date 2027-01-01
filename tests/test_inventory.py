"""Portable inventory checks on temporary projects, with no editor or Git dependency."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "game-dev/scripts"
sys.path.insert(0, str(SCRIPTS))
import inventory


class Inventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Fixture with spaces"
        self.root.mkdir()

    def put(self, name, data=b"x"):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def test_generated_workspace(self):
        subprocess.run([sys.executable, "-B", str(SCRIPTS / "gameflow.py"), "--root", str(self.root),
                        "init", "--title", "Example"], check=True, capture_output=True)
        self.assertEqual(inventory.scan(self.root), {})

    def test_files_and_cache_boundaries(self):
        game = ["main.py", "src/input.cpp", "Assets/Scenes/Home.unity", "Assets/Actors/Player.cs",
                "ProjectSettings/InputManager.asset", "project.godot", "map.tscn", "scripts/hero.gd",
                "Game/Config/DefaultInput.ini", "Game/Shaders/Sky.usf", "Game/Game.uproject",
                "Game/Content/Home.umap", "test/data.json", "reports/helper.js", "tools/importer.py",
                "docs/planning/behavior/helper.js", "Game/docs/planning/behavior/Select.json",
                "docs/planning/behavior/sub/Select.json", "docs/planning/behavior/1invalid.json"]
        ignored = ["node_modules/demo/main.js", "Library/Editor/Settings.json", "build/main.cpp",
                   "Game/Plugins/Test/Intermediate/Private.h", ".git/config.json", "Game/Saved/save.json",
                   "UserSettings/editor.json", ".godot/scene.cfg", "Game/Config/Local/custom.ini",
                   "reports/Task.json", "review.md", "review.txt", ".env.json", "secrets.json",
                   "docs/planning/behavior/Select.json"]
        for name in game + ignored:
            self.put(name)
        self.assertEqual(list(inventory.scan(self.root)), sorted(game))
        for name in ("", ".", "../src/a.cpp", "src/./a.cpp", "/game.cpp", "C:/file.js", "src//x.py",
                     "back\\path.ts", "bad\nname.py", "game.cpp/", None):
            self.assertFalse(inventory.tracked(name), name)

    def test_line_endings_and_binary_hashes(self):
        data = b"x" * (1024 * 1024 - 1) + b"\r\nline\r\n\r"
        raw = hashlib.sha256(data).hexdigest()
        normalized = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
        for name in ("test.cpp", "evidence.md", "reports/review.json"):
            self.assertEqual(inventory.fingerprint(self.put(name, data)), normalized)
        asset = self.put("Assets/Level.uasset", data)
        self.assertEqual(inventory.fingerprint(asset), raw)
        pointer = f"version https://git-lfs.github.com/spec/v1\noid sha256:{raw}\nsize {len(data)}\n"
        asset.write_bytes(pointer.encode("ascii"))
        self.assertEqual(inventory.fingerprint(asset), raw)
        asset.write_bytes(data + b"x")
        self.assertNotEqual(inventory.fingerprint(asset), raw)

    def test_refuse_links_and_skip_ignored_trees(self):
        outside = self.root.parent / "outside.cpp"
        outside.write_bytes(b"untouched")
        try:
            link = self.root / "file.cpp"
            link.symlink_to(outside)
        except (NotImplementedError, OSError):
            self.skipTest("Creating symlinks is unavailable")
        with self.assertRaisesRegex(ValueError, "file.cpp"):
            inventory.scan(self.root)
        link.unlink()
        (self.root / "node_modules").symlink_to(self.root.parent, target_is_directory=True)
        self.assertEqual(inventory.scan(self.root), {})
        (self.root / "src").symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "src"):
            inventory.scan(self.root)
