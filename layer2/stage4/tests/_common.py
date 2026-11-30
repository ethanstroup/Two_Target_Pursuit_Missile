"""
_common.py -- Layer 2, Stage 4 tests.  Import paths and the result recorder shared by the test scripts.

Each test script records its scored checks (id, what, value, bound, pass) and its report-only
numbers, prints them, and writes tests/results/<test>.json, which run_tests.py turns into RESULTS.md.
"""

import json
import os
import platform
import sys
import time

TESTS = os.path.dirname(os.path.abspath(__file__))
STAGE4 = os.path.dirname(TESTS)
ROOT = os.path.normpath(os.path.join(STAGE4, '..', '..'))
# AE8900_STAGE4_RESULTS moves the logs, JSON records and RESULTS.md out of the repo (PACE jobs use it,
# so a run there leaves the clone clean for git pull).
RESULTS = os.environ.get('AE8900_STAGE4_RESULTS', os.path.join(TESTS, 'results'))

for p in (os.path.join(ROOT, 'layer1', 'common'), os.path.join(ROOT, 'layer1', 'M5'), STAGE4):
    if p not in sys.path:
        sys.path.insert(0, p)


def versions():
    out = dict(python=platform.python_version(), platform=platform.platform())
    for mod in ('numpy', 'numba', 'jax', 'jaxlib', 'hj_reachability'):
        try:
            m = __import__(mod)
            out[mod] = getattr(m, '__version__', '?')
        except Exception:                                  # noqa: BLE001  (record what is missing)
            out[mod] = 'not installed'
    return out


class Recorder:
    def __init__(self, test, title):
        self.test, self.title = test, title
        self.checks, self.report_items = [], []
        self.t0 = time.time()
        print('=' * 96)
        print('%s  %s' % (test, title))
        print('=' * 96)

    def check(self, cid, what, value, bound, passed, note=''):
        passed = bool(passed)
        self.checks.append(dict(id=cid, what=what, value=_plain(value), bound=bound, passed=passed, note=note))
        print('  %-4s %-7s %s  |  %s  (bound %s)%s' % ('PASS' if passed else 'FAIL', cid, what,
                                                      _fmt(value), bound, ('  ' + note) if note else ''))

    def report(self, key, value):
        self.report_items.append(dict(key=key, value=_plain(value)))
        print('       report  %s: %s' % (key, _fmt(value)))

    def finish(self, passed=None):
        ok = all(c['passed'] for c in self.checks) if passed is None else bool(passed)
        os.makedirs(RESULTS, exist_ok=True)
        rec = dict(test=self.test, title=self.title, passed=ok, checks=self.checks, report=self.report_items,
                   wall_s=time.time() - self.t0, versions=versions(),
                   finished=time.strftime('%Y-%m-%d %H:%M:%S'))
        with open(os.path.join(RESULTS, '%s.json' % self.test), 'w') as f:
            json.dump(rec, f, indent=1)
        print('-' * 96)
        print('%s %s   (%.0f s)' % (self.test, 'PASS' if ok else 'FAIL', rec['wall_s']))
        return 0 if ok else 1


def ratio(err, scale):
    """err / scale elementwise; where scale == 0 the ratio is 0 if err == 0, else inf.  Never NaN."""
    import numpy as np
    err = np.abs(np.asarray(err, dtype=np.float64))
    scale = np.asarray(scale, dtype=np.float64)
    out = np.where(scale > 0, err / np.where(scale > 0, scale, 1.0), np.where(err == 0, 0.0, np.inf))
    return np.where(np.isnan(out), np.inf, out)


def worst(*values):
    """Largest of the values (scalars or arrays); inf if any is NaN, so a NaN can never pass a bound."""
    import numpy as np
    best = 0.0
    for v in values:
        a = np.asarray(v, dtype=np.float64)
        if a.size == 0:
            continue
        if np.isnan(a).any():
            return float('inf')
        best = max(best, float(a.max()))
    return best


def _plain(v):
    try:
        import numpy as np
        if isinstance(v, np.generic):
            return v.item()
        if isinstance(v, np.ndarray):
            return v.tolist()
    except Exception:                                      # noqa: BLE001
        pass
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    return v


def _fmt(v):
    if isinstance(v, float):
        return '%.3e' % v
    return str(v)


# ---------------------------------------------------------------------------
# Symmetry images of a full-layout 6D array (Part 2 tests K2, K3)
# ---------------------------------------------------------------------------

def rf_image(V):
    """W with W[x] = V[Rf x]: all four angle indices k -> (n - k) mod n (indexmaps.rf_angle)."""
    import numpy as np
    n = V.shape[1]
    idx = (n - np.arange(n)) % n
    W = np.take(V, idx, axis=1)
    W = np.take(W, idx, axis=2)
    W = np.take(W, idx, axis=4)
    return np.take(W, idx, axis=5)


def p_image(V):
    """W with W[x] = V[P x]: the two pairs exchanged (a view)."""
    return V.transpose(3, 4, 5, 0, 1, 2)


def max_abs_diff(A, B):
    """max |A - B| as a float, computed in the arrays' dtype (0 exactly when equal); inf on NaN."""
    import numpy as np
    return worst(float(np.max(np.abs(A - B))))


def make_grid(name):
    """A preset name (G20 ...) or 'n_Rxn_phi' (e.g. '7x10', for harness checks only)."""
    import grid6d as G6
    if 'x' in name and not name.startswith('G'):
        a, b = name.split('x')
        return G6.make((int(a), int(b)))
    return G6.make(name)
