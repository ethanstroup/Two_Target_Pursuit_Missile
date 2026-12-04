"""
plot_stage2.py -- Layer 2, Stage 2.  The location histograms of criteria section 3, as PDF.

Reads a stage2_<grid>.json and writes one PDF per feature to the folder it is launched from:
the {a,b} gap G_ab against the whole sample, as shares per bin, at tau = 6 (of record) unless
--tau says otherwise.  Black and white, Latin Modern where installed.

Usage:  python plot_stage2.py ../stage2_out/stage2_101x102.json [--tau 6] [--pop G_ab]
"""

import argparse
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib import font_manager                   # noqa: E402

INK, GRAY, GRID = '#111111', '#9a9a9a', '#dddddd'
LABELS = {'R1': r'$R_1$', 'Rmin': r'$\min(R_1,R_2)$', 'Rmax': r'$\max(R_1,R_2)$',
          'absDelta_deg': r'$|\Delta|$ (deg)', 'dQ': r'$d_Q$ (coarse cells)',
          'm': r'$|U_1-U_2|/\delta$', 'rho': r'$\rho^*$'}
POP_NAMES = {'G_ab': r'$\{a,b\}$ gap', 'G_a_V': r'$\{a\}$ gap, $\tilde V>\delta$',
             'G_a_P': r'$\{a\}$ gap, partner part', 'G_ac': r'$\{a,c\}$ gap', 'G_abc': r'$\{a,b,c\}$ gap'}


def set_style():
    names = {f.name for f in font_manager.fontManager.ttflist}
    family = 'Latin Modern Roman' if 'Latin Modern Roman' in names else 'serif'
    plt.rcParams.update({'font.family': family, 'mathtext.fontset': 'cm', 'font.size': 10,
                         'axes.edgecolor': '#555555', 'axes.linewidth': 0.6,
                         'xtick.color': '#333333', 'ytick.color': '#333333',
                         'axes.spines.top': False, 'axes.spines.right': False})


def shares(h):
    c = np.asarray(h['counts'], float)
    return c / max(c.sum(), 1.0)


def bar_pair(ax, labels, pop, ref, pop_name):
    """Population as solid bars, the whole sample as gray outlines, side by side per bin."""
    k = np.arange(len(labels))
    w = 0.4
    ax.bar(k - w / 2, pop, w, color=INK, label=pop_name, zorder=3)
    ax.bar(k + w / 2, ref, w, facecolor='white', edgecolor=GRAY, linewidth=1.0,
           label='all sampled states', zorder=3)
    ax.set_xticks(k)
    ax.set_xticklabels(labels, rotation=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    ax.set_ylabel('share of population')
    legend_above(ax)
    if len(labels) > 6:
        plt.setp(ax.get_xticklabels(), rotation=30, ha='right')


def legend_above(ax):
    ax.legend(frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=9)


def edge_labels(edges):
    fmt = lambda e: r'$\infty$' if np.isinf(e) else ('%g' % e)
    return ['%s–%s' % (fmt(a), fmt(b)) for a, b in zip(edges[:-1], edges[1:])]


def plot_feature(loc, key, pop, title, out):
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    if key == 'rho':
        p, r = loc[pop]['rho'], loc['all']['rho']
        pc = np.concatenate([[p['zero']], p['counts']]).astype(float)
        rc = np.concatenate([[r['zero']], r['counts']]).astype(float)
        labels = ['0'] + edge_labels(p['edges'])
        bar_pair(ax, labels, pc / max(pc.sum(), 1), rc / max(rc.sum(), 1), POP_NAMES.get(pop, pop))
    elif len(loc[pop][key]['counts']) > 12:
        e = np.asarray(loc[pop][key]['edges'])
        mid, width = 0.5 * (e[:-1] + e[1:]), np.diff(e)
        ax.bar(mid, shares(loc[pop][key]), width * 0.9, color=INK, label=POP_NAMES.get(pop, pop), zorder=3)
        ax.step(e, np.r_[shares(loc['all'][key]), shares(loc['all'][key])[-1]], where='post',
                color=GRAY, linewidth=1.2, label='all sampled states', zorder=4)
        ax.yaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
        ax.set_ylabel('share of population')
        legend_above(ax)
        if key == 'absDelta_deg':
            ax.axvline(90.0, color=INK, linewidth=0.8, linestyle=(0, (3, 2)))
            ax.text(91.5, ax.get_ylim()[1] * 0.92, r'$2\beta$', fontsize=9)
    else:
        labels = edge_labels(loc[pop][key]['edges'])
        bar_pair(ax, labels, shares(loc[pop][key]), shares(loc['all'][key]), POP_NAMES.get(pop, pop))
    ax.set_xlabel(LABELS.get(key, key))
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_joint(loc, pop, title, out):
    h = np.asarray(loc[pop]['R1R2']['counts'], float)
    e = np.asarray(loc[pop]['R1R2']['edges'])
    fig, ax = plt.subplots(figsize=(4.2, 3.6))
    im = ax.pcolormesh(e, e, (h / max(h.sum(), 1)).T, cmap='Greys', shading='flat')
    ax.set_xlabel(r'$R_1$')
    ax.set_ylabel(r'$R_2$')
    ax.set_aspect('equal')
    fig.colorbar(im, ax=ax, label='share of population')
    ax.set_title(title, fontsize=11)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description='Stage 2 location histograms.')
    ap.add_argument('json')
    ap.add_argument('--tau', type=float, default=6.0)
    ap.add_argument('--pop', default='G_ab')
    a = ap.parse_args()
    rec = json.load(open(a.json))
    loc = rec['location']['tau=%g' % a.tau]
    set_style()
    stem = 'stage2_%s_tau%g_%s' % (rec['grid'], a.tau, a.pop)
    name = POP_NAMES.get(a.pop, a.pop)
    for key in ('Rmin', 'Rmax', 'absDelta_deg', 'dQ', 'm', 'rho'):
        plot_feature(loc, key, a.pop, '%s by %s, $\\tau=%g$' % (name, LABELS[key], a.tau),
                     os.path.join(os.getcwd(), '%s_%s.pdf' % (stem, key)))
    plot_joint(loc, a.pop, '%s by range, $\\tau=%g$' % (name, a.tau), os.path.join(os.getcwd(), '%s_R1R2.pdf' % stem))
    print('wrote %s_*.pdf to %s' % (stem, os.getcwd()))


if __name__ == '__main__':
    main()
