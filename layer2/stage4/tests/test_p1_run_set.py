"""
test_p1_run_set.py -- Layer 2, Stage 4, test P1: run_set.py end to end (tests/CRITERIA.md, Part 4).

Float64, half domain, set {a,b,c,e}, grid 7x10 on the CPU (each run_set.py call in its own process,
output in a temporary folder), and grid 3x8 through the GPU path in Numba's CUDA simulator.  Needs the
M5 continuation field (AE8900_M5_OUT).  About 17 min on 2 cores, 10 of them the simulator (P1.8).
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import io6d
import march as MA
import rk3
import targets as TG

RUN_SET = os.path.join(C.STAGE4, 'run_set.py')
SET, GRID, GRID_SIM = 'abce', '7x10', '3x8'
STEM = '%s_%s_half' % (SET, GRID)
BASE = ['--set', SET, '--domain', 'half', '--dtype', 'float64']


def call(args, env_extra=None):
    env = dict(os.environ, PYTHONIOENCODING='utf-8', **(env_extra or {}))
    t0 = time.time()
    p = subprocess.run([sys.executable, '-u', RUN_SET] + args, cwd=C.STAGE4, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=env)
    return p.returncode, p.stdout + p.stderr, time.time() - t0


def state(d):
    """{name: (size, mtime_ns)} of every file in a folder."""
    out = {}
    for name in sorted(os.listdir(d)):
        st = os.stat(os.path.join(d, name))
        out[name] = (st.st_size, st.st_mtime_ns)
    return out


def snap(d, tau, stem=STEM):
    return os.path.join(d, 'V_%s_tau%s.npy' % (stem, MA.tau_tag(tau)))


def bitwise(a, b):
    a, b = np.ascontiguousarray(a), np.ascontiguousarray(b)
    return a.shape == b.shape and a.dtype == b.dtype and np.array_equal(a.view(np.uint64), b.view(np.uint64))


def expected_steps(g, tau):
    dt, n, t = G6.dt(g), 0, 0.0
    while t < tau - 1e-12:
        nxt = min(t + CFG.MARCH_INTERVAL, tau)
        n += len(MA.interval_substeps(t, nxt, dt, dtype=g.dtype))
        t = nxt
    return n


def quiet(*_):
    pass


def numpy_increase(cur, prev, eps=1e-11):
    d = cur - prev
    nan = int(np.isnan(d).sum())
    mx = float('nan') if nan else float(np.max(d))
    return mx, int(np.sum(d > 0)), int(np.sum(d > eps)), nan


def same_number(a, b):
    return (a == b) or (a != a and b != b)


def main():
    rec = C.Recorder('P1', 'run_set.py end to end (%s CPU, %s in the CUDA simulator)' % (GRID, GRID_SIM))
    tmp = tempfile.mkdtemp(prefix='p1_')
    try:
        return _main(rec, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _main(rec, tmp):
    g = G6.make((7, 10), dtype=np.float64)
    role = CFG.SETS[SET][2]

    # ---- P1.1 fresh run -------------------------------------------------------------------------
    d1 = os.path.join(tmp, 'p11')
    cmd1 = BASE + ['--grid', GRID, '--device', 'cpu', '--tau', '1', '--snap-taus', '0.5', '--out', d1]
    code, out, wall = call(cmd1 + ['--restart', 'none'])
    rec.report('P1.1 run_set wall', '%.0f s' % wall)
    files = sorted(os.listdir(d1))
    snaps = sorted(f for f in files if f.startswith('V_') and f.endswith('.npy'))
    ckpts = [f for f in files if f.startswith('ckpt_')]
    want = ['V_%s_tau0.50.npy' % STEM, 'V_%s_tau1.00.npy' % STEM]
    side_ok, notes = True, []
    for tau in (0.5, 1.0):
        try:
            s = io6d.sidecar(snap(d1, tau))
            ok = (s['kind'] == 'snapshot' and s['set'] == SET and s['layout'] == 'half' and s['dtype'] == 'float64'
                  and abs(s['tau'] - tau) < 1e-12 and s['steps'] == expected_steps(g, tau))
            notes.append('tau %g steps %s (expected %d)' % (tau, s['steps'], expected_steps(g, tau)))
        except Exception as e:                             # noqa: BLE001
            ok = False
            notes.append('tau %g: %s' % (tau, e))
        side_ok &= ok
    try:
        r1 = json.load(open(os.path.join(d1, 'run_%s.json' % STEM)))
        rec_ok = r1['complete'] is True and r1['tau_end'] == 1.0 and len(r1['history']) == 4
    except Exception as e:                                 # noqa: BLE001
        r1, rec_ok = None, False
        notes.append('record: %s' % e)
    ok11 = code == 0 and snaps == want and not ckpts and side_ok and rec_ok
    rec.check('P1.1', 'fresh run: exit 0, snapshots at 0.5 and 1 only, no checkpoint, sidecars, run record',
              'ok' if ok11 else 'differs', 'exact', ok11,
              'exit %d; snapshots %s; checkpoints %d; %s' % (code, snaps, len(ckpts), '; '.join(notes)))
    if code != 0:
        print(out)

    # ---- direct march (reference for P1.2 and P1.7) ----------------------------------------------
    field = TG.load_field()
    V0, OB = TG.set_arrays(SET, g, 'half', field=field)
    be = rk3.CPUBackend(g, 'half', role, V0, OB)
    seen = {}

    def on_interval(tau, m):
        seen[round(tau, 6)] = m.be.get_V().copy()

    MA.March(be, SET, GRID, snap_taus=(), checkpoint_s=0, log_every=0, write=False, log=quiet,
             on_interval=on_interval).run(1.0)
    del be

    # ---- P1.2 -------------------------------------------------------------------------------------
    ok12, notes = True, []
    for tau in (0.5, 1.0):
        try:
            A, _ = io6d.load(snap(d1, tau))
            same = bitwise(A, seen[tau])
            notes.append('tau %g: %s (max |diff| %.3e)' % (tau, same, C.max_abs_diff(A, seen[tau])))
        except Exception as e:                             # noqa: BLE001
            same = False
            notes.append('tau %g: %s' % (tau, e))
        ok12 &= same
    rec.check('P1.2', 'snapshots at 0.5 and 1 == the direct march', 'bitwise' if ok12 else 'differs', 'bitwise', ok12,
              '; '.join(notes))
    V1_ref = seen.get(1.0)
    steps1 = expected_steps(g, 1.0)

    # ---- P1.7 monitor ---------------------------------------------------------------------------
    ok17, notes, worst_inc = True, [], 0.0
    prev = V0
    for k, tau in enumerate((0.25, 0.5, 0.75, 1.0)):
        ref = numpy_increase(seen[tau], prev)
        prev = seen[tau]
        try:
            h = [x for x in r1['history'] if abs(x['tau'] - tau) < 1e-12][0]
            got = (h['max_increase'], h['n_increase_pos'], h['n_increase_gt_eps'], h['n_increase_nan'])
        except Exception as e:                             # noqa: BLE001
            got = ('missing: %s' % e,) * 4
        same = all(same_number(x, y) for x, y in zip(got, ref))
        ok17 &= same
        worst_inc = C.worst(worst_inc, ref[0])
        notes.append('tau %g: record %s, numpy %s' % (tau, got, ref))
    rec.check('P1.7', 'monitor (max increase, counts > 0, > 1e-11, NaN) == numpy recomputation, 4 interval ends',
              'equal' if ok17 else 'differs', 'exact', ok17, '; '.join(notes))
    rec.report('P1.7 largest increase over an interval (7x10, float64)', worst_inc)

    # ---- P1.5 rerun in the finished folder ------------------------------------------------------
    before = state(d1)
    code, out, _ = call(cmd1 + ['--restart', 'auto'])
    after = state(d1)
    ok15 = code == 0 and before == after
    rec.check('P1.5', 'rerun in the finished folder: exit 0, no file added, removed or changed',
              'unchanged' if ok15 else 'changed', 'exact', ok15, 'exit %d; %s' % (code, out.strip().splitlines()[-1:]))

    # ---- P1.4 restart from a snapshot ---------------------------------------------------------------
    d4 = os.path.join(tmp, 'p14')
    os.makedirs(d4)
    for p in (snap(d1, 0.5), io6d.sidecar_path(snap(d1, 0.5))):
        shutil.copy2(p, d4)
    code, out, _ = call(BASE + ['--grid', GRID, '--device', 'cpu', '--tau', '1', '--snap-taus', '0.5', '--out', d4,
                                '--restart', 'auto'])
    logtxt = open(os.path.join(d4, 'run_%s.log' % STEM)).read() if os.path.exists(
        os.path.join(d4, 'run_%s.log' % STEM)) else ''
    picked = ('restart from %s' % snap(d4, 0.5)) in logtxt and 'resumed from snapshot' in logtxt
    try:
        A, s = io6d.load(snap(d4, 1.0))
        same = bitwise(A, V1_ref) and s['steps'] == steps1
        note = 'steps %s (expected %d)' % (s['steps'], steps1)
    except Exception as e:                                 # noqa: BLE001
        same, note = False, str(e)
    ok14 = code == 0 and picked and same
    rec.check('P1.4', 'restart auto from the tau = 0.5 snapshot: picks it; tau = 1 == P1.1, same steps',
              'bitwise' if ok14 else 'differs', 'bitwise', ok14, 'exit %d; picked %s; %s' % (code, picked, note))

    # ---- P1.3 restart from a checkpoint inside an interval -------------------------------------------
    d3a, d3b = os.path.join(tmp, 'p13a'), os.path.join(tmp, 'p13b')
    code_a, out_a, _ = call(BASE + ['--grid', GRID, '--device', 'cpu', '--tau', '0.5', '--snap-taus', '', '--out', d3a,
                                    '--restart', 'none', '--checkpoint-min', '1e-9', '--keep', '0',
                                    '--keep-checkpoints'])
    inside = []
    for p in sorted(glob.glob(os.path.join(d3a, 'ckpt_%s_s*.npy' % STEM))):
        s = io6d.sidecar(p)
        if -0.5 < s['t'] < -0.25:
            inside.append((s['steps'], p))
    note = 'first run exit %d; %d checkpoints strictly inside (0.25, 0.5)' % (code_a, len(inside))
    ok13 = False
    if inside:
        steps_c, pc = sorted(inside)[len(inside) // 2]
        os.makedirs(d3b)
        for p in (pc, io6d.sidecar_path(pc)):
            shutil.copy2(p, d3b)
        code, out, _ = call(BASE + ['--grid', GRID, '--device', 'cpu', '--tau', '1', '--snap-taus', '0.5',
                                    '--out', d3b, '--restart', os.path.join(d3b, os.path.basename(pc))])
        try:
            A, s = io6d.load(snap(d3b, 1.0))
            ok13 = code == 0 and bitwise(A, V1_ref) and s['steps'] == steps1
            note += '; resumed at step %d; exit %d; steps %s (expected %d)' % (steps_c, code, s['steps'], steps1)
        except Exception as e:                             # noqa: BLE001
            note += '; resumed at step %d; exit %d; %s' % (steps_c, code, e)
    rec.check('P1.3', 'restart from a checkpoint inside (0.25, 0.5): tau = 1 == P1.1, same steps',
              'bitwise' if ok13 else 'differs', 'bitwise', ok13, note)

    # ---- P1.6 NaN stop ------------------------------------------------------------------------------
    import run_set as RS
    d6 = os.path.join(tmp, 'p16')
    gh = g.n_ghost

    def plant(be):
        orig, count = be.refresh, [0]

        def refresh():
            orig()
            count[0] += 1
            if count[0] == 5:
                be.V[gh, 1, 1, gh, 1, 1] = np.nan
        be.refresh = refresh

    cmd6 = BASE + ['--grid', GRID, '--device', 'cpu', '--tau', '1', '--snap-taus', '0.5', '--out', d6]
    code6 = RS.main(cmd6 + ['--restart', 'none'], _after_build=plant)
    files6 = sorted(os.listdir(d6))
    nan_ck = [f for f in files6 if f.startswith('ckpt_') and f.endswith('.json')
              and json.load(open(os.path.join(d6, f))).get('why') == 'nan']
    snaps6 = [f for f in files6 if f.startswith('V_')]
    try:
        seg_exit = json.load(open(os.path.join(d6, 'run_%s.json' % STEM)))['segments'][-1].get('exit')
    except Exception as e:                                 # noqa: BLE001
        seg_exit = str(e)
    before = state(d6)
    code6b, out6b, _ = call(cmd6 + ['--restart', 'auto'])
    after = state(d6)
    ok16 = code6 == 2 and len(nan_ck) == 1 and not snaps6 and seg_exit == 'nan' and code6b == 2 and before == after
    rec.check('P1.6', 'NaN planted after substep 5: returns 2, a why=nan checkpoint, no snapshot, segment exit nan; '
              'a second run refuses (exit 2) and changes nothing', 'ok' if ok16 else 'differs', 'exact', ok16,
              'return %s; nan checkpoints %s; snapshots %s; segment exit %s; second run exit %d, folder unchanged %s'
              % (code6, nan_ck, snaps6, seg_exit, code6b, before == after))

    # ---- P1.8 GPU path in the CUDA simulator ------------------------------------------------------------
    d8g, d8c = os.path.join(tmp, 'p18gpu'), os.path.join(tmp, 'p18cpu')
    stem8 = '%s_%s_half' % (SET, GRID_SIM)
    common8 = BASE + ['--grid', GRID_SIM, '--tau', '0.25', '--snap-taus', '', '--restart', 'none']
    code_g, out_g, wall_g = call(common8 + ['--device', 'gpu', '--out', d8g], {'NUMBA_ENABLE_CUDASIM': '1'})
    code_c, out_c, wall_c = call(common8 + ['--device', 'cpu', '--out', d8c])
    try:
        Ag, sg = io6d.load(snap(d8g, 0.25, stem8))
        Ac, sc = io6d.load(snap(d8c, 0.25, stem8))
        same = bitwise(Ag, Ac) and sg['steps'] == sc['steps'] and sg['device'] == 'cuda'
        note = 'device %s, steps %s / %s, max |diff| %.3e' % (sg['device'], sg['steps'], sc['steps'],
                                                             C.max_abs_diff(Ag, Ac))
    except Exception as e:                                 # noqa: BLE001
        same, note = False, str(e)
    ok18 = code_g == 0 and code_c == 0 and same
    rec.check('P1.8', 'GPU path in the CUDA simulator (3x8, tau 0.25) == the same run on the CPU',
              'bitwise' if ok18 else 'differs', 'bitwise', ok18,
              'exit gpu %d, cpu %d; %s; wall gpu %.0f s, cpu %.0f s' % (code_g, code_c, note, wall_g, wall_c))
    if code_g:
        print(out_g[-3000:])
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
