"""
config.py -- Layer 2, Stage 4.  Grid presets, scheme constants, the six sets, and paths.

Spec: Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md.  Everything here is a constant; no
module in this folder hard-codes a number that lives here.

Conventions resolved against Layer 1's code (decisions doc section 3, [CONFIRM] items):
  * Angles are phi_k = -pi + 2 pi k / n_phi, k = 0 .. n_phi - 1: hj_reachability's periodic linspace
    on [-pi, pi), as Layer 1's grids use.  Same node set as 2 pi k / n_phi for even n_phi.
  * Each pair's R axis holds N_GHOST ghost rows (R < 0) then n_R real rows, R = (i + 1/2) dR,
    the last at R_MAX, as layer1/M5/pole.py's grid.  Ghost rows are ordinary rows during an RK step
    and are overwritten by the mirror after each full step.
  * Layer 1 marches in hj.step calls of 0.25 (reach_avoid.DTAU); the last substep of each call is
    shortened to land on it.  MARCH_INTERVAL reproduces that.
"""

import os

import numpy as np

# ---------------------------------------------------------------------------
# Grids (decisions doc section 2).  name -> (n_R, n_phi); n_psi = n_phi.
# ---------------------------------------------------------------------------

GRIDS = {
    'G20': (21, 22),     # tests only
    'G30': (31, 30),     # reference (hj_reachability, K4) and fallback
    'G42': (41, 42),     # committed production grid
    'G50': (51, 50),     # stretch
}

R_MAX = 12.0             # last real row; Layer 1's R_MAX_DEFAULT
N_GHOST = 3              # pole ghost rows per pair; WENO5 half-width

# ---------------------------------------------------------------------------
# Scheme
# ---------------------------------------------------------------------------

DTYPE = np.float32       # the march is float32 throughout
CFL = 0.75               # hj_reachability SolverSettings default, as Layer 1
CFL_3D_K1 = 0.375        # 3D reference CFL in test K1, so its substeps equal the 6D ones
MARCH_INTERVAL = 0.25    # reach_avoid.DTAU: one hj.step call per interval
TAU_MAX = 6.0
SNAP_TAUS = (2.0, 4.0, 5.0, 6.0)

# Hamiltonian roles (decisions doc section 3).  TEAM: team reaches, team minimizes, bandit
# maximizes (reach-type values).  BANDIT: bandit reaches and minimizes (avoid-type values).
ROLE_TEAM = 0
ROLE_BANDIT = 1

# ---------------------------------------------------------------------------
# The six carried sets (decisions doc section 4): name -> (recipe, type, role)
# ---------------------------------------------------------------------------

SETS = {
    'a':     ('I',   'reach', ROLE_TEAM),
    'ac':    ('I',   'avoid', ROLE_BANDIT),
    'ab':    ('II',  'reach', ROLE_TEAM),
    'abc':   ('II',  'avoid', ROLE_BANDIT),
    'abce':  ('IV',  'avoid', ROLE_BANDIT),
    'abcde': ('V',   'avoid', ROLE_BANDIT),
}


def grid_dims(name):
    """(n_R, n_phi) for a preset name."""
    return GRIDS[name]


def delta(name):
    """Reporting tolerance delta = dR (Layer 1's and Stage 1's rule)."""
    n_R, _ = GRIDS[name]
    return R_MAX / (n_R - 0.5)


# ---------------------------------------------------------------------------
# Paths.  Override with environment variables on PACE.
# ---------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))          # Two_Target_Pursuit_Missile/
LAYER1_M5 = os.path.join(ROOT, 'layer1', 'M5')
LAYER1_COMMON = os.path.join(ROOT, 'layer1', 'common')
STAGE1 = os.path.join(ROOT, 'layer2', 'stage1')

# The continuation field: the M5 pole run Stage 1's fields.py loads (horizon-6 snapshot inside).
M5_OUT = os.environ.get('AE8900_M5_OUT', os.path.join(LAYER1_M5, 'm5_out', 'm5_out_V1_pole'))
M5_FIELD = os.path.join(M5_OUT, 'VRAsnap_101x102_T10_pole.npz')
T_C = 6.0                # continuation horizon read from that file

OUT_ROOT = os.path.expanduser(os.environ.get('AE8900_STAGE4_OUT', '~/scratch/ae8900_layer2_stage4'))


def out_dir(grid, set_name):
    """~/scratch/ae8900_layer2_stage4/<grid>/<set>/ (decisions doc section 7)."""
    return os.path.join(OUT_ROOT, grid, set_name)
