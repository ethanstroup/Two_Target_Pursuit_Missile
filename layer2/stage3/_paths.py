"""
_paths.py -- Layer 2, Stage 3.  Puts layer2/stage1 and layer2/stage2 on the import path, so Stage 3
reuses their modules (fields, flags, certify, checks, sim2v1, spot; derivs, seed, features, gap,
run_stage2) instead of copying them.  Stage 3 builds only on Stages 1 and 2.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE1 = os.path.normpath(os.path.join(HERE, '..', 'stage1'))
STAGE2 = os.path.normpath(os.path.join(HERE, '..', 'stage2'))
for _p in (STAGE2, STAGE1):
    if _p not in sys.path:
        sys.path.insert(0, _p)
