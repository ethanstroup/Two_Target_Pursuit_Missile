"""
run_tests.py -- Layer 2, Stage 4.  Run the pre-registered unit tests, each in its own process, and
write tests/RESULTS.md from their records.  Criteria: tests/CRITERIA.md (fixed before the first run).

Usage, from anywhere:
    python layer2/stage4/tests/run_tests.py            the unit tests U1 U2 U3 U4 U5 (about 2 min)
    python layer2/stage4/tests/run_tests.py K1 K2 K3   the 6D kernel tests (hours on 2 cores; horizon
                                                       from AE8900_K_TAU, see CRITERIA.md)
    python layer2/stage4/tests/run_tests.py C1         the CUDA variant in Numba's CUDA simulator
    python layer2/stage4/tests/run_tests.py G1         the CUDA variant on a GPU (PACE: pace/g1_gpu.sbatch)
    python layer2/stage4/tests/run_tests.py G2         the float64 build on a GPU (PACE: pace/h200_f64.sbatch)
    python layer2/stage4/tests/run_tests.py P1         run_set.py end to end (CPU and the CUDA simulator, ~15 min)
    python layer2/stage4/tests/run_tests.py U6         certify6d.py (CPU, ~2 min)
    python layer2/stage4/tests/run_tests.py L1         lookup6d.py (CPU, ~1 min)
    python layer2/stage4/tests/run_tests.py accept     L1 and the acceptance tests A1-A7, E1-E3 (PACE: pace/accept.sbatch)
    python layer2/stage4/tests/run_tests.py K4         custom kernel vs hj_reachability 6D, G20 float64 (PACE: pace/k4.sbatch)
    python layer2/stage4/tests/run_tests.py U8         sim6d.py on the 9x14 stand-in (CPU, ~1 min)
    python layer2/stage4/tests/run_tests.py G8 C8 O8   the Part 8 simulations, scored from $WORK/sims/
                                                       (PACE: pace/submit_sims.sh)
    python layer2/stage4/tests/run_tests.py K5         stability of the six G30 production runs (reads their
                                                       run records; K5G42 the same on G42)
    python layer2/stage4/tests/run_tests.py all        everything above, in this order
    python layer2/stage4/tests/run_tests.py U2 U3      any subset (RESULTS.md lists every record on disk)

Per-test logs and JSON records go to tests/results/ (not tracked by git).  With AE8900_STAGE4_RESULTS
set, they and RESULTS.md go to that folder instead.
"""

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.environ.get('AE8900_STAGE4_RESULTS', os.path.join(HERE, 'results'))
RESULTS_MD = (os.path.join(RESULTS, 'RESULTS.md') if 'AE8900_STAGE4_RESULTS' in os.environ
              else os.path.join(HERE, 'RESULTS.md'))
SCRIPTS = {
    'U1': 'test_u1_indexmaps.py',
    'U2': 'test_u2_weno5.py',
    'U3': 'test_u3_hamiltonian.py',
    'U4': 'test_u4_targets.py',
    'U5': 'test_u5_dt_convergence.py',
    'C1': 'test_c1_cuda_sim.py',
    'K1': 'test_k1_pair1_vs_3d.py',
    'K2': 'test_k2_half_vs_full.py',
    'K3': 'test_k3_symmetry.py',
    'G1': 'test_g1_cuda_gpu.py',
    'G2': 'test_g2_float64_gpu.py',
    'P1': 'test_p1_run_set.py',
    'U6': 'test_u6_certify.py',
    'U7': 'test_u7_postproc.py',
    'L1': 'test_l1_lookup.py',
    'A1': 'test_a1_regression.py',
    'A2': 'test_a2_nesting.py',
    'A3': 'test_a3_symmetry.py',
    'A4': 'test_a4_bounds.py',
    'A6': 'test_a6_zero_band.py',
    'A7': 'test_a7_horizon.py',
    'E123': 'test_e123.py',
    'PRED': 'test_pred.py',
    'K5': 'test_k5_stability.py',
    'K5G42': 'test_k5_stability.py',
    'U8': 'test_u8_sim6d.py',
    'K4': 'test_k4_reference.py',
    'G8': 'test_s8_sims.py',
    'C8': 'test_s8_sims.py',
    'O8': 'test_s8_sims.py',
}
UNIT = ['U1', 'U2', 'U3', 'U4', 'U5']


def run(test):
    os.makedirs(RESULTS, exist_ok=True)
    log = os.path.join(RESULTS, '%s.log' % test)
    t0 = time.time()
    with open(log, 'w', encoding='utf-8') as f:
        # the test name goes along as argv[1]: one script can serve two records (K5 on G30, K5G42 on G42)
        p = subprocess.Popen([sys.executable, '-u', os.path.join(HERE, SCRIPTS[test]), test], cwd=HERE,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                             errors='replace', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        for line in p.stdout:
            f.write(line)
            sys.stdout.write(line)
        code = p.wait()
    return code, time.time() - t0


def results_md():
    recs = []
    for test in SCRIPTS:
        path = os.path.join(RESULTS, '%s.json' % test)
        if os.path.exists(path):
            recs.append(json.load(open(path)))
    lines = ['# Layer 2 Stage 4: test results', '',
             'Written by `run_tests.py` from the records in `results/`. Criteria: `CRITERIA.md` (Part 3, G2,',
             'was written after its run; see the note there). Dispositions of failing checks (U3.3, K2.1) are in the decisions doc,',
             '`Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md` §8.', '']
    if recs:
        envs = {}                                         # one line per distinct environment
        for r in recs:
            v = r['versions']
            key = 'Python %s, numpy %s, numba %s, jax %s, hj_reachability %s; %s' % (
                v.get('python'), v.get('numpy'), v.get('numba'), v.get('jax'), v.get('hj_reachability'),
                v.get('platform'))
            envs.setdefault(key, []).append(r['test'])
        lines += ['Environments:', '']
        lines += ['- %s: %s.' % (', '.join(tests), key) for key, tests in envs.items()]
        lines += ['', 'Each record below also carries its own versions in `results/<test>.json`.', '']
    lines += ['| Test | Result | Finished | Wall |', '|---|---|---|---|']
    for r in recs:
        lines.append('| %s %s | **%s** | %s | %.0f s |' % (r['test'], r['title'], 'PASS' if r['passed'] else 'FAIL',
                                                         r['finished'], r['wall_s']))
    for r in recs:
        lines += ['', '## %s. %s: %s' % (r['test'], r['title'], 'PASS' if r['passed'] else 'FAIL'), '',
                  '| # | Check | Value | Bound | Result |', '|---|---|---|---|---|']
        for c in r['checks']:
            val = ('%.3e' % c['value']) if isinstance(c['value'], float) else str(c['value'])
            note = (' (%s)' % c['note']) if c.get('note') else ''
            lines.append('| %s | %s | %s%s | %s | %s |' % (c['id'], c['what'], val, note, c['bound'],
                                                         'pass' if c['passed'] else '**FAIL**'))
        if r['report']:
            lines += ['', 'Reported, not scored:', '']
            for it in r['report']:
                val = it['value']
                lines.append('- %s%s' % (it['key'], (': %s' % (('%.3e' % val) if isinstance(val, float) else val))
                                         if val != '' else ''))
    with open(RESULTS_MD, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    tests = sys.argv[1:] or UNIT
    if tests == ['all']:
        tests = UNIT + ['C1', 'K1', 'K2', 'K3']
    if tests == ['accept']:
        tests = ['L1', 'A1', 'A2', 'A3', 'A4', 'A6', 'A7', 'E123', 'PRED']
    summary = []
    for t in tests:
        code, wall = run(t)
        summary.append((t, code, wall))
    results_md()
    print('=' * 96)
    for t, code, wall in summary:
        print('  %s  %s  (%.0f s)' % (t, 'PASS' if code == 0 else 'FAIL (exit %d)' % code, wall))
    print('%s written' % RESULTS_MD)
    return 0 if all(c == 0 for _, c, _ in summary) else 1


if __name__ == '__main__':
    sys.exit(main())
