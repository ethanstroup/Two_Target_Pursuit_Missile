"""
snapread.py -- Layer 2, Stage 4.  Sequential reads of a stored 6D snapshot (.npy) by R_1 row.

A snapshot is a C-ordered array of shape (n_Rt, k1, l1, n_Rt, k2, l2) (decisions doc section 2; k1
runs over n_phi/2 + 1 indices in the half layout), so stored R_1 row a1 is one contiguous byte range
of the file.  It is read with large reads from its offset (the .npy header length plus a1 times the
row's bytes) instead of through np.load(mmap_mode='r'): memory-mapped reads of the same rows fault
in pages a few at a time and ran at 8-48 MB/s on PACE's Lustre scratch (certify6d.py, 2026-12-04).

The values are the file's bytes in the file's dtype, so everything computed from them is bitwise
what the memory-mapped reads gave.

    Snapshot(path)          header only: shape, dtype, row_shape, row_size; no file stays open
    Snapshot.row(a1)        stored R_1 row a1, shape row_shape, one read
    Snapshot.gather(flat)   values at stored flat indices (any order, repeats allowed): each R_1 row
                            that holds any of them is read once, from its first to its last needed
                            element
    read_row(V, a1)         row a1 of a Snapshot or of an array in memory
    gather(V, flat)         gather() of a Snapshot or of an array in memory
Snapshot.read_s and Snapshot.read_bytes count the time and bytes of its reads.
"""

import os
import time

import numpy as np

CHUNK = 1 << 30                     # bytes per read call; Linux caps one read() at about 2 GB


def read_header(path):
    """(shape, dtype, data offset in bytes) of a .npy file; refuses Fortran order and object arrays."""
    with open(path, 'rb') as f:
        major, minor = np.lib.format.read_magic(f)
        if major == 1:
            shape, fortran, dtype = np.lib.format.read_array_header_1_0(f)
        else:
            shape, fortran, dtype = np.lib.format.read_array_header_2_0(f)
        offset = f.tell()
    if fortran or dtype.hasobject:
        raise ValueError('%s: Fortran order or object dtype, not a stored 6D array' % path)
    return tuple(int(n) for n in shape), np.dtype(dtype), offset


def read_into(path, offset, buf):
    """Fill the byte view `buf` from `path` starting at byte `offset` (a short read is an error)."""
    mv = memoryview(buf).cast('B')
    done = 0
    with open(path, 'rb', buffering=0) as f:
        f.seek(offset)
        while done < mv.nbytes:
            n = f.readinto(mv[done:done + CHUNK])
            if not n:
                raise EOFError('%s: %d of %d bytes from offset %d' % (path, done, mv.nbytes, offset))
            done += n


class Snapshot:
    """A stored 6D array on disk, read by R_1 row (no data is read until asked)."""

    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.shape, self.dtype, self.offset = read_header(self.path)
        self.ndim = len(self.shape)
        self.row_shape = self.shape[1:]
        self.row_size = int(np.prod(self.row_shape, dtype=np.int64))
        self.size = self.shape[0] * self.row_size
        want = self.offset + self.size * self.dtype.itemsize
        have = os.path.getsize(self.path)
        if have != want:
            raise ValueError('%s: %d bytes on disk, the header needs %d' % (self.path, have, want))
        self.read_s, self.read_bytes = 0.0, 0

    def span(self, lo, hi):
        """Elements lo .. hi-1 of the flattened array, one sequential read."""
        if not 0 <= lo < hi <= self.size:
            raise IndexError('span %d..%d of %d elements' % (lo, hi, self.size))
        out = np.empty(hi - lo, self.dtype)
        t0 = time.time()
        read_into(self.path, self.offset + lo * self.dtype.itemsize, out)
        self.read_s += time.time() - t0
        self.read_bytes += out.nbytes
        return out

    def row(self, a1):
        """Stored R_1 row a1, shape row_shape."""
        a1 = int(a1)
        if not 0 <= a1 < self.shape[0]:
            raise IndexError('R_1 row %d of %d' % (a1, self.shape[0]))
        return self.span(a1 * self.row_size, (a1 + 1) * self.row_size).reshape(self.row_shape)

    def gather(self, flat):
        """Values at stored flat indices, in the file's dtype, in the order given."""
        flat = np.asarray(flat, dtype=np.int64).reshape(-1)
        out = np.empty(flat.size, self.dtype)
        if flat.size == 0:
            return out
        if flat.min() < 0 or flat.max() >= self.size:
            raise IndexError('flat index outside 0 .. %d' % (self.size - 1))
        order = np.argsort(flat, kind='stable')
        fs = flat[order]
        rows = fs // self.row_size
        starts = np.flatnonzero(np.concatenate(([True], rows[1:] != rows[:-1])))
        ends = np.concatenate((starts[1:], [fs.size]))
        for s, e in zip(starts, ends):                  # one read per R_1 row that is needed
            lo, hi = int(fs[s]), int(fs[e - 1]) + 1
            out[order[s:e]] = self.span(lo, hi)[fs[s:e] - lo]
        return out


def read_row(V, a1):
    """Stored R_1 row a1 of a Snapshot (one read) or of an array in memory (a view)."""
    if isinstance(V, Snapshot):
        return V.row(a1)
    return np.asarray(V[a1])


def gather(V, flat):
    """Values at stored flat indices of a Snapshot or of an array in memory, in the order given."""
    if isinstance(V, Snapshot):
        return V.gather(flat)
    return np.asarray(V).reshape(-1)[np.asarray(flat, dtype=np.int64).reshape(-1)]
