"""
organize_laptop_data.py -- one-time tidy (2026-12-07) of the Stage 4 files copied from PACE by hand, into
the layout that pull_from_pace.py keeps from now on (all under layer2/stage4/):

    data/            PACE's $WORK (~/scratch/ae8900_layer2_stage4/): post/, sims/, accept/, bench/,
                     <grid>/<set>/ run records, certify_<grid>.json, tests_<kind>_<job>/ test records
    pace/logs/       the SLURM logs only, flat as on PACE
    tests/results/   tests run off PACE (the workspace_<date>/ records)

    python layer2/stage4/pace/organize_laptop_data.py            show the plan, change nothing
    python layer2/stage4/pace/organize_laptop_data.py --apply    do it

Nothing is deleted.  A second copy of something (the same bytes under another name or folder) goes to
_to_delete/ under layer2/stage4/, keeping its path, for you to look at and delete.  Two copies that differ
are left where they are and listed.  The tau = 6 run records of the sets later run to tau = 12 (ab and ac,
from pace/logs/G42/) are kept beside the tau = 12 records as run_<set>_G42_half.tau6.json and .log.
"""
import argparse
import filecmp
import re
import shutil
import sys
from pathlib import Path

STAGE4 = Path(__file__).resolve().parents[1]
RUN_RECORD = re.compile(r'run_([a-e]+)_(G\d+)_half\.(json|log)$')
GRID_DIR = re.compile(r'(G\d+)(_tau\d+)?$')
PACE_TESTS = re.compile(r'tests_[A-Za-z0-9_]+_\d{6,}$')      # $WORK/tests_<kind>_<job id>/


def files(d):
    return sorted(p for p in d.iterdir() if p.is_file())


def dirs(d):
    return sorted(p for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def proposed(root):
    """(source, destination) pairs in order of preference: for two sources of one destination, the first
    is moved and the second checked as a duplicate."""
    logs, res, data = root / 'pace' / 'logs', root / 'tests' / 'results', root / 'data'
    out, later = [], set()
    grid_dirs = sorted(dirs(logs), key=lambda d: (GRID_DIR.match(d.name) is None, '_tau' not in d.name, d.name))
    for d in grid_dirs:                                    # G42_tau12 before G42: its records are the current ones
        name = d.name
        if name in ('post', 'sims', 'bench', 'accept'):
            out += [(f, data / name / f.name) for f in files(d)]
        elif PACE_TESTS.match(name) or name.startswith('tests_'):
            out.append((d, data / name))
        elif GRID_DIR.match(name):
            grid, is_later = GRID_DIR.match(name).group(1), GRID_DIR.match(name).group(2) is not None
            for f in files(d):
                m = RUN_RECORD.match(f.name)
                if f.suffix == '.out':
                    out.append((f, logs / f.name))
                elif m:
                    dst = data / grid / m.group(1) / f.name
                    if is_later:
                        later.add(dst)
                    elif dst in later:
                        dst = dst.with_name('%s.tau6.%s' % (f.name[:-len(m.group(3)) - 1], m.group(3)))
                    out.append((f, dst))
    for d in dirs(res):
        name = d.name
        if name == 'accept':
            out += [(f, data / 'accept' / f.name) for f in files(d)]
        elif name == 'certify':
            out += [(f, data / f.name) for f in files(d) if f.name.startswith('certify_')]
            out += [(t, data / t.name) for t in dirs(d) if PACE_TESTS.match(t.name)]
        elif PACE_TESTS.match(name) or name.startswith('tests_k5'):     # K5 ran on PACE, into $WORK/tests_k5*
            out.append((d, data / name))
        elif name.startswith('pace_bench_'):
            out += [(f, logs / f.name if f.suffix == '.out' else data / 'bench' / f.name) for f in files(d)]
        elif name.startswith('pace_g1_'):
            out.append((d, data / ('tests_g1_' + name[len('pace_g1_'):])))
    return out


def same(a, b):
    """Same bytes: two files, or two folders with the same files."""
    if a.is_file() and b.is_file():
        return filecmp.cmp(a, b, shallow=False)
    if a.is_dir() and b.is_dir():
        fa = sorted(p.relative_to(a) for p in a.rglob('*') if p.is_file())
        fb = sorted(p.relative_to(b) for p in b.rglob('*') if p.is_file())
        return fa == fb and all(filecmp.cmp(a / r, b / r, shallow=False) for r in fa)
    return False


def plan(root):
    """Lists of (src, dst) moves, (src, dst in _to_delete, kept copy) duplicates, (src, other) conflicts."""
    moves, dups, conflicts, taken = [], [], [], {}
    for src, dst in proposed(root):
        if src == dst:
            continue
        other = taken.get(dst, dst if dst.exists() else None)
        if other is None:
            moves.append((src, dst))
            taken[dst] = src
        elif same(src, other):
            dups.append((src, root / '_to_delete' / src.relative_to(root), other))
        else:
            conflicts.append((src, other))
    return moves, dups, conflicts


def rel(p, root):
    return str(p.relative_to(root)).replace('\\', '/') + ('/' if p.is_dir() else '')


def show(moves, dups, conflicts, root):
    print('Moves (%d):' % len(moves))
    for s, d in moves:
        print('  %-62s -> %s' % (rel(s, root), str(d.relative_to(root)).replace('\\', '/') + ('/' if s.is_dir() else '')))
    print('Second copies to _to_delete/ (%d), same bytes as the copy kept:' % len(dups))
    for s, d, k in dups:
        print('  %-62s  (kept: %s)' % (rel(s, root), rel(k, root)))
    print('Different copies left in place (%d):' % len(conflicts))
    for s, o in conflicts:
        print('  %-62s  differs from %s' % (rel(s, root), rel(o, root)))


def apply(moves, dups, root):
    for s, d in moves + [(s, d) for s, d, _ in dups]:
        if d.exists():
            raise SystemExit('stopped: %s already exists' % d)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
    keep = {root / 'pace' / 'logs', root / 'tests' / 'results'}
    for s, _ in moves + [(s, d) for s, d, _ in dups]:     # remove folders the moves emptied
        p = s.parent
        while p not in keep and p.is_dir() and not any(p.iterdir()) and keep & set(p.parents):
            p.rmdir()
            p = p.parent


def main(argv=None, root=STAGE4):
    ap = argparse.ArgumentParser(description='One-time tidy of the Stage 4 files copied from PACE.')
    ap.add_argument('--apply', action='store_true', help='do the moves (without it, only show them)')
    a = ap.parse_args(argv)
    moves, dups, conflicts = plan(root)
    show(moves, dups, conflicts, root)
    if not a.apply:
        print('\nNothing changed.  Run again with --apply to do it.')
        return 0
    apply(moves, dups, root)
    print('\nDone.  Look through layer2/stage4/_to_delete/ and delete it when satisfied.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
