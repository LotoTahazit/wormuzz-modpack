# -*- coding: utf-8 -*-
"""Smart Coach — Tactical Advisor (роли, сетапы, советы)."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach.tactics.tank_roles import get_vehicle_role
from gui.mods.smart_guide.smart_coach.tactics.lineup_analyzer import analyze_lineups
from gui.mods.smart_guide.smart_coach.tactics.tactic_advisor import (
    build_prebattle_advice,
    build_early_advice,
    collect_lineups,
    log_lineup,
    log_player_role,
)

__all__ = (
    'get_vehicle_role',
    'analyze_lineups',
    'build_prebattle_advice',
    'build_early_advice',
    'collect_lineups',
    'log_lineup',
    'log_player_role',
)
