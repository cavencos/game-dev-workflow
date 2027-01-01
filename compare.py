"""Compare an existing game, an installed game-dev package, or both with this release."""
import argparse
import hashlib
import re
import json
from pathlib import Path
import stat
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


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0)
                                             & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def skill_files(root):
    """Enumerate regular files only. Reject links even when disguised as cache files."""
    files = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            if linked(path):
                raise ValueError('Unsafe package link')
            if path.is_dir():
                pending.append(path)
                continue
            if not path.is_file():
                raise ValueError('Expected regular package file')
            if path.name in ('.DS_Store', 'Thumbs.db', 'Desktop.ini'):
                continue
            if path.parent.name == '__pycache__' and path.suffix in ('.pyc', '.pyo'):
                continue
            files[path.relative_to(root).as_posix()] = path
    return files


def same_skill_file(source, installed):
    """Only UTF-8 release text can differ by CRLF. Unknown formats stay byte-exact."""
    expected = source.read_bytes()
    if installed.stat().st_size > 2 * len(expected):
        return False
    actual = installed.read_bytes()
    if source.suffix.lower() in {'.md', '.py', '.yaml', '.yml', '.svg', '.html', '.txt', '.json'}:
        if b'\0' not in expected:
            try:
                expected.decode('utf-8')
            except UnicodeDecodeError:
                return actual == expected
            return actual.replace(b'\r\n', b'\n') == expected.replace(b'\r\n', b'\n')
    return actual == expected


def compare_skill(installed, managed_icon=None):
    """Never import target code. Only show package-relative names."""
    print('Installed game-dev package')
    source = ROOT / 'game-dev'
    try:
        installed = installed.expanduser().absolute()
        if any(linked(p) for p in (*reversed(installed.parents), installed, source)):
            raise ValueError('Unsafe package root')
        if installed.samefile(source):
            print('INSPECT      Supply an independent installation, not the release source.')
            return False
        # Check the directory entry without following a linked manifest.
        if not any(path.name == 'SKILL.md' for path in installed.iterdir()):
            print('MISSING      SKILL.md')
            return False
        expected, actual = skill_files(source), skill_files(installed)
        ok = True
        for name in sorted(expected.keys() | actual.keys()):
            if name not in actual:
                state = 'MISSING'
            elif name not in expected:
                state = 'EXTRA'
            elif name == 'assets/icon.svg' and managed_icon:
                # The host may assign an account-specific icon after saving. Require
                # its exact independent digest, never a wildcard for arbitrary assets.
                icon = actual[name]
                verified = (0 < icon.stat().st_size <= 2_000_000 and
                            hashlib.sha256(icon.read_bytes()).hexdigest() == managed_icon)
                state = 'MANAGED' if verified else 'DIFFERENT'
            else:
                state = 'MATCH' if same_skill_file(expected[name], actual[name]) else 'DIFFERENT'
            print(f'{state:<12} {name if name.isprintable() else ascii(name)}')
            ok &= state in ('MATCH', 'MANAGED')
        return ok
    except (OSError, RuntimeError, ValueError):
        print('INSPECT      Missing, unreadable or unsafe skill root or package entry.')
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path, nargs='?')
    parser.add_argument('--shared', action='store_true', help='Fail on a changed shared module or release version')
    parser.add_argument('--skill', type=Path, metavar='PATH', help='Verify every file in an installed game-dev folder')
    parser.add_argument('--managed-icon-sha256', metavar='DIGEST',
                        help='Verify a provider-assigned icon against its independently confirmed SHA-256')
    args = parser.parse_args()
    if args.managed_icon_sha256 is not None and (
            args.skill is None or not re.fullmatch('[a-f0-9]{64}', args.managed_icon_sha256)):
        parser.error('A managed icon requires --skill and its exact lowercase SHA-256.')
    if args.game is None and (args.shared or args.skill is None):
        parser.error('Supply a game directory for project comparisons or use --skill PATH alone.')
    print('Reference release', VERSION)
    ok = args.skill is None or compare_skill(args.skill, args.managed_icon_sha256)
    if args.game is not None:
        try:
            print('Game workflow')
            project = checked_root(args.game)
            if args.shared:
                ok &= compare_shared(project)
            else:
                for message in preflight(project):
                    print(message)
                for state, path in compare(project):
                    print(f'{state:<12} {path}')
        except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError):
            print('INSPECT      Check the game root, workflow metadata and module paths.')
            ok = False
    print('No changes applied. Inspect differences with MIGRATION.md.')
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
