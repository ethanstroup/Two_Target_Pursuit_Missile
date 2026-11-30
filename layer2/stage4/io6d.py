"""
io6d.py -- Layer 2, Stage 4.  Atomic writes of 6D arrays with a JSON sidecar (decisions doc section 7).

    save(path, A, meta)   A -> path (.npy) and meta -> path's sidecar (.json), each written to a
                          temporary file in the same folder, flushed and fsynced, then renamed over
                          the target (os.replace).  The array is renamed first and the sidecar last,
                          so a sidecar that exists always describes a complete array.
    load(path)            (array, meta); refuses an array whose shape or dtype disagrees with its
                          sidecar.
    sidecar(path)         the sidecar's dict only.

The sidecar carries whatever the caller passes (march.py: grid, set, layout, role, tau, step count,
dt, the float32 march time, wall time) plus what this module adds: shape, dtype, file name, the code
version (git commit and dirty flag when the folder is a git clone, and a SHA-256 over this folder's
*.py files either way), host and UTC time.
"""

import glob
import hashlib
import json
import os
import socket
import subprocess
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def sidecar_path(path):
    base = path[:-4] if path.endswith('.npy') else path
    return base + '.json'


def code_version():
    """{'git': commit or None, 'dirty': bool or None, 'sha256_py': hash of layer2/stage4/*.py}."""
    h = hashlib.sha256()
    for p in sorted(glob.glob(os.path.join(HERE, '*.py'))):
        h.update(os.path.basename(p).encode())
        with open(p, 'rb') as f:
            h.update(f.read().replace(b'\r\n', b'\n'))
    out = dict(sha256_py=h.hexdigest(), git=None, dirty=None)
    try:
        out['git'] = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True,
                                    timeout=10).stdout.strip() or None
        st = subprocess.run(['git', 'status', '--porcelain', '--', '.'], cwd=HERE, capture_output=True,
                            text=True, timeout=10)
        out['dirty'] = bool(st.stdout.strip()) if st.returncode == 0 else None
    except Exception:                                      # noqa: BLE001  (no git: hash only)
        pass
    return out


def _plain(v):
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return v


def _atomic_write(path, write):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, '.%s.tmp-%d' % (os.path.basename(path), os.getpid()))
    try:
        with open(tmp, 'wb') as f:
            write(f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def save(path, A, meta=None, version=None):
    """Write A to `path` (.npy) and its sidecar, atomically.  Returns the sidecar dict."""
    if not path.endswith('.npy'):
        path = path + '.npy'
    A = np.ascontiguousarray(A)
    side = dict(_plain(meta or {}))
    side.update(file=os.path.basename(path), shape=list(A.shape), dtype=str(A.dtype),
                code=version or code_version(), host=socket.gethostname(),
                written_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    _atomic_write(path, lambda f: np.save(f, A, allow_pickle=False))
    _atomic_write(sidecar_path(path), lambda f: f.write(json.dumps(side, indent=1).encode('utf-8')))
    return side


def sidecar(path):
    with open(sidecar_path(path), encoding='utf-8') as f:
        return json.load(f)


def load(path, mmap=False):
    """(array, sidecar dict).  Raises if the array does not match its sidecar."""
    if not path.endswith('.npy'):
        path = path + '.npy'
    meta = sidecar(path)
    A = np.load(path, mmap_mode='r' if mmap else None, allow_pickle=False)
    if list(A.shape) != list(meta['shape']) or str(A.dtype) != meta['dtype']:
        raise ValueError('%s: array %s %s, sidecar %s %s' % (path, A.shape, A.dtype, meta['shape'], meta['dtype']))
    return A, meta
