"""
march.py -- Layer 2, Stage 4.  March a 6D value from tau = 0 to tau_end in 0.25 intervals, with
snapshots, checkpoints, restart and the run log (decisions doc sections 3 and 7).

THE TIME LOOP is hj_reachability 0.7.0's, as Layer 1 drove it (reach_avoid.march: one hj.step call
per interval of config.MARCH_INTERVAL; solver.step's while loop; time_integration.euler_step's step
rule).  Per interval, with the time t = -tau held in the build dtype (float32):
    t = dtype(-tau_k),  target = dtype(-tau_{k+1})           (each call starts from a fresh -tau)
    while |target - t| > 0:
        h = min(dt, |target - t|)                            (dt = grid6d.dt, constant per grid)
        one RK3 step of size h;  t = t - h
so the last substep of each interval is shortened to land on it, exactly as the library does in
float32, and the substep count per interval is whatever that loop gives.  tau_k = 0.25 k is
accumulated as a Python float, as reach_avoid.march does.

OUTPUTS (io6d, atomic, with a JSON sidecar), in out_dir (config.out_dir(grid, set) by default):
    V_<set>_<grid>_<layout>_tau<T>.npy       snapshot at each tau in snap_taus (interval ends)
    ckpt_<set>_<grid>_<layout>_s<steps>.npy  checkpoint every `checkpoint_s` of wall time, at a
                                             full-step boundary; the last `keep` are kept
LOG: dt, the substeps of each interval, wall seconds per substep, and min V, max V and the NaN count
every `log_every` substeps and at every interval end.  A NaN stops the march (FloatingPointError),
after an emergency checkpoint.

RESTART: March.resume(path) reloads V and the loop state (tau_k, the float32 t, step count) from a
checkpoint; the march then continues bit for bit as if it had not stopped.  It also takes a snapshot
(added 2026-11-30 for run_set.py): a snapshot is written at an interval end, where the loop starts
its next interval afresh with t = dtype(-tau), so V, tau and the step count are the whole state.
"""

import glob
import os
import time

import numpy as np

import config as CFG
import grid6d as G6
import io6d
import rk3


def interval_substeps(tau0, tau1, dt, dtype=CFG.DTYPE, t_start=None):
    """The substep sizes hj_reachability's loop takes from -tau0 (or t_start) to -tau1, in dtype."""
    T = np.dtype(dtype).type
    t = T(-tau0) if t_start is None else T(t_start)
    target, dt = T(-tau1), T(dt)
    out = []
    while abs(target - t) > 0:
        h = min(dt, abs(target - t))
        out.append(h)
        t = T(t - h)
    return out


def tau_tag(tau):
    return '%.2f' % tau


class March:
    """Drives a backend (rk3.CPUBackend / CUDABackend) through the time loop."""

    def __init__(self, be, set_name='?', grid_name=None, out_dir=None, snap_taus=CFG.SNAP_TAUS,
                 checkpoint_s=45 * 60, keep=2, log_every=100, log=print, meta=None, on_interval=None,
                 interval=CFG.MARCH_INTERVAL, write=True):
        self.be, self.g = be, be.g
        self.T = self.g.dtype.type
        self.dt = G6.dt(self.g)
        self.set_name = set_name
        self.grid_name = grid_name or self.g.name
        self.out_dir = out_dir or CFG.out_dir(self.grid_name, set_name)
        self.snap_taus = tuple(float(s) for s in (snap_taus or ()))
        self.checkpoint_s, self.keep, self.log_every = checkpoint_s, int(keep), int(log_every)
        self.log, self.on_interval, self.interval, self.write = log, on_interval, float(interval), write
        self.meta = dict(meta or {})
        self.version = io6d.code_version()
        self.tau, self.t, self.steps = 0.0, None, 0
        self.wall_steps, self.history = 0.0, []

    # -- bookkeeping ------------------------------------------------------------------------------

    def _meta(self, **kw):
        m = dict(self.meta, grid=self.grid_name, n_R=self.g.n_R, n_phi=self.g.n_phi, layout=self.be.layout,
                 set=self.set_name, role=self.be.role, device=self.be.name, dt=float(self.dt),
                 dt_bits=int(np.asarray(self.dt).view(np.uint32 if self.g.dtype == np.float32 else np.uint64)),
                 interval=self.interval, steps=self.steps)
        m.update(kw)
        return m

    def _stem(self):
        return '%s_%s_%s' % (self.set_name, self.grid_name, self.be.layout)

    def snapshot_path(self, tau):
        return os.path.join(self.out_dir, 'V_%s_tau%s.npy' % (self._stem(), tau_tag(tau)))

    def checkpoint(self, tau_k, tau_next, why='wall'):
        path = os.path.join(self.out_dir, 'ckpt_%s_s%07d.npy' % (self._stem(), self.steps))
        t_bits = int(np.asarray(self.t, dtype=self.g.dtype).view(np.uint32 if self.g.dtype == np.float32
                                                                   else np.uint64))
        io6d.save(path, self.be.get_V(), self._meta(kind='checkpoint', why=why, tau_k=tau_k, tau_next=tau_next,
                                                    t=float(self.t), t_bits=t_bits), self.version)
        old = sorted(glob.glob(os.path.join(self.out_dir, 'ckpt_%s_s*.npy' % self._stem())))
        for p in old[:-self.keep] if self.keep > 0 else []:
            for q in (p, io6d.sidecar_path(p)):
                if os.path.exists(q):
                    os.remove(q)
        self.log('   checkpoint (%s) at step %d, t = %.9g: %s' % (why, self.steps, float(self.t), path))
        return path

    def resume(self, path):
        """Load a checkpoint or a snapshot written by this class; the next run() continues from it."""
        A, m = io6d.load(path)
        kind = m.get('kind')
        if kind not in ('checkpoint', 'snapshot'):
            raise ValueError('%s is neither a checkpoint nor a snapshot' % path)
        for key, mine in (('n_R', self.g.n_R), ('n_phi', self.g.n_phi), ('layout', self.be.layout),
                          ('set', self.set_name), ('role', self.be.role), ('dt_bits', self._meta()['dt_bits']),
                          ('interval', self.interval)):
            if m[key] != mine:
                raise ValueError('%s %s has %s = %r, this march %r' % (kind, path, key, m[key], mine))
        if str(A.dtype) != str(self.g.dtype):
            raise ValueError('%s %s is %s, this march %s' % (kind, path, A.dtype, self.g.dtype))
        self.be.set_V(A)
        if kind == 'snapshot':                    # an interval end: the next interval starts afresh
            self.tau, self.steps = float(m['tau']), int(m['steps'])
            self.t, self._resume_next = None, None
            self.log('   resumed from snapshot %s: step %d, tau %.2f' % (path, self.steps, self.tau))
            return
        bits = np.array(m['t_bits'], dtype=np.uint32 if self.g.dtype == np.float32 else np.uint64)
        self.t = bits.view(self.g.dtype)[()]
        self.tau, self.steps = float(m['tau_k']), int(m['steps'])
        self._resume_next = float(m['tau_next'])
        self.log('   resumed from %s: step %d, interval %.2f -> %.2f, t = %.9g'
                 % (path, self.steps, self.tau, self._resume_next, float(self.t)))

    def _check(self, where):
        lo, hi, nan = self.be.stats()
        self.log('   %-14s step %6d  t = %+.6f  min V %+.5f  max V %+.5f  NaN %d'
                 % (where, self.steps, float(self.t), lo, hi, nan))
        return lo, hi, nan

    # -- the loop -------------------------------------------------------------------------------

    def run(self, tau_end):
        T, dt = self.T, self.dt
        self.log('march %s on %s (%s, %s): dt = %.9g, interval %.2f, to tau = %g'
                 % (self.set_name, self.grid_name, self.be.layout, self.be.name, float(dt), self.interval, tau_end))
        resume_next = getattr(self, '_resume_next', None)
        self._resume_next = None
        last_ckpt = time.time()
        tau = self.tau
        while tau < tau_end - 1e-12:
            nxt = min(tau + self.interval, tau_end) if resume_next is None else resume_next
            target = T(-nxt)
            if resume_next is None:
                self.t = T(-tau)
            resume_next = None
            n_int, w0 = 0, time.time()
            while abs(target - self.t) > 0:
                h = min(dt, abs(target - self.t))
                rk3.step(self.be, h)
                self.t = T(self.t - h)
                self.steps += 1
                n_int += 1
                if self.log_every and self.steps % self.log_every == 0:
                    if self._check('substep')[2]:
                        self._stop(tau, nxt)
                if self.write and self.checkpoint_s and time.time() - last_ckpt >= self.checkpoint_s:
                    self.checkpoint(tau, nxt)
                    last_ckpt = time.time()
            self.be.sync()                                  # CUDA launches are asynchronous
            wall = time.time() - w0
            self.wall_steps += wall
            tau = nxt
            self.tau = tau
            lo, hi, nan = self._check('tau = %.2f' % tau)
            self.history.append(dict(tau=tau, substeps=n_int, wall_s=wall, s_per_substep=wall / max(n_int, 1),
                                     minV=lo, maxV=hi, nan=nan, steps=self.steps))
            self.log('   interval -> tau %.2f: %d substeps, %.3f s per substep' % (tau, n_int, wall / max(n_int, 1)))
            if nan:
                self._stop(tau, tau)
            if self.write and any(abs(tau - s) < 1e-9 for s in self.snap_taus):
                p = self.snapshot_path(tau)
                io6d.save(p, self.be.get_V(), self._meta(kind='snapshot', tau=tau, t=float(self.t),
                                                         wall_s=self.wall_steps), self.version)
                self.log('   snapshot tau = %.2f: %s' % (tau, p))
            if self.on_interval is not None:
                self.on_interval(tau, self)
        return dict(steps=self.steps, tau=self.tau, dt=float(dt), wall_s=self.wall_steps, history=self.history)

    def _stop(self, tau_k, tau_next):
        if self.write:
            self.checkpoint(tau_k, tau_next, why='nan')
        raise FloatingPointError('NaN in V at step %d (t = %.9g); march stopped' % (self.steps, float(self.t)))
