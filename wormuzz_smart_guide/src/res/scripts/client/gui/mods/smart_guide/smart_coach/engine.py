# -*- coding: utf-8 -*-
"""Smart Coach — единый Rule Engine."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import advice, meta_rules, rule_registry, settings
from gui.mods.smart_guide.smart_coach import advice_arbiter, advice_trace
from gui.mods.smart_guide.smart_coach import situation_snapshot, trigger_registry
from gui.mods.smart_guide.smart_coach.rule_context import PHASE_BATTLE, PHASE_POST
from gui.mods.smart_guide.smart_coach.rule_state import RuleStateStore

_engine = None


def _skip_log(rule_id, reason):
    if settings.debug_rules():
        common.info('[SmartCoach][rule] skipped rule=%s reason=%s' % (rule_id, reason))


def _dry_candidate(res):
    common.info(
        '[SmartCoach][dry] candidate rule=%s priority=%d confidence=%d'
        % (res.rule_id or '?', res.priority, res.confidence)
    )


def _dry_winner(rule_id):
    common.info(
        '[SmartCoach][dry] winner rule=%s result=would_show reason=dry_run' % rule_id
    )


def _dry_suppressed(rule_id):
    common.info(
        '[SmartCoach][dry] suppressed rule=%s reason=lower_priority' % rule_id
    )


class RuleEngine(object):
    def __init__(self):
        self._state = RuleStateStore()

    def reset_battle(self):
        self._state.reset_battle()
        advice_arbiter.reset_battle()
        situation_snapshot.reset_battle()
        advice_trace.reset_battle()

    def _run_battle(self, ctx, triggers, now, dry, dbg):
        trace_id = advice_trace.begin_cycle(ctx)
        snapshot = situation_snapshot.build_snapshot(ctx, trace_id=trace_id)
        raw = trigger_registry.collect_candidates(snapshot)
        advice_trace.record_candidates(len(raw))
        raw = trigger_registry.filter_stable(raw)
        raw = trigger_registry.filter_categories(raw)

        allowed = []
        for cand in raw:
            key = cand.get('cooldown_key') or cand['problem_id']
            if self._state.allow(
                    key, cand.get('once_per_battle', False),
                    cooldown=cand.get('cooldown', 45), now=now):
                allowed.append(cand)

        arb_ready = trigger_registry.consistency_filter(allowed, ctx)

        if dbg:
            trig_list = u','.join(sorted(triggers)) if triggers else u'none'
            common.log_info('[SmartCoach][battle] triggers active=%s' % trig_list)
            common.log_info(
                '[SmartCoach][battle] snapshot candidates=%d after_consistency=%d' % (
                    len(raw), len(arb_ready)))

        if dry:
            for c in arb_ready:
                res = c.get('_res')
                if res:
                    _dry_candidate(res)
            if arb_ready:
                top = arb_ready[0].get('_res')
                _dry_winner(top.rule_id if top else '?')
                for c in arb_ready[1:]:
                    r = c.get('_res')
                    if r:
                        _dry_suppressed(r.rule_id or '?')
            advice_trace.end_cycle(reason='dry_run')
            return []

        arb_ctx = advice_arbiter.make_context(ctx)
        picked, arb_reason = advice_arbiter.choose_best_advice(arb_ready, arb_ctx)
        try:
            from gui.mods.smart_guide.smart_coach import battle_diagnostics as bd
            sel_n = 1 if picked else 0
            blk = 'all_blocked' if (allowed and not arb_ready) else (
                'no_candidates' if not raw else (
                    arb_reason if not picked else 'selected'))
            bd.record_cycle(
                len(raw), len(allowed), len(arb_ready), sel_n,
                blk, arb_reason if not picked else '', '')
        except Exception:
            pass
        if not picked:
            if dbg and raw:
                common.log_info(
                    '[SmartCoach][battle] arbiter none reason=%s' % arb_reason)
            advice_trace.end_cycle(reason=arb_reason)
            return []

        winner_res = picked.get('_res')
        winner_rd = picked.get('_rd')
        if winner_rd and winner_res:
            self._state.fire(
                winner_rd.rule_id, winner_rd.once_per_battle,
                cooldown=winner_rd.cooldown, now=now)
            advice_arbiter.record_shown(picked, now)
        advice_trace.end_cycle(selected=picked.get('problem_id') or '?')
        return [winner_res] if winner_res else []

    def _run_post(self, ctx, triggers, now, dry, dbg):
        min_conf = settings.min_confidence()
        ready = []

        for rd in rule_registry.get_rules():
            if not rd.enabled:
                _skip_log(rd.rule_id, 'rule_disabled')
                continue
            if PHASE_POST not in rd.phases:
                _skip_log(rd.rule_id, 'phase_mismatch')
                continue
            if rd.triggers and triggers.isdisjoint(rd.triggers):
                _skip_log(rd.rule_id, 'trigger_mismatch')
                continue
            prob = rd.fn(ctx)
            if prob is None:
                continue
            if not self._state.allow(rd.rule_id, rd.once_per_battle, cooldown=rd.cooldown, now=now):
                continue
            if not settings.is_category_enabled(rd.category):
                continue
            res = advice.generate(
                prob.problem, ctx, prob.confidence, prob.reasons, prob.score,
                rule_id=rd.rule_id, category=rd.category, cooldown=rd.cooldown,
                once_per_battle=rd.once_per_battle, priority=rd.priority,
                candidate_sec=rd.candidate_sec,
            )
            if not res.visible(min_conf):
                continue
            ready.append((rd, res))

        results = [res for _, res in ready]
        results.sort(key=lambda r: -r.priority)
        results = meta_rules.apply(results)

        if dry:
            for res in results:
                _dry_candidate(res)
            if results:
                _dry_winner(results[0].rule_id or '?')
            return []

        for rd, res in ready:
            self._state.fire(rd.rule_id, rd.once_per_battle, cooldown=rd.cooldown, now=now)
        meta_rules.record(results)
        return results

    def run(self, ctx, triggers=None):
        if not settings.enabled():
            return []
        triggers = set(triggers or ())
        now = ctx.time
        phase = ctx.phase
        if phase == PHASE_BATTLE and not settings.battle_hints():
            return []
        if phase == PHASE_POST and not settings.postbattle_analysis():
            return []
        dry = settings.dry_run()
        dbg = settings.debug_rules() and phase == PHASE_BATTLE

        if phase == PHASE_BATTLE:
            return self._run_battle(ctx, triggers, now, dry, dbg)
        return self._run_post(ctx, triggers, now, dry, dbg)


def instance():
    global _engine
    if _engine is None:
        _engine = RuleEngine()
    return _engine
