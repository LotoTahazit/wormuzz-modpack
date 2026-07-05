# -*- coding: utf-8 -*-
"""Smart Coach — контекст правила (фаза, танк, признаки)."""
from __future__ import print_function

import BigWorld

PHASE_BATTLE = 'battle'
PHASE_POST = 'postbattle'
PHASE_HANGAR = 'hangar'


class RuleContext(object):
    __slots__ = (
        'phase', 'time', 'tank', 'tank_class', 'dna', 'metrics', 'features',
        'live', 'last_battle', 'progress', 'battles',
    )

    def __init__(self, phase=PHASE_BATTLE, tank=None, tank_class=None, dna=None,
                 metrics=None, features=None, live=None, last_battle=None,
                 progress=None, battles=None, time=None):
        self.phase = phase
        try:
            self.time = time if time is not None else BigWorld.time()
        except Exception:
            self.time = 0.0
        self.tank = tank or {}
        self.tank_class = tank_class or (self.tank.get('class') if self.tank else None)
        self.dna = dna or {}
        self.metrics = metrics or {}
        self.features = features or {}
        self.live = live or {}
        self.last_battle = last_battle or {}
        self.progress = progress or {}
        self.battles = battles or []
