"""Check portable inventory defaults, adapter boundaries and generated workspaces."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "game-dev/scripts"
sys.path.insert(0, str(SCRIPTS))
import inventory


class PortableInventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Portable fixture"
        self.root.mkdir()

    def put(self, name, data=b"x"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_authored_inputs_and_exclusions(self):
        inputs = [
            "CMakeLists.txt", "Tool", "rules.unregistered", "src/Build/Checks.cpp",
            "Game/Build/Android/Settings.ini", "Game/ThirdParty/Source/Command.cpp",
            "Game/Content/UserActions.ini", "Game/Content/.environment", ".env.example",
            "Game/Content/Saved/Notes.md", "Game/Content/Data.txt", "tests/fixtures/README.md",
            "Game/Plugins/Example/Artifact.unfamiliar", "Assets/Logs/Title.texture",
            "scripts/новая команда", "tools/converter", "tests/helpers/example.bin",
        ]
        excluded = [
            "workflow/.lead.lock", "workflow/upstream.json", "tools/review_policy.py",
            "docs/research/notes.md", "docs/generated/extra", "docs/architecture/A.json",
            "reports/Task.md", "reports/Task.txt", "reports/Task.json", "review.md",
            ".gitattributes", ".gitignore", ".gitmodules", ".git/HEAD", ".agents/private",
            "Game/.DS_Store", "Game/Thumbs.db", "Game/Config/Local/Key",
            "Game/Config/DefaultEditorPerProjectUserSettings.ini.local",
            "Game/Config/DefaultCrypto.ini", "Game/Config/UserKeyboard.ini",
            ".env", ".env.local", ".envrc", "src/.env.json", "UserConfig.ini", "Game/Private.key", "credentials",
            "Game/Config/Cert.pfx", ".ssh/id_rsa", "Game/Source/test.pyc", "build/Tool",
            "Game/Plugins/Example/Intermediate/Private.h", "Game/Saved/save.json",
        ]
        for name in inputs + excluded:
            self.put(name)
        self.assertEqual(list(inventory.scan(self.root)), sorted(inputs))
        for name in excluded:
            self.assertFalse(inventory.tracked(name), name)

    def test_exact_fingerprints_and_lfs_for_unfamiliar_inputs(self):
        data = b"x" * (1024 * 1024 - 1) + b"\r\nline\r\n\r"
        raw = hashlib.sha256(data).hexdigest()
        normalized = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
        pointer = f"version https://git-lfs.github.com/spec/v1\noid sha256:{raw}\nsize {len(data)}\n"
        for name in ("Tool", "src/mesh.obj", "assets/shape.custom"):
            path = self.put(name, data)
            self.assertEqual(inventory.fingerprint(path), raw)
            path.write_bytes(pointer.encode("ascii"))
            self.assertEqual(inventory.fingerprint(path), raw)
            path.write_bytes(data.replace(b"\r\n", b"\n"))
            self.assertNotEqual(inventory.fingerprint(path), raw)
        for name in ("CMakeLists.txt", "Makefile", "src/lines.txt", "src/scene.md", "src/code.cpp"):
            self.assertEqual(inventory.fingerprint(self.put(name, data)), normalized)

    def test_project_adapter_receives_root_relative_paths_and_cannot_escape(self):
        self.put("Outside")
        self.put("Source/Content/Unknown")
        self.put("Source/Local/Skipped")
        self.put("Source/Omitted")
        result = inventory.scan(self.root, start="Source", ignored=lambda p: p == "Source/Local",
                                tracked=lambda p: p != "Source/Omitted")
        self.assertEqual(list(result), ["Source/Content/Unknown"])
        for start in ("..", ".", self.root.parent, "Source/Content", "Missing"):
            with self.assertRaises(ValueError):
                inventory.scan(self.root, start=start)
        try:
            (self.root / "Link").symlink_to(self.root.parent, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("Creating symlinks is unavailable")
        with self.assertRaisesRegex(ValueError, "linked"):
            inventory.scan(self.root, start="Link")

    def test_nonportable_duplicates_rejected_for_extensionless_inputs(self):
        self.put("src/Command")
        if (self.root / "src/command").exists():
            self.skipTest("Filesystem already folds case")
        self.put("src/command")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            inventory.scan(self.root)

    def test_generated_workspace_detects_add_edit_delete_and_preserves_baseline(self):
        def invoke(*args, fail=False):
            result = subprocess.run([sys.executable, "-B", "tools/gameflow.py", *args], cwd=self.root,
                                    capture_output=True, encoding="utf-8", timeout=30)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.returncode == 0, not fail, (args, result.stderr))
            return result.stdout

        old = self.put("Input/Tool", b"a\r\n")
        removed = self.put("Data/map.unregistered", b"map")
        subprocess.run([sys.executable, "-B", str(SCRIPTS / "gameflow.py"), "--root", str(self.root),
                        "init", "--title", "Fixture"], check=True, capture_output=True, timeout=30)
        invoke("check")
        baseline = self.root / "workflow/implementation.json"
        before = baseline.read_bytes()
        self.assertEqual(json.loads(before)["files"], inventory.scan(self.root))
        old.write_bytes(b"a\n")
        removed.unlink()
        added = self.put("AnotherFormat.new", b"extra")
        digest = lambda data: hashlib.sha256(data).hexdigest()
        changes = json.loads(invoke("changes"))["changes"]
        self.assertEqual(changes, {
            "Input/Tool": {"before": digest(b"a\r\n"), "after": digest(b"a\n")},
            "Data/map.unregistered": {"before": digest(b"map"), "after": None},
            "AnotherFormat.new": {"before": None, "after": digest(b"extra")},
        })
        for command in ("status", "build", "check"):
            invoke(command, fail=True)
        self.assertEqual(baseline.read_bytes(), before)
        old.write_bytes(b"a\r\n")
        removed.write_bytes(b"map")
        added.unlink()
        invoke("check")
