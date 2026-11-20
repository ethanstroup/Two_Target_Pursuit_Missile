"""
run_tests.py -- Layer 2, Stage 4.  Run the pre-registered unit tests, each in its own process, and
write tests/RESULTS.md from their records.  Criteria: tests/CRITERIA.md (fixed before the first run).

Usage, from anywhere:
    python layer2/stage4/tests/run_tests.py            U1 U2 U3 U5
    python layer2/stage4/tests/run_tests.py U2 U3      a subset (RESULTS.md lists every record on disk)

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
    'U5': 'test_u5_dt_convergence.py',
}


def run(test):
    os.makedirs(RESULTS, exist_ok=True)
    log = os.path.join(RESULTS, '%s.log' % test)
    t0 = time.time()
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen([sys.executable, '-u', os.path.join(HERE, SCRIPTS[test])], cwd=HERE,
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
    lines = ['# Layer 2 Stage 4: results of tests U1, U2, U3, U5', '',
             'Written by `run_tests.py` from the records in `results/`. Criteria, fixed before the first run:',
             '`CRITERIA.md`.', '']
    if recs:
        v = recs[-1]['versions']
        lines += ['Environment: Python %s, numpy %s, numba %s, jax %s, hj_reachability %s; %s.'
                  % (v.get('python'), v.get('numpy'), v.get('numba'), v.get('jax'), v.get('hj_reachability'),
                     v.get('platform')), '']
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
    tests = sys.argv[1:] or list(SCRIPTS)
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
