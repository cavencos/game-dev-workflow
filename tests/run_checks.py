"""Run full unittest suites. Keep verbose evidence locally and limit success noise."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SUITES = {"workflow": ["-m", "unittest", "discover", "-s", "tests", "-v"]}


def report(log, code):
    """Only known success lines are redundant. Do not mask partial or failed runs."""
    if code or not re.search(r"^Ran [1-9]\d* tests? in ", log, re.M) or not re.search(
            r"^OK\r?(?:\no200k_base [^\r\n]+ [0-9]+ / [0-9]+\r?)*\s*\Z", log, re.M):
        return log
    return "".join(line for line in log.splitlines(True)
                   if not re.fullmatch(r"test_[\w]+ \([^\r\n]+\) \.\.\. ok\r?\n", line))


EXPECTED = ['skill', 'workspace', 'status', 'build', 'check', 'role descriptions', 'stable plan']


def missing_metrics(log):
    observed = set(re.findall(r"^o200k_base (.+?) [0-9]+ / [0-9]+$", log, re.M))
    return sorted(set(EXPECTED) - observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="Require exact token tests with verified o200k_base data")
    parser.add_argument("--verbose", action="store_true", help="Also print passing cases")
    args = parser.parse_args()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env["GAME_DEV_RELEASE_CHECK"] = "1" if args.release else "0"
    result = 0
    for name, command in SUITES.items():
        run = subprocess.run([sys.executable, "-B", *command], cwd=ROOT, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        with tempfile.NamedTemporaryFile(prefix=name+"-", suffix=".log", delete=False) as out:
            out.write(run.stdout)
        text = run.stdout.decode("utf-8", "replace")
        print(name, "exit="+str(run.returncode), "full log", out.name, flush=True)
        print((text if args.verbose else report(text, run.returncode)).rstrip(), flush=True)
        result = result or run.returncode
        if name == "workflow" and args.release and not run.returncode:
            missing = missing_metrics(text.replace("\r\n", "\n"))
            if missing:
                print("Missing required token checks", missing, file=sys.stderr)
                result = 1
    return result


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
