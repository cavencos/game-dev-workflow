"""Always enforce local byte guards. Enable calibrated token gates with run_checks.py --release."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import context_meter as meter
from run_checks import EXPECTED, missing_metrics, report

ROOT = Path(__file__).resolve().parents[1]


class OutputContract(unittest.TestCase):
    def test_test_report_preserves_evidence(self):
        normal = "test_one (case.Test.test_one) ... ok\n"
        warning = "Warning about test inputs\n"
        good = normal + warning + "Ran 1 test in 0.1s\n\nOK\n"
        self.assertEqual(report(good, 0), good[len(normal):])
        for end in ("\n", "\r\n"):
            logged = (good + "o200k_base index 15 / 30\no200k_base skill 18 / 57\n").replace("\n", end)
            self.assertEqual(report(logged, 0), logged.partition(end)[2])
            self.assertEqual(report(logged, 1), logged)
        self.assertEqual(report(good, 1), good)
        for log in ["Ran 0 tests in 0s\nOK\n", normal+"FAILED (failures=1)\n",
                    good+" (skipped=1)\n", normal+"Traceback", normal]:
            self.assertEqual(report(log, 0), log)

    def test_limits_are_enforced(self):
        self.assertEqual(missing_metrics("OK"), sorted(EXPECTED))
        self.assertFalse(missing_metrics("".join(f"o200k_base {label} 1 / 2\n" for label in EXPECTED)))
        with self.assertRaises(AssertionError):
            meter.budget(self, "byte guard", "test", 2, 20)
        if meter.EXACT:
            self.assertEqual([meter.tokens(s) for s in ("hello world", "antidisestablishmentarianism",
                             "2 + 2 = 4", "お誕生日おめでとう")], [2, 6, 7, 8])
            with self.assertRaises(AssertionError):
                meter.budget(self, "token guard", "hello world", 20, 1)


class EntryBudgets(unittest.TestCase):
    def test_stable_plan_cost(self):
        import json
        import test_compact
        fixture = test_compact.CompactTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        base = fixture.prepare()
        for i in range(100):
            fixture.save("planning/tasks", dict(base, id=f"Case{i}"))
        fixture.run_cli("build")
        plan = json.loads(fixture.plan.read_bytes())["tasks"]
        for key, row in plan.items():
            fixture.save("planning/tasks", dict(base, id=key, reviewed=row["snapshot"]))
        fixture.run_cli("build")
        out = "".join(fixture.run_cli(cmd, "--brief").stdout for cmd in ("build", "check"))
        self.assertEqual(out.count("READY=100"), 2)
        self.assertEqual(out.count("Task changes 0"), 2)
        meter.budget(self, "stable plan", out, 550, 170)

    def test_fresh_entry_and_handoff(self):
        pkg = ROOT / "game-dev"
        meter.budget(self, "skill", (pkg / "SKILL.md").read_text(encoding="utf-8"), 5700, 1050)
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work) / "Example"
            cmd = [sys.executable, "-B"]
            subprocess.run([*cmd, str(pkg / "scripts/gameflow.py"), "--root", str(dest),
                            "init", "--title", "Example"], check=True, stdout=subprocess.PIPE)
            meter.budget(self, "workspace", (dest / "AGENTS.md").read_text(encoding="utf-8"), 5100, 960)
            for name in ("status", "build", "check"):
                output = subprocess.check_output([*cmd, "tools/gameflow.py", name, "--brief"],
                                                 cwd=dest, encoding="utf-8")
                meter.budget(self, name, output, 700, 180)
            metadata = "".join(line for path in (dest / ".codex/agents").glob("*.toml")
                               for line in path.read_text(encoding="utf-8").splitlines(True)
                               if line.startswith("description ="))
            self.assertEqual(len(metadata.splitlines()), 6)
            meter.budget(self, "role descriptions", metadata, 650, 140)


if __name__ == "__main__":
    unittest.main()
