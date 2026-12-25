#!/usr/bin/env python3
"""Run the host-side test suite.

Usage: python3 tests/run_all.py [all|host|installer|c64avc ...]

Tests are run from the repository root with the current Python interpreter.
A test passes when it exits 0 without printing a SKIP line; a test that exits
nonzero is reported as a failure. Optional prerequisites (mbed TLS sources,
cryptography, DSP images, HmiMain ELFs) make a test print SKIP and exit 0.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CATEGORIES = {
    'host': sorted((ROOT / 'tests' / 'host').glob('test_*.py')),
    'installer': sorted((ROOT / 'tests' / 'installer').glob('test_*.py')),
    'c64avc': sorted((ROOT / 'tests' / 'c64avc_host').glob('test_*.py')),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('categories', nargs='*', default=['all'],
                    help='all, host, installer or c64avc (default: all)')
    args = ap.parse_args()

    selected = []
    for name in args.categories:
        if name == 'all':
            for key in ('host', 'installer', 'c64avc'):
                selected.extend((key, p) for p in CATEGORIES[key])
        elif name in CATEGORIES:
            selected.extend((name, p) for p in CATEGORIES[name])
        else:
            ap.error(f'unknown category {name!r} (use all, host, installer, c64avc)')

    # Avoid duplicates if a category is named twice.
    seen = set()
    tests = []
    for category, path in selected:
        if path not in seen:
            seen.add(path)
            tests.append((category, path))

    passed = skipped = failed = 0
    for category, path in tests:
        rel = path.relative_to(ROOT).as_posix()
        try:
            result = subprocess.run([sys.executable, str(path)], cwd=str(ROOT),
                                    capture_output=True, text=True, timeout=300)
            output = (result.stdout or '') + (result.stderr or '')
            rc = result.returncode
        except subprocess.TimeoutExpired as e:
            output = (e.stdout or '') + (e.stderr or '') if isinstance(e.stdout, str) else ''
            output += '\nTIMEOUT after 300 s'
            rc = 124
        except OSError as e:
            output = f'cannot run test: {e}'
            rc = 127

        skip_line = next((line.strip() for line in output.splitlines()
                          if line.strip().startswith('SKIP')), None)
        if rc == 0 and skip_line:
            skipped += 1
            label = 'SKIP'
            detail = skip_line
        elif rc == 0:
            passed += 1
            label = 'PASS'
            detail = ''
        else:
            failed += 1
            label = 'FAIL'
            detail = f'exit {rc}'

        print(f'[{label}] {category}/{path.name}' + (f': {detail}' if detail else ''), flush=True)
        if label == 'FAIL' and output.strip():
            for line in output.rstrip().splitlines():
                print(f'    {line}', flush=True)

    print(f'\n{passed} passed, {skipped} skipped, {failed} failed '
          f'({len(tests)} tests)', flush=True)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
