"""
_stage1.py -- Layer 2, Stage 2.  Puts layer2/stage1 on the import path, so Stage 2 reuses Stage 1's
modules (fields, flags, certify, sample, checks, sim2v1, spot) instead of copying them.
"""

import os
import sys

STAGE1 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stage1'))
if STAGE1 not in sys.path:
    sys.path.insert(0, STAGE1)
