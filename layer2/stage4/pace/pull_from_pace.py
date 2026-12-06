"""
pull_from_pace.py -- copy Stage 4's PACE results to this computer.  Run on the laptop, GlobalProtect VPN on:

    python layer2/stage4/pace/pull_from_pace.py          files new or changed since the last pull
    python layer2/stage4/pace/pull_from_pace.py --all    everything (the first pull: about 3.5 GB)

Where things go (laptop, under layer2/stage4/; both folders are ignored by git):
    data/        a copy of PACE's ~/scratch/ae8900_layer2_stage4/ ($WORK), same subfolders: post/, sims/,
                 accept/, bench/, <grid>/<set>/ (run records), certify_<grid>.json and the test records
                 tests_<kind>_<job>/.  Left on PACE: the solver arrays (*.npy: snapshots, checkpoints,
                 the tau = 0 caches) and the M5 field copy.
    pace/logs/   the SLURM logs, as in the PACE clone.
tests/results/ is for tests run on this computer only.

How: ssh runs this folder's pack_for_laptop.sh on a login node (sent over ssh, so the PACE clone does
not need it; it tars what changed since data/.last_pull), scp copies the tar, and this script unpacks it
here.  Without an ssh key, ssh and scp each ask for the PACE password.
"""
import argparse
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

STAGE4 = Path(__file__).resolve().parents[1]
DATA = STAGE4 / 'data'
LOGS = STAGE4 / 'pace' / 'logs'
STAMP = DATA / '.last_pull'
STAMP_MEMBER = 'data/.last_pull'
PACK = Path(__file__).with_name('pack_for_laptop.sh')
REMOTE_TAR = 'scratch/ae8900_layer2_stage4/.pull/to_laptop.tar'      # relative to the PACE home folder


def last_pull(everything):
    """Seconds since 1970 of the last pull's packing, or 0 for everything."""
    if everything or not STAMP.is_file():
        return 0
    return int(STAMP.read_text().strip())


def pack(remote, since):
    """Run pack_for_laptop.sh on PACE, sent on ssh's stdin (Windows line endings removed)."""
    script = PACK.read_bytes().replace(b'\r\n', b'\n')
    subprocess.run(['ssh', remote, 'bash -s -- %d' % since], input=script, check=True)


def fetch(remote, dest):
    """scp to dest, given by name in its own folder (a Windows path's drive colon would read as a host)."""
    dest = Path(dest)
    subprocess.run(['scp', '%s:%s' % (remote, REMOTE_TAR), dest.name], check=True, cwd=str(dest.parent))


def checked_members(tf):
    """The tar's members, refused unless each is a file or folder under data/ or pace/logs/."""
    out = []
    for m in tf.getmembers():
        p = PurePosixPath(m.name)
        if p.is_absolute() or '..' in p.parts or not (m.isfile() or m.isdir()):
            raise SystemExit('refused: unexpected member %r in the tar' % m.name)
        if p.parts[0] != 'data' and p.parts[:2] != ('pace', 'logs'):
            raise SystemExit('refused: member %r is outside data/ and pace/logs/' % m.name)
        out.append(m)
    return out


def unpack(tar_path):
    """Unpack into layer2/stage4/; the stamp is written last, so a failed unpack is repeated next time.
    Returns (files unpacked, stamp)."""
    with tarfile.open(tar_path) as tf:
        members = checked_members(tf)
        stamp = [m for m in members if m.name == STAMP_MEMBER]
        files = [m for m in members if m.name != STAMP_MEMBER]
        kw = {'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}
        tf.extractall(STAGE4, members=files, **kw)
        value = tf.extractfile(stamp[0]).read().decode().strip() if stamp else None
    if value is not None:
        STAMP.write_text(value + '\n')
    return sum(m.isfile() for m in files), value


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--all', action='store_true', help='copy everything, not only what changed since the last pull')
    ap.add_argument('--user', default='estroup6')
    ap.add_argument('--host', default='login-phoenix.pace.gatech.edu')
    a = ap.parse_args(argv)
    remote = '%s@%s' % (a.user, a.host)
    DATA.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    since = last_pull(a.all)
    print('packing on PACE (%s) ...' % ('everything' if since == 0 else 'changes since the last pull'))
    pack(remote, since)
    fd, tmp = tempfile.mkstemp(suffix='.tar', prefix='ae8900_pull_')
    os.close(fd)
    try:
        print('copying ...')
        fetch(remote, tmp)
        n, _ = unpack(tmp)
    finally:
        os.remove(tmp)
    print('unpacked %d files into %s (data/ and pace/logs/)' % (n, STAGE4))


if __name__ == '__main__':
    sys.exit(main())
