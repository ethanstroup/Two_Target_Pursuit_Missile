"""
plot_stage3.py -- Layer 2, Stage 3.  Criteria section 5's figures, as PDF.

Reads stage3_<grid>.json and stage3_<grid>_slices.npz (run_stage3.py) and writes to the folder it is
launched from:

    stage3_b4_map.pdf        share of bandit headings for which B4 holds, equal ranges, over (R, |Delta|),
                             with the offset-0 boundary |Delta| = 2 arccos(kappa / R) and |Delta| = 2 beta
    stage3_b4_by_delta.pdf   B4 share of the Stage 2 sample by |Delta| and by min(R_1, R_2)
    stage3_mirror_slice.pdf  mirror formation classes in (phi_1, psi_1) at R = 1, 2, 3, 4, 5, 6, 8, 10:
                             in / out / tie / gap seed / gap non-seed, B4 hatched; blank outside Omega

Black and white, Latin Modern where installed (plot_stage2's style).
Usage:  python plot_stage3.py ../stage3_out/stage3_101x102.json
"""

import argparse
import json
import os

import numpy as np

import _paths  # noqa: F401
import plot_stage2 as PS2                       # set_style, INK, GRAY, GRID; sets the Agg backend
import matplotlib.pyplot as plt                  # noqa: E402
from matplotlib.colors import ListedColormap     # noqa: E402
from matplotlib.patches import Patch             # noqa: E402

import slices as SL

R_PANELS = (1, 2, 3, 4, 5, 6, 8, 10)
CLASS_GRAYS = {SL.CLS_IN: '#111111', SL.CLS_OUT: '#4d4d4d', SL.CLS_TIE: '#8c8c8c',
               SL.CLS_SEED: '#bdbdbd', SL.CLS_NONSEED: '#ededed', SL.CLS_B4: '#ffffff'}


def plot_b4_map(m, out):
    R, D = np.asarray(m['R']), np.asarray(m['absDelta_deg'])
    S = np.asarray(m['share'])
    fig, ax = plt.subplots(figsize=(6.0, 3.8))
    dR, dD = R[1] - R[0], D[1] - D[0]
    pc = ax.imshow(S.T, origin='lower', aspect='auto', cmap='Greys', vmin=0, vmax=1, interpolation='nearest',
                   extent=(R[0] - dR / 2, R[-1] + dR / 2, D[0] - dD / 2, D[-1] + dD / 2))
    ax.plot(R, m['boundary_offset0_deg'], color=PS2.INK, lw=1.2,
            label=r'heading along the bisector: $|\Delta|=2\arccos(\kappa/R)$')
    ax.axhline(90.0, color=PS2.INK, lw=0.8, ls='--', label=r'$|\Delta|=2\beta$')
    ax.set_xlabel(r'$R_1=R_2$')
    ax.set_ylabel(r'$|\Delta|$ (deg)')
    cb = fig.colorbar(pc, ax=ax)
    cb.set_label('share of bandit headings with B4')
    PS2.legend_above(ax)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_b4_bins(loc, out):
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.2))
    for ax, key, xlabel in ((axs[0], 'by_absDelta', r'$|\Delta|$ (deg)'), (axs[1], 'by_Rmin', r'$\min(R_1,R_2)$')):
        b = loc[key]
        mid = [(r['lo'] + r['hi']) / 2 for r in b]
        w = b[0]['hi'] - b[0]['lo']
        sh = [r['share'] if r['share'] is not None else 0.0 for r in b]
        ax.bar(mid, sh, w * 0.85, color=PS2.INK, zorder=3)
        ax.yaxis.grid(True, color=PS2.GRID, linewidth=0.5, zorder=0)
        ax.set_xlabel(xlabel)
        ax.set_ylabel('share with B4')
        ax.set_ylim(0, 1)
    axs[0].axvline(90.0, color=PS2.GRAY, lw=0.8, ls='--')
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def slice_panels(z):
    """Class images per panel R: (R row used, phi_1 axis deg, psi_1 axis deg, image with -1 outside Omega)."""
    y, cls, n = z['y'].astype(float), z['mirror_class'], int(z['n_phi'])
    dphi = 2 * np.pi / n
    j = np.rint((y[:, 1] + np.pi) / dphi).astype(int) % n
    k = np.rint((y[:, 2] + np.pi) / dphi).astype(int) % n
    rows = np.unique(y[:, 0])
    ang = np.degrees(-np.pi + np.arange(n) * dphi)
    out = []
    for Rp in R_PANELS:
        r = rows[np.argmin(np.abs(rows - Rp))]
        sel = np.abs(y[:, 0] - r) < 1e-6
        img = np.full((n, n), -1, int)
        img[k[sel], j[sel]] = cls[sel]
        out.append((r, ang, img))
    return out


def plot_mirror(z, out):
    cmap = ListedColormap(['#ffffff'] + [CLASS_GRAYS[c] for c in range(len(SL.CLS_NAMES))])
    fig, axs = plt.subplots(2, 4, figsize=(9.0, 5.2), sharex=True, sharey=True)
    for ax, (r, ang, img) in zip(axs.ravel(), slice_panels(z)):
        step = ang[1] - ang[0]
        ext = (ang[0] - step / 2, ang[-1] + step / 2, ang[0] - step / 2, ang[-1] + step / 2)
        ax.imshow(img + 1, origin='lower', extent=ext, cmap=cmap, vmin=-0.5, vmax=len(SL.CLS_NAMES) + 0.5,
                  interpolation='nearest')
        b4 = (img == SL.CLS_B4).astype(float)
        if b4.any():
            ax.contourf(ang, ang, b4, levels=[0.5, 1.5], colors='none', hatches=['////'])
        ax.set_xlim(-180, 180)
        ax.set_ylim(-180, 180)
        ax.set_title(r'$R=%.2f$' % r, fontsize=9)
        ax.set_xticks([-180, -90, 0, 90, 180])
        ax.set_yticks([-180, -90, 0, 90, 180])
    for ax in axs[-1]:
        ax.set_xlabel(r'$\phi_1$ (deg)')
    for ax in axs[:, 0]:
        ax.set_ylabel(r'$\psi_1$ (deg)')
    handles = [Patch(facecolor=CLASS_GRAYS[c], edgecolor='#777777', label=SL.CLS_NAMES[c],
                     hatch='////' if c == SL.CLS_B4 else None) for c in range(len(SL.CLS_NAMES))]
    fig.legend(handles=handles, loc='lower center', ncol=6, frameon=False, fontsize=8)
    fig.suptitle(r'Mirror formation $x_Q=(y,Rf\,y)$, $\{a,b\}$ at $\tau=%g$' % float(z['tau']), fontsize=10)
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    fig.savefig(out)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 3 figures.')
    ap.add_argument('json')
    a = ap.parse_args()
    PS2.set_style()
    rec = json.load(open(a.json))
    z = np.load(a.json[:-len('.json')] + '_slices.npz')
    plot_b4_map(rec['b4_map'], 'stage3_b4_map.pdf')
    if 'b4_location' in rec:
        plot_b4_bins(rec['b4_location'], 'stage3_b4_by_delta.pdf')
    plot_mirror(z, 'stage3_mirror_slice.pdf')
    print('wrote stage3_b4_map.pdf, stage3_b4_by_delta.pdf, stage3_mirror_slice.pdf in %s' % os.getcwd())


if __name__ == '__main__':
    main()
