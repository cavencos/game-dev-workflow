"""Compare a game with this release using a disposable reference workspace."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'game-dev/scripts'))
import review_policy
sys.path.pop(0)
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()


def checked_root(project):
    project = project.expanduser().resolve(strict=True)
    if not project.is_dir() or project in (ROOT, ROOT / "game-dev"):
        raise ValueError('Choose the root of an existing game.')
    return project


def inspect_path(project, rel):
    target = project / rel
    try:
        for i in range(1, len(rel.parts)+1):
            part = project / Path(*rel.parts[:i])
            if part.is_symlink() or project not in part.resolve().parents:
                return 'SKIP_LINK'
        if not target.exists():
            return 'MISSING'
        if not target.is_file() or target.stat().st_size > 2_000_000:
            return 'INSPECT'
    except (OSError, RuntimeError):
        return 'INSPECT'
    return None


def unique_keys(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate journal key')
    return dict(pairs)


def preflight(project):
    """Report compatibility hints only. Do not execute or print target content."""
    local = ('tools/workflow.py', 'docs/tools/project.py', 'AGENTS.override.md')
    if any(inspect_path(project, Path(name)) != 'MISSING' for name in local):
        yield 'CUSTOM     Local instructions or tools detected. Map local equivalents before adoption.'
    path = Path('workflow/progress.json')
    state = inspect_path(project, path)
    if state:
        yield f'UNKNOWN    Journal {state}. Preserve the local workflow and inspect its native format.'
        return
    try:
        data = json.loads((project / path).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
        marker = data.get('format') if isinstance(data, dict) else None
        if marker == 'game-dev/v4':
            yield 'LEGACY     game-dev/v4. Keep the v4 reader and approvals. Do not replace tools or retag.'
            return
        if marker != 'game-dev/v5':
            yield 'UNKNOWN    Unrecognized format. Inspect the local schema before adoption.'
            return
        rows = data.get('history')
        if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
            raise ValueError('Invalid history')
        for row in rows[1:]:
            batch = row.get('batch')
            if row.get('noDecisions') is True and 'batch' not in row:
                continue
            if (not isinstance(batch, str) or not batch.strip() or 'noDecisions' in row
                    or not isinstance(data.get('reviews'), dict) or batch not in data['reviews']):
                yield 'INSPECT    game-dev/v5 with incomplete checkpoint links. Preserve historical evidence.'
                return
        yield 'SCHEMA     game-dev/v5 declared. Run local validation to verify records and approvals.'
        baseline = inspect_path(project, Path('workflow/implementation.json'))
        if not data.get('implementationBase') or baseline is not None:
            yield 'INSPECT    Verify the original implementation and adoption history before using the v5 baseline procedure.'
        else:
            yield 'BASELINE   Reference present. Use the local validator to verify the inventory and reviews.'
    except (OSError, ValueError, RecursionError):
        yield 'UNKNOWN    Unreadable or invalid journal. Keep the original and inspect a copy.'


def compare(project):
    project = checked_root(project)
    # Never run code from the target. Exclude project state and generated views.
    with tempfile.TemporaryDirectory(prefix='gd-reference-') as tmp:
        reference = Path(tmp) / 'reference'
        subprocess.run(
            [sys.executable, '-B', str(ROOT / 'game-dev/scripts/gameflow.py'),
             '--root', str(reference), 'init', '--title', 'Reference'],
            cwd=tmp, stdout=subprocess.DEVNULL, check=True)
        for path in sorted(reference.rglob('*')):
            rel = path.relative_to(reference)
            if not path.is_file() or not (
                rel.as_posix() in ('AGENTS.md', '.gitattributes') or rel.parts[0] in ('tools', '.codex')
                or rel.parts[0] == 'workflow' and rel.suffix == '.md'
            ):
                continue
            target = project / rel
            state = inspect_path(project, rel)
            if state is None:
                try:
                    state = ('MATCH' if target.read_text(encoding='utf-8-sig')
                             == path.read_text(encoding='utf-8') else 'DIFFERENT')
                except (OSError, UnicodeError):
                    state = 'INSPECT'
            yield state, rel.as_posix()


def compare_shared(project):
    """Compare local copies against the selected distribution without importing game code."""
    rel = Path("workflow/upstream.json")
    if inspect_path(project, rel) is not None:
        raise ValueError("Missing or unsafe workflow/upstream.json")
    data = json.loads((project / rel).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or not isinstance(data.get("shared"), dict):
        raise ValueError("Missing shared module mapping")
    shared = data["shared"]
    actual = review_policy.shared_state(project, shared.get("paths"))
    recorded = shared.get("sha256", {})
    if not isinstance(recorded, dict):
        raise ValueError("Invalid shared module digests")
    ok = True
    for name in review_policy.MODULES:
        ref = review_policy.source_digest(ROOT / "game-dev/scripts" / name)
        equal = actual[name] == ref == recorded.get(name)
        print("MATCH" if equal else "DIFFERENT", name)
        ok &= equal
    if set(recorded) != set(actual):
        ok = False
    adopted = data.get("adopted")
    version = adopted.get("version") if isinstance(adopted, dict) else data.get("version")
    same = version == VERSION
    print("MATCH" if same else "DIFFERENT", "workflow version")
    print("Shared modules only. Check local adapters and run both test suites separately.")
    return ok and same


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('--shared', action='store_true', help='Fail on a changed shared module or release version')
    args = parser.parse_args()
    print('Reference release', VERSION)
    try:
        project = checked_root(args.game)
        if args.shared:
            raise SystemExit(0 if compare_shared(project) else 1)
        for message in preflight(project):
            print(message)
        for state, path in compare(project):
            print(f'{state:<12} {path}')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    print('No changes applied. Inspect differences with MIGRATION.md.')


if __name__ == '__main__':
    main()
