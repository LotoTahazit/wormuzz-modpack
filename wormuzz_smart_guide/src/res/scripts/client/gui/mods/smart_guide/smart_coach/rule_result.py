# -*- coding: utf-8 -*-
"""Smart Coach — RuleResult + Problem (отделение от текста)."""
from __future__ import print_function

MIN_CONFIDENCE = 60

CATEGORIES = (
    'survival', 'position', 'reload', 'support', 'aggression',
    'awareness', 'teamplay',
)


class RuleResult(object):
    __slots__ = (
        'rule_id', 'problem', 'message', 'confidence', 'reasons', 'score',
        'category', 'cooldown', 'once_per_battle', 'priority', 'candidate_sec',
        'tactical_plan', 'minimap_action_required', 'minimap_square',
        'minimap_action_result',
    )

    def __init__(self, message, confidence, reasons=None, score=0, rule_id=None,
                 problem=None, category='awareness', cooldown=180,
                 once_per_battle=False, priority=50, candidate_sec=0,
                 tactical_plan=None, minimap_action_required=False,
                 minimap_square=None, minimap_action_result=None):
        self.rule_id = rule_id
        self.problem = problem
        self.message = message
        self.confidence = int(max(0, min(100, confidence)))
        self.reasons = list(reasons or ())
        self.score = int(score)
        self.category = category
        self.cooldown = int(cooldown)
        self.once_per_battle = bool(once_per_battle)
        self.priority = int(priority)
        self.candidate_sec = float(candidate_sec)
        self.tactical_plan = tactical_plan
        self.minimap_action_required = bool(minimap_action_required)
        self.minimap_square = minimap_square
        self.minimap_action_result = minimap_action_result

    def visible(self, min_conf=None):
        mc = MIN_CONFIDENCE if min_conf is None else min_conf
        return self.confidence >= mc

    def format_text(self, show_confidence=False):
        # reasons в той же фразе — иначе UI рвёт «Почему?» и список по разным блокам
        msg = self.message or u''
        if self.reasons and self.phase_show_reasons():
            why = u', '.join(self.reasons)
            msg = u'%s Почему: %s.' % (msg.rstrip(u'.'), why)
        lines = [msg]
        if show_confidence:
            lines.append(u'Уверенность %d%%' % self.confidence)
        return u'\n'.join(lines)

    def phase_show_reasons(self):
        return True


class Problem(object):
    """Обнаруженная проблема до генерации текста."""
    __slots__ = ('problem', 'confidence', 'reasons', 'score')

    def __init__(self, problem, confidence, reasons=None, score=0):
        self.problem = problem
        self.confidence = int(confidence)
        self.reasons = list(reasons or ())
        self.score = int(score)
