"""
check_snapread.py -- Layer 2, Stage 4.  A cross-check of snapread.py, not a registered test: what it
reads must equal np.load's array bitwise.

    python tests/check_snapread.py
        synthetic .npy files (float32 and float64, header versions 1 and 2, a stand-in grid's half
        shape): every row, gathers in any order with repeats and in several index sets at once, the
        read loop with a tiny chunk size, and the refusals (truncated file, Fortran order, an index
        out of range)
    python tests/check_snapread.py <snapshot.npy> [n_rows]
        one real snapshot (on PACE): n_rows R_1 rows (default 2) read sequentially and another n_rows
        through np.load(mmap_mode='r') the way certify6d.py used to read them, each timed on rows the
        other has not touched; then all of them compared bitwise, both ways
"""

import os
import sys
import tempfile
import time

import _common as C                                       # sets the import paths
import numpy as np

import snapread as SR


def same(a, b):
    """Bitwise equality (NaN payloads included)."""
    a, b = np.asarray(a), np.asarray(b)
    return a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()


def synthetic(folder):
    ok = True
    rng = np.random.default_rng(1205)
    shape = (12, 8, 14, 12, 14, 14)                        # 9x14's half layout
    for dtype in (np.float64, np.float32):
        A = rng.normal(size=shape).astype(dtype)
        A.reshape(-1)[::997] = np.nan
        for version in ((1, 0), (2, 0)):
            p = os.path.join(folder, 'A_%s_v%d.npy' % (np.dtype(dtype).name, version[0]))
            with open(p, 'wb') as f:
                np.lib.format.write_array(f, A, version=version)
            S = SR.Snapshot(p)
            rows = all(same(S.row(a), A[a]) for a in range(shape[0]))
            flat = rng.integers(0, A.size, 50000)
            flat[:7] = [0, A.size - 1, 5, 5, 5, S.row_size, S.row_size - 1]
            g1 = same(S.gather(flat), A.reshape(-1)[flat])
            g2 = same(SR.gather(A, flat), A.reshape(-1)[flat])
            g3 = same(S.gather(np.array([], np.int64)), np.array([], dtype))
            one_row = flat[(flat // S.row_size) == 4]
            g4 = same(S.gather(one_row), A.reshape(-1)[one_row])
            mm = np.load(p, mmap_mode='r')
            g5 = all(same(SR.read_row(S, a), np.asarray(mm[a])) for a in (0, 6, shape[0] - 1))
            print('  %s v%d: rows %s, gather %s, in memory %s, empty %s, one row %s, == mmap %s, read %.1f MB'
                  % (np.dtype(dtype).name, version[0], rows, g1, g2, g3, g4, g5, S.read_bytes / 1e6))
            ok &= rows and g1 and g2 and g3 and g4 and g5
    # the read loop with a chunk far smaller than a row
    chunk, SR.CHUNK = SR.CHUNK, 4096 + 8
    try:
        S = SR.Snapshot(p)
        small = all(same(S.row(a), A[a]) for a in range(shape[0])) and same(S.gather(flat), A.reshape(-1)[flat])
    finally:
        SR.CHUNK = chunk
    print('  chunked reads (%d B per call): %s' % (4096 + 8, small))
    ok &= small
    # refusals
    refused = []
    t = os.path.join(folder, 'trunc.npy')
    with open(p, 'rb') as f, open(t, 'wb') as g:
        g.write(f.read()[:-8])
    for what, fn in (('truncated file', lambda: SR.Snapshot(t)),
                     ('Fortran order', lambda: (np.save(os.path.join(folder, 'F.npy'), np.asfortranarray(A)),
                                                SR.Snapshot(os.path.join(folder, 'F.npy')))),
                     ('index out of range', lambda: SR.Snapshot(p).gather([A.size])),
                     ('negative index', lambda: SR.Snapshot(p).gather([-1])),
                     ('row out of range', lambda: SR.Snapshot(p).row(shape[0]))):
        try:
            fn()
            refused.append('%s NOT refused' % what)
        except (ValueError, IndexError, EOFError):
            refused.append('%s refused' % what)
    print('  ' + '; '.join(refused))
    ok &= all(r.endswith(' refused') and 'NOT' not in r for r in refused)
    return ok


def real(path, n_rows):
    S = SR.Snapshot(path)
    real_rows = np.arange(3, S.shape[3])                   # certify6d's union: every real R_2 row
    n_rows = min(n_rows, S.shape[0] // 2)
    seq_rows = list(range(S.shape[0] - n_rows, S.shape[0]))   # the last rows, sequentially
    mm_rows = list(range(3, 3 + n_rows))                      # the first real rows, memory-mapped
    print('%s: shape %s %s, %.1f MB per row' % (path, S.shape, S.dtype, S.row_size * S.dtype.itemsize / 1e6))
    t0 = time.time()
    seq = {a: S.row(a) for a in seq_rows}
    t_seq = time.time() - t0
    mm = np.load(path, mmap_mode='r')
    t0 = time.time()
    old = {a: np.asarray(mm[a][:, :, real_rows], np.float64) for a in mm_rows}
    t_mm = time.time() - t0
    gb = n_rows * S.row_size * S.dtype.itemsize / 1e9
    print('  sequential: %d rows, %.3f GB in %.2f s, %.0f MB/s' % (n_rows, gb, t_seq, 1e3 * gb / max(t_seq, 1e-9)))
    print('  memory-mapped as certify6d read them: %d rows in %.2f s, %.0f MB/s' % (n_rows, t_mm, 1e3 * gb / max(t_mm, 1e-9)))
    ok = all(same(seq[a], np.asarray(mm[a])) for a in seq_rows)
    ok &= all(same(np.asarray(S.row(a)[:, :, real_rows], np.float64), old[a]) for a in mm_rows)
    flat = np.random.default_rng(5).integers(0, S.size, 2000)
    ok &= same(S.gather(flat), np.asarray(mm.reshape(-1)[flat]))
    print('  bitwise equal to np.load(mmap_mode=r): %s' % ok)
    return ok


def main():
    print(C.versions())
    if len(sys.argv) > 1:
        ok = real(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2)
    else:
        with tempfile.TemporaryDirectory(prefix='snapread_') as d:
            ok = synthetic(d)
    print('check_snapread: %s' % ('all equal' if ok else 'DIFFERS'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
