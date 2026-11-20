"""
test_u1_indexmaps.py -- Layer 2, Stage 4, test U1: index maps and ghost refresh (tests/CRITERIA.md).

Imports Layer 1's pole.py for its fill rule.  All checks are exact.
"""

import sys

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import ghosts as GH
import grid6d as G6
import indexmaps as IM
import pole                                               # layer1/M5 (imports hji, which turns on x64)

G = CFG.N_GHOST


def all_pair_tuples(n_rows, n):
    a, k, l = np.meshgrid(np.arange(n_rows), np.arange(n), np.arange(n), indexing='ij')
    return a.ravel(), k.ravel(), l.ravel()


def tiny_tuples(n_rows, n):
    """Every 6D index tuple of a tiny grid."""
    grids = np.meshgrid(*([np.arange(n_rows), np.arange(n), np.arange(n)] * 2), indexing='ij')
    return tuple(x.ravel() for x in grids)


def random_tuples(n_rows, n, m, rng, rows=None):
    rows = n_rows if rows is None else rows
    return (rng.integers(0, rows, m), rng.integers(0, n, m), rng.integers(0, n, m),
            rng.integers(0, rows, m), rng.integers(0, n, m), rng.integers(0, n, m))


def eq(x, y):
    """Tuples of index arrays equal elementwise (a scalar entry broadcasts against an array entry)."""
    out = True
    for a, b in zip(x, y):
        a, b = np.broadcast_arrays(np.asarray(a), np.asarray(b))
        out &= np.array_equal(a, b)
    return bool(out)


def bits_equal(a, b):
    return np.array_equal(np.asarray(a).view(np.uint32), np.asarray(b).view(np.uint32))


def main():
    rec = C.Recorder('U1', 'Index maps and ghost refresh')
    rng = np.random.default_rng(20261119)
    grids = [G6.make('G20'), G6.make('G30')]

    # U1.1 pole map involution on rows 0..5, both pairs
    ok = True
    for (n_rows, n) in [(6, 6)] + [(6, g.n_phi) for g in grids]:
        a, k, l = all_pair_tuples(2 * G, n)
        other = (rng.integers(0, 30, a.size), rng.integers(0, n, a.size), rng.integers(0, n, a.size))
        x1 = (a, k, l) + other
        x2 = other + (a, k, l)
        ok &= eq(IM.M1(IM.M1(x1, n), n), x1) and eq(IM.M2(IM.M2(x2, n), n), x2)
        ok &= np.all(IM.pole_row(a) != a)                  # no fixed rows: ghost <-> real
    rec.check('U1.1', 'pole map M_i is an involution on rows 0-5 (tiny, G20, G30)', 'exact' if ok else 'mismatch',
              'exact', ok)

    # U1.2 pole.fill against the map
    ok, n_checked = True, 0
    for g in grids:
        v = rng.standard_normal(g.pair_shape).astype(np.float32)
        filled = np.asarray(pole.fill(v))
        a, k, l = all_pair_tuples(G, g.n_phi)
        expect = v[IM.pole_row(a), IM.pole_angle(k, g.n_phi), IM.pole_angle(l, g.n_phi)]
        ok &= bits_equal(filled[a, k, l], expect) and bits_equal(filled[G:], v[G:])
        n_checked += a.size
    rec.check('U1.2', 'pole.fill ghost values equal the M source, real rows untouched (G20, G30)',
              '%d ghost nodes, %s' % (n_checked, 'bitwise equal' if ok else 'MISMATCH'), 'bitwise', ok)

    # U1.3 R rows symmetric about 0
    ok = all(np.array_equal(g.R[G - 1 - m], -g.R[G + m]) for g in grids for m in range(G))
    ok &= all(np.isclose(g.R64[G + m], (m + 0.5) * g.dR64, rtol=0, atol=1e-12) for g in grids for m in range(g.n_R))
    ok &= all(np.isclose(g.R64[-1], CFG.R_MAX, rtol=0, atol=1e-12) for g in grids)
    rec.check('U1.3', 'R_{2-m} = -R_{3+m} (float32), real rows at (m+1/2) dR, last at 12', 'exact' if ok else 'mismatch',
              'exact', ok)

    # U1.4 and U1.5: group table and commutation, tiny grid exhaustively, G20/G30 sampled
    ok4, ok5 = True, True
    samples = [(6, tiny_tuples(6, 6))]                    # rows 0..5 so the pole maps apply everywhere
    for g in grids:
        samples.append((g.n_phi, random_tuples(g.n_Rt, g.n_phi, 1_000_000, rng)))
        samples.append((g.n_phi, random_tuples(g.n_Rt, g.n_phi, 1_000_000, rng, rows=2 * G)))
    n_tuples = 0
    for n, x in samples:
        n_tuples += x[0].size
        ident = x
        ok4 &= eq(IM.Rf(IM.Rf(x, n), n), ident) and eq(IM.P(IM.P(x)), ident) and eq(IM.Q(IM.Q(x, n), n), ident)
        ok4 &= eq(IM.Rf(IM.P(x), n), IM.Q(x, n)) and eq(IM.P(IM.Rf(x, n)), IM.Q(x, n))
        ok4 &= eq(IM.Rf(IM.Q(x, n), n), IM.P(x)) and eq(IM.Q(IM.Rf(x, n), n), IM.P(x))
        ok4 &= eq(IM.P(IM.Q(x, n)), IM.Rf(x, n)) and eq(IM.Q(IM.P(x), n), IM.Rf(x, n))
        both = (x[0] < 2 * G) & (x[3] < 2 * G)
        y = tuple(v[both] for v in x)
        ok5 &= eq(IM.M1(IM.Rf(y, n), n), IM.Rf(IM.M1(y, n), n)) and eq(IM.M2(IM.Rf(y, n), n), IM.Rf(IM.M2(y, n), n))
        ok5 &= eq(IM.P(IM.M1(IM.P(y), n)), IM.M2(y, n))
        ok5 &= eq(IM.M1(IM.M2(y, n), n), IM.M2(IM.M1(y, n), n))
    rec.check('U1.4', 'Rf, P, Q involutions; Klein group table', '%d tuples, %s' % (n_tuples, 'exact' if ok4 else 'MISMATCH'),
              'exact', ok4)
    rec.check('U1.5', 'M_i o Rf = Rf o M_i; P M_1 P = M_2; M_1 M_2 = M_2 M_1', 'exact' if ok5 else 'MISMATCH', 'exact', ok5)

    # U1.6 half-domain map, host and device
    dev = IM.build('cpu')
    ok = True
    for n in [6] + [g.n_phi for g in grids]:
        h = n // 2
        k1, l1, k2, l2 = (v.ravel() for v in np.meshgrid(*([np.arange(n)] * 4), indexing='ij'))
        r = IM.to_half(k1, l1, k2, l2, n)
        ok &= np.all((r[0] >= 0) & (r[0] <= h))
        low = k1 <= h
        ok &= eq(tuple(v[low] for v in r), (k1[low], l1[low], k2[low], l2[low]))
        hi = ~low
        ok &= eq(tuple(v[hi] for v in r), tuple(IM.rf_angle(v[hi], n) for v in (k1, l1, k2, l2)))
        for m in (1, 2, 3):                               # the section 5 reach rule
            if m >= h:
                # Amendment 1 (CRITERIA.md): index -m is the fixed plane n/2 itself; the stored
                # representative is the un-negated one.  Reported, not scored.
                s = rng.integers(0, n, (3, 2000))
                a = IM.half_neighbor_phi1(0, s[0], s[1], s[2], -m, n)
                rec.report('U1.6 n_phi=%d, m=%d (= n/2, fixed plane): to_half returns the un-negated node' % (n, m),
                           eq(a, (np.full(2000, h), s[0], s[1], s[2])))
                continue
            s = rng.integers(0, n, (3, 2000))
            a = IM.half_neighbor_phi1(0, s[0], s[1], s[2], -m, n)
            ok &= eq(a, (np.full(2000, m), IM.rf_angle(s[0], n), IM.rf_angle(s[1], n), IM.rf_angle(s[2], n)))
            b = IM.half_neighbor_phi1(h, s[0], s[1], s[2], m, n)
            ok &= eq(b, (np.full(2000, h - m), IM.rf_angle(s[0], n), IM.rf_angle(s[1], n), IM.rf_angle(s[2], n)))
            for j in range(0, 2000, 97):                  # device version agrees
                kk = int(rng.integers(0, h + 1))
                hv = IM.half_neighbor_phi1(kk, int(s[0, j]), int(s[1, j]), int(s[2, j]), m, n)
                dv = dev.half_neighbor_phi1(kk, int(s[0, j]), int(s[1, j]), int(s[2, j]), m, n)
                ok &= tuple(int(v) for v in hv) == tuple(int(v) for v in dv)
        for j in range(0, k1.size, max(1, k1.size // 500)):
            ok &= tuple(int(v[j]) for v in r) == tuple(int(v) for v in dev.to_half(int(k1[j]), int(l1[j]), int(k2[j]), int(l2[j]), n))
    rec.check('U1.6', 'half-domain map and the section 5 reach rule (host and device)', 'exact' if ok else 'MISMATCH',
              'exact', ok)

    # U1.7 quarter packing
    ok = True
    for N in range(1, 55):
        a1, a2 = np.triu_indices(N)
        p = IM.pack_rr(a1, a2)
        ok &= np.array_equal(np.sort(p), np.arange(N * (N + 1) // 2))
        u1, u2 = IM.unpack_rr(p)
        ok &= np.array_equal(u1, a1) and np.array_equal(u2, a2)
        ok &= all(dev.pack_rr(int(a1[j]), int(a2[j])) == int(p[j]) for j in range(0, p.size, 37))
    rec.check('U1.7', 'quarter packing is a bijection, N <= 54', 'exact' if ok else 'MISMATCH', 'exact', ok)

    # U1.8 full-layout refresh on G20
    g = grids[0]
    n, h = g.n_phi, g.n_phi // 2
    V0 = rng.standard_normal(g.shape, dtype=np.float32)
    Vn = GH.refresh_full(V0.copy())
    Vh = GH.refresh_full_np(V0.copy())
    ok_np = bits_equal(Vn, Vh)
    del Vh
    ok_real = bits_equal(Vn[G:, :, :, G:], V0[G:, :, :, G:])
    ok_src = True
    rest = np.meshgrid(np.arange(n), np.arange(n), np.arange(g.n_Rt), np.arange(n), np.arange(n), indexing='ij')
    k1, l1, a2, k2, l2 = (r.ravel() for r in rest)
    for a1 in range(g.n_Rt):
        s1 = a1 < G
        s2 = a2 < G
        src = (np.full(k1.size, IM.pole_row(a1) if s1 else a1),
               IM.pole_angle(k1, n) if s1 else k1, IM.pole_angle(l1, n) if s1 else l1,
               np.where(s2, IM.pole_row(a2), a2), np.where(s2, IM.pole_angle(k2, n), k2),
               np.where(s2, IM.pole_angle(l2, n), l2))
        ok_src &= bits_equal(Vn[a1].ravel(), V0[src])
    del rest, k1, l1, a2, k2, l2
    Wp = np.asarray(pole.fill(V0))                         # pair 1, every fixed pair-2 index
    Wp = np.asarray(pole.fill(np.ascontiguousarray(Wp.transpose(3, 4, 5, 0, 1, 2)))).transpose(3, 4, 5, 0, 1, 2)
    ok_pole = bits_equal(Vn, Wp)
    del Wp
    ok = ok_np and ok_real and ok_src and ok_pole
    rec.check('U1.8', 'full refresh: numpy = Numba, real untouched, every ghost node = its source, = pole.fill per pair',
              'np=numba %s, real %s, sources %s, pole.fill %s' % (ok_np, ok_real, ok_src, ok_pole), 'bitwise', ok)

    # U1.9 half-layout refresh on an Rf-symmetric G20 array
    rf = IM.rf_angle(np.arange(n), n)
    V0r = V0[:, rf][:, :, rf][:, :, :, :, rf][:, :, :, :, :, rf]
    Vs = np.float32(0.5) * (V0 + V0r)
    del V0, V0r, Vn
    sym = bits_equal(Vs, Vs[:, rf][:, :, rf][:, :, :, :, rf][:, :, :, :, :, rf])
    F = GH.refresh_full(Vs.copy())
    Hn = GH.refresh_half(GH.full_to_half(Vs))
    Hp = GH.refresh_half_np(GH.full_to_half(Vs))
    ok_h = bits_equal(Hn, F[:, :h + 1]) and bits_equal(Hp, Hn)
    rec.check('U1.9', 'half refresh (Numba and numpy) = full refresh restricted, Rf-symmetric input',
              'input symmetric %s; %s' % (sym, 'bitwise equal' if ok_h else 'MISMATCH'), 'bitwise', sym and ok_h)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
