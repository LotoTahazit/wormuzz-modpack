# -*- coding: utf-8 -*-
"""Smart Coach — once_per_battle + короткий cooldown на повтор того же совета."""
from __future__ import print_function


class RuleStateStore(object):
    def __init__(self):
        self._battle_once = set()
        self._last_fire = {}

    def reset_battle(self):
        self._battle_once = set()
        self._last_fire = {}

    def allow(self, rule_id, once_per_battle=False, cooldown=0, now=0.0, **_ignored):
        if once_per_battle and rule_id in self._battle_once:
            return False
        if cooldown and now > 0:
            last = self._last_fire.get(rule_id, 0.0)
            if (now - last) < float(cooldown):
                return False
        return True

    def fire(self, rule_id, once_per_battle=False, cooldown=0, now=0.0, **_ignored):
        if once_per_battle:
            self._battle_once.add(rule_id)
        if cooldown and now > 0:
            self._last_fire[rule_id] = now
