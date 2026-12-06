"""
simrun6d.py -- Layer 2, Stage 4.  The simulations of tests/CRITERIA.md Part 8 (G8 guarantee, C8
converse, O8 outcome classifier) and the dashboard's engagement library, on a production grid.

    python simrun6d.py starts --grid G42             start states of G8 and C8 for all six sets
    python simrun6d.py run --grid G42 --set ab       G8, C8 and the library for one set (one job)
    python simrun6d.py run --grid G42 --set ab --what G8 C8     a subset

Writes to $AE8900_STAGE4_OUT/sims/:
    starts_<grid>.npz / .json         per set and stratum: states, full-grid indices, V/delta, Stage 1 label
    S8_<grid>_<set>.npz / .json       every G8 and C8 run: stratum, law, outcome, events, touches
    LIB_<grid>_<section>_<set>.npz    the library: every live section node, 6D team vs 6D bandit, the path
tests/test_s8_sims.py scores G8, C8 and O8 from the S8 files.

Laws, integration and starts as CRITERIA Part 8.  The stack of a set (tau = 0, 2, 4, 5, 6 in float32,
about 63 GB on G42) is read once per job and serves G8, C8 and the library.
"""

import argparse
import json
import os
import sys
import time

import numpy as np

import accept6d as AC
import certify6d as CT
import config as CFG
import lookup6d as LK
import postproc6d as PP
import sim6d as S6
import sim2v1 as S2

TAU = 6.0
STRATA = {                     # name: (test, seed, candidates drawn, starts kept, class, Stage 1 UNKNOWN only)
    'G8': ('G8', 1207, 10 ** 6, 1000, CT.IN, False),
    'G8gap': ('G8', 1209, 2 * 10 ** 6, 500, CT.IN, True),
    'C8': ('C8', 1208, 10 ** 6, 1000, CT.OUT, False),
    'C8inf': ('C8', 1210, 2 * 10 ** 6, 500, CT.OUT, True),
}
G8_BANDITS = ['6D'] + list(S2.bandit_suite(TAU, 1))                     # the 6D law, then Stage 1's nine
C8_TEAMS = [('6D', None, None), ('kill/kill', S2.ATT_KILL, S2.ATT_KILL), ('safe/safe', S2.ATT_SAFE, S2.ATT_SAFE),
            ('kill/safe', S2.ATT_KILL, S2.ATT_SAFE), ('safe/kill', S2.ATT_SAFE, S2.ATT_KILL),
            ('pursue/pursue', S2.ATT_HEUR, S2.ATT_HEUR), ('random/random', S2.ATT_RAND, S2.ATT_RAND),
            ('straight/straight', S2.ATT_ZERO, S2.ATT_ZERO)]
DT_TEST, DT_LIB, LIB_EVERY = 2e-3, 5e-3, 10                            # library frames every 0.05
LIB_BATCH = 25000
RUN_FIELDS = ('outcome', 't_e', 'simul', 'left_grid', 'touch', 't_touch', 't_end')


def log(msg):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), msg), flush=True)


def sims_dir(out=None):
    d = os.path.abspath(out or os.path.join(CFG.OUT_ROOT, 'sims'))
    os.makedirs(d, exist_ok=True)
    return d


# ---------------------------------------------------------------------------
# Starts
# ---------------------------------------------------------------------------

def unique_in_order(g, idx):
    """Drop repeated full-grid nodes (sample_nodes draws with replacement), keeping the draw order."""
    flat = np.ravel_multi_index(idx, g.shape)
    _, first = np.unique(flat, return_index=True)
    keep = np.sort(first)
    return tuple(np.asarray(a)[keep] for a in idx)


def draw(g, stratum, scale=1.0):
    test, seed, m, _, _, _ = STRATA[stratum]
    idx = AC.sample_nodes(g, max(1, int(m * scale)), np.random.default_rng(seed), omega=True)
    return unique_in_order(g, idx)


def starts(grid, scale=1.0, sets=tuple(CFG.SETS), out=None):
    """Start states of every stratum of G8 and C8 for every set (CRITERIA Part 8)."""
    _, _, g = AC.snapshot(grid, sets[0], TAU)
    d = AC.delta_of(g)
    cand = {k: draw(g, k, scale) for k in STRATA}
    x = {k: LK.node_states(g, idx) for k, idx in cand.items()}
    lab = {}
    pf = AC.field()
    tbs = AC.tubes(pf)
    for k, (_, _, _, _, _, need) in STRATA.items():
        if need:
            log('Stage 1 labels for %s (%d candidates)' % (k, len(x[k])))
            lab[k] = AC.stage1_labels(pf, tbs, x[k], TAU, d)[0]
    arrays, info = {}, dict(grid=grid, delta=d, tau=TAU, scale=scale, strata={}, sets={})
    for k, (test, seed, m, keep, cls, need) in STRATA.items():
        info['strata'][k] = dict(test=test, seed=seed, drawn=int(m * scale), unique=int(len(x[k])), keep=keep,
                                 cls='IN' if cls == CT.IN else 'OUT', stage1_unknown_only=need)
    keys = list(STRATA)
    for s in sets:
        V, _, _ = AC.snapshot(grid, s, TAU)
        vals = AC.read_many(V, g, [cand[k] for k in keys])
        info['sets'][s] = {}
        for k, v in zip(keys, vals):
            test, seed, m, keep, cls, need = STRATA[k]
            c = CT.classify(v, CT.kind_of(s), d)
            ok = c == cls
            if need:
                ok &= lab[k][s] == AC.S1.UNKNOWN
            pick = np.flatnonzero(ok)[:max(1, int(round(keep * min(scale, 1.0))))]
            arrays['%s__%s__x' % (s, k)] = x[k][pick]
            arrays['%s__%s__idx' % (s, k)] = np.stack([np.asarray(a)[pick] for a in cand[k]], -1).astype(np.int32)
            arrays['%s__%s__v' % (s, k)] = v[pick] / d
            if need:
                arrays['%s__%s__s1' % (s, k)] = lab[k][s][pick].astype(np.int8)
            info['sets'][s][k] = dict(pool=int(ok.sum()), kept=int(pick.size), share_of_candidates=float(ok.mean()))
            log('%s %s: %d in the pool, %d kept' % (s, k, ok.sum(), pick.size))
    base = os.path.join(sims_dir(out), 'starts_%s' % grid)
    PP.save_npz(base + '.npz', arrays)
    PP.finish_json(base + '.json', info)
    return info


def load_starts(grid, set_name, out=None):
    z = np.load(os.path.join(sims_dir(out), 'starts_%s.npz' % grid))
    return {k: dict(x=z['%s__%s__x' % (set_name, k)], v=z['%s__%s__v' % (set_name, k)]) for k in STRATA}


# ---------------------------------------------------------------------------
# G8 and C8
# ---------------------------------------------------------------------------

def replicate(st, strata, n_laws):
    """Starts of the strata, each run once per law: x0, stratum id, start id, law id."""
    xs = [st[k]['x'] for k in strata]
    x = np.vstack(xs)
    sid = np.concatenate([np.full(len(a), i) for i, a in enumerate(xs)])
    start = np.concatenate([np.arange(len(a)) for a in xs])
    n = len(x)
    return (np.tile(x, (n_laws, 1)), np.tile(sid, n_laws), np.tile(start, n_laws), np.repeat(np.arange(n_laws), n))


def run_g8(stack, gr, st):
    x0, sid, start, law = replicate(st, ('G8', 'G8gap'), len(G8_BANDITS))
    N = len(x0)
    if N == 0:
        return None
    suite = S2.bandit_suite(TAU, N)
    laws = [S6.bandit6(stack)] + [S6.stage1_bandit(suite[name]) for name in G8_BANDITS[1:]]
    t0 = time.time()
    res = S6.rollout6(gr, x0, S6.team6(stack), S6.composite_bandit(laws, law), TAU, dt=DT_TEST)
    log('   G8: %d runs in %.0f s' % (N, time.time() - t0))
    return dict(res, stratum=sid, start=start, law=law)


def run_c8(stack, gr, st):
    x0, sid, start, law = replicate(st, ('C8', 'C8inf'), len(C8_TEAMS))
    N = len(x0)
    if N == 0:
        return None
    role = np.zeros((N, 2), int)
    for j, (_, r1, r2) in enumerate(C8_TEAMS):
        if r1 is not None:
            role[law == j] = (r1, r2)
    horizon = np.full((N, 2), TAU)
    teams = [S6.team6(stack)] + [S6.stage1_team(role, horizon)] * (len(C8_TEAMS) - 1)
    t0 = time.time()
    res = S6.rollout6(gr, x0, S6.composite_team(teams, law), S6.bandit6(stack), TAU, dt=DT_TEST)
    log('   C8: %d runs in %.0f s' % (N, time.time() - t0))
    return dict(res, stratum=sid, start=start, law=law)


def run_summary(res, set_name, names, strata):
    """Per stratum and law: outcomes, runs in the set, separated runs (simultaneous or left the grid)."""
    out = {}
    ins = np.isin(res['outcome'], list(set_name))
    sep = res['simul'] | res['left_grid']
    for i, k in enumerate(strata):
        for j, name in enumerate(names):
            m = (res['stratum'] == i) & (res['law'] == j)
            u, c = np.unique(res['outcome'][m], return_counts=True)
            out['%s | %s' % (k, name)] = dict(runs=int(m.sum()), in_set=int((m & ins).sum()),
                                              separated=int((m & sep).sum()),
                                              outcomes=dict(zip(u.tolist(), c.tolist())))
    return out


def save_runs(grid, set_name, blocks, stack, st, out=None):
    arrays, info = {}, dict(grid=grid, set=set_name, kind=stack.kind, recipe=stack.recipe, tau=TAU,
                            dt=DT_TEST, stack_taus=stack.taus.tolist(), tests={})
    for test, (res, names, strata) in blocks.items():
        if res is None:                                   # no start in either stratum
            info['tests'][test] = dict(laws=names, strata=list(strata), summary={}, empty=True)
            continue
        for f in RUN_FIELDS + ('stratum', 'start', 'law'):
            arrays['%s__%s' % (test, f)] = res[f]
        for k in strata:
            arrays['%s__v_%s' % (test, k)] = st[k]['v']
        info['tests'][test] = dict(laws=names, strata=list(strata), summary=run_summary(res, set_name, names, strata))
    base = os.path.join(sims_dir(out), 'S8_%s_%s' % (grid, set_name))
    PP.save_npz(base + '.npz', arrays)
    PP.finish_json(base + '.json', info)


# ---------------------------------------------------------------------------
# The engagement library
# ---------------------------------------------------------------------------

def pack_paths(res, n):
    """The recorded frames per trajectory, in time order, then the final pose: offsets (n + 1),
    poses (F, 9) float32, alive bits (F,) uint8 (1 = attacker 1, 2 = attacker 2), frame times (F,) float32."""
    tid = np.concatenate([p[1] for p in res['path']] + [np.arange(n)])
    tt = np.concatenate([np.full(len(p[1]), p[0], np.float32) for p in res['path']] +
                        [res['t_end'].astype(np.float32)])
    pose = np.vstack([p[4] for p in res['path']] + [res['pose_end'].astype(np.float32)])
    al = np.concatenate([p[3][:, 0].astype(np.uint8) + 2 * p[3][:, 1].astype(np.uint8) for p in res['path']] +
                        [np.zeros(n, np.uint8)])
    # the final frame keeps the last recorded alive bits (who was lost is in the outcome)
    order = np.argsort(tid, kind='stable')
    tid, tt, pose, al = tid[order], tt[order], pose[order], al[order]
    counts = np.bincount(tid, minlength=n)
    off = np.concatenate([[0], np.cumsum(counts)])
    last = off[1:] - 1
    al[last] = al[np.maximum(last - 1, off[:-1])]
    return off.astype(np.int64), pose, al, tt


def library(stack, gr, grid, out=None):
    g = stack.g
    for sec in PP.SECTIONS:
        idx = PP.section_index(g, sec)
        live = PP.live_mask(g, idx)
        x_all = LK.node_states(g, idx)
        nodes = np.flatnonzero(live)
        parts = []
        t0 = time.time()
        for b in range(0, nodes.size, LIB_BATCH):
            sel = nodes[b:b + LIB_BATCH]
            res = S6.rollout6(gr, x_all[sel], S6.team6(stack), S6.bandit6(stack), TAU, dt=DT_LIB,
                              record_every=LIB_EVERY)
            off, pose, al, tt = pack_paths(res, sel.size)
            parts.append((sel, res, off, pose, al, tt))
            log('   library %s %s: %d of %d nodes (%.0f s)' % (stack.set, sec, b + sel.size, nodes.size,
                                                                time.time() - t0))
        arrays = dict(live=live.reshape(PP.section_shape(g)), node=nodes.astype(np.int32),
                      v0=stack.value(x_all[nodes], TAU) / float(g.dR64))
        for f in RUN_FIELDS:
            arrays[f] = np.concatenate([p[1][f] for p in parts]) if parts else np.zeros(0)
        shift = np.cumsum([0] + [p[2][-1] for p in parts])
        arrays['offsets'] = np.concatenate([[0]] + [p[2][1:] + shift[i] for i, p in enumerate(parts)])
        arrays['poses'] = np.vstack([p[3] for p in parts]) if parts else np.zeros((0, 9), np.float32)
        arrays['alive'] = np.concatenate([p[4] for p in parts]) if parts else np.zeros(0, np.uint8)
        arrays['frame_t'] = np.concatenate([p[5] for p in parts]) if parts else np.zeros(0, np.float32)
        arrays['meta'] = np.array(json.dumps(dict(grid=grid, set=stack.set, section=sec, tau=TAU, dt=DT_LIB,
                                                  frame_every=DT_LIB * LIB_EVERY, delta=float(g.dR64),
                                                  section_shape=PP.section_shape(g),
                                                  bandit_heading0=S6.BANDIT_HEADING0,
                                                  pose_columns='x1 y1 h1 x2 y2 h2 xB yB hB')))
        PP.save_npz(os.path.join(sims_dir(out), 'LIB_%s_%s_%s.npz' % (grid, sec, stack.set)), arrays)
        log('library %s %s written: %d engagements, %d frames' % (stack.set, sec, nodes.size, len(arrays['poses'])))


# ---------------------------------------------------------------------------

def run(grid, set_name, what=('G8', 'C8', 'LIB'), out=None):
    t0 = time.time()
    stack = S6.Stack6(grid, set_name, dtype=np.float32, log=log,
                      tau0_path=os.path.join(sims_dir(out), 'tau0_%s_%s_f32.npy' % (grid, set_name)))
    log('stack %s read in %.0f s (horizons %s)' % (set_name, time.time() - t0, stack.taus.tolist()))
    gr = S2.Gradients(AC.field())
    blocks = {}
    if 'G8' in what or 'C8' in what:
        st = load_starts(grid, set_name, out)
        if 'G8' in what:
            blocks['G8'] = (run_g8(stack, gr, st), G8_BANDITS, ('G8', 'G8gap'))
        if 'C8' in what:
            blocks['C8'] = (run_c8(stack, gr, st), [n for n, _, _ in C8_TEAMS], ('C8', 'C8inf'))
        save_runs(grid, set_name, blocks, stack, st, out)
    if 'LIB' in what:
        library(stack, gr, grid, out)
    log('done in %.0f s' % (time.time() - t0))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('starts', 'run'))
    ap.add_argument('--grid', required=True)
    ap.add_argument('--set')
    ap.add_argument('--what', nargs='+', default=['G8', 'C8', 'LIB'])
    ap.add_argument('--scale', type=float, default=1.0, help='candidates drawn and starts kept x scale (stand-in harness)')
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    if a.cmd == 'starts':
        starts(a.grid, a.scale, out=a.out)
    else:
        run(a.grid, a.set, tuple(a.what), out=a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
