"""Compare a game with this release using a disposable reference workspace."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()


def compare(project):
    project = project.expanduser().resolve(strict=True)
    if not project.is_dir() or project in (ROOT, ROOT / "game-dev"):
        raise ValueError('Choose the root of an existing game.')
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
                rel.as_posix() == 'AGENTS.md' or rel.parts[0] in ('tools', '.codex')
                or rel.parts[0] == 'workflow' and rel.suffix == '.md'
            ):
                continue
            target = project / rel
            if any((project / Path(*rel.parts[:n])).is_symlink()
                   for n in range(1, len(rel.parts)+1)):
                state = 'SKIP_LINK'
            elif project not in target.resolve().parents:
                state = 'SKIP_LINK'
            elif not target.exists():
                state = 'MISSING'
            elif not target.is_file() or target.stat().st_size > 2_000_000:
                state = 'INSPECT'
            else:
                try:
                    state = ('MATCH' if target.read_text(encoding='utf-8-sig')
                             == path.read_text(encoding='utf-8') else 'DIFFERENT')
                except (OSError, UnicodeError):
                    state = 'INSPECT'
            yield state, rel.as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    args = parser.parse_args()
    print('Reference release', VERSION)
    try:
        for state, path in compare(args.game):
            print(f'{state:<12} {path}')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    print('No changes applied. Inspect differences with MIGRATION.md.')


if __name__ == '__main__':
    main()
