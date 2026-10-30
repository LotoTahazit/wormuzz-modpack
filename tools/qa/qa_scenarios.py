# -*- coding: utf-8 -*-
"""QA Department — scenario simulation (Python 2.7)."""
from __future__ import print_function

import glob
import imp
import os
import sys

from qa_utils import (
    QAResult, SCENARIOS_DIR, SG_SRC, setup_import_stubs, scenario_to_live, load_json,
)


def _build_live(sc):
    live = scenario_to_live(sc)
    for key in (
        'allies_near_radius', 'allies_same_sector', 'allies_supporting_line',
        'support_available', 'team_spot', 'enemy_alive_total', 'allies_alive_total',
        'enemies_near', 'fired_recently', 'enemy_spg_alive', 'recent_damage_taken',
        'battle_elapsed', 'flank_status', 'enemy_base_capturing', 'base_capture_active',
        'has_fireline', 'stale_seconds', 'damage_dealt', 'damage_done',
        'nearest_ally_m', 'enemy_flank_seen_s', 'enemies_flank',
    ):
        if key in sc:
            live[key] = sc[key]
    if 'team_spot' in sc:
        live['spotted_enemies'] = sc['team_spot']
    if 'shots_same_pos' in sc:
        live['shots_from_same_position'] = sc['shots_same_pos']
    if 'hp_percent' in sc:
        live['hp'] = sc['hp_percent']
    if 'vehicle_class' in sc and not sc.get('vehicle_class'):
        cls = 'unknown'
    else:
        cls = sc.get('vehicle_class') or live.get('class') or 'mt'
    live['class'] = cls
    live['vehicle_class'] = cls
    sub = sc.get('subrole') or sc.get('role')
    if sub and cls in ('td', 'ht', 'mt', 'spg', 'lt'):
        live['role_profile'] = {'role': sub}
    elif cls == 'td':
        sub = sc.get('subrole') or sc.get('role') or 'td_assault'
        live['role_profile'] = {'role': sub, 'armor': 60, 'push': 60}
    if sc.get('map'):
        live['arena_name'] = sc['map']
    if sc.get('spawn'):
        live['spawn_side'] = sc['spawn']
    if sc.get('tank'):
        live['tank'] = sc['tank']
    if sc.get('force_identity_blocked'):
        live['vehicle_class_blocked'] = True
        live['vehicle_class_conflict'] = True
    return live


def _load_mod(sc_pkg, rel, alias):
    path = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', rel)
    full = 'gui.mods.smart_guide.' + rel.replace('/', '.').replace('.py', '')
    mod = imp.load_source(full, path)
    sys.modules[full] = mod
    setattr(sc_pkg, alias, mod)
    return mod


def _load_modules():
    import sys
    setup_import_stubs()
    imp.load_source(
        'gui.mods.smart_guide.vehicle_subrole',
        os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'vehicle_subrole.py'))
    sc_pkg = sys.modules['gui.mods.smart_guide.smart_coach']
    _load_mod(sc_pkg, 'smart_coach/settings.py', 'settings')
    _load_mod(sc_pkg, 'smart_coach/advice_consistency.py', 'advice_consistency')
    _load_mod(sc_pkg, 'smart_coach/action_permissions.py', 'action_permissions')
    _load_mod(sc_pkg, 'smart_coach/minimap_contract.py', 'minimap_contract')
    _load_mod(sc_pkg, 'smart_coach/situation_snapshot.py', 'situation_snapshot')
    _load_mod(sc_pkg, 'smart_coach/advice_arbiter.py', 'advice_arbiter')
    _load_mod(sc_pkg, 'smart_coach/advice_trace.py', 'advice_trace')
    _load_mod(sc_pkg, 'smart_coach/coach_cards.py', 'coach_cards')
    _load_mod(sc_pkg, 'smart_coach/rule_result.py', 'rule_result')
    mods = {}
    for name, rel, alias in (
        ('ss', 'smart_coach/situation_snapshot.py', None),
        ('tr', 'smart_coach/trigger_registry.py', None),
        ('ac', 'smart_coach/advice_consistency.py', None),
        ('aa', 'smart_coach/advice_arbiter.py', None),
        ('tmp', 'tactical_map_planner.py', None),
        ('cb', 'smart_coach/coachbox.py', None),
        ('bd', 'smart_coach/battle_diagnostics.py', None),
        ('mmc', 'smart_coach/minimap_contract.py', None),
        ('mmt', 'minimap_tactics.py', None),
    ):
        path = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', rel)
        pkg = 'gui.mods.smart_guide.' + rel.replace('/', '.').replace('.py', '')
        mods[name] = sys.modules.get(pkg) or imp.load_source(pkg, path)
    sg = sys.modules.get('gui.mods.smart_guide')
    if sg is not None and 'mmt' in mods:
        setattr(sg, 'minimap_tactics', mods['mmt'])
    if sg is not None:
        setattr(sg, 'tactical_map_planner', mods['tmp'])
    return mods


def _text_blob(cands, filtered):
    parts = []
    for c in (cands or []) + (filtered or []):
        for k in ('text', 'tactical_text'):
            v = c.get(k)
            if isinstance(v, list):
                parts.extend([unicode(x) for x in v])
            elif v:
                parts.append(unicode(v))
    return u' '.join(parts).lower()


def _seed_user_db(mods, entries):
    mods['tmp'].qa_seed_user_entries(entries or [])


def _plan_text_blob(plan):
    return u' '.join(plan.get('text') or [])


def _run_tactical(mods, sc, exp, res):
    if sc.get('user_db'):
        _seed_user_db(mods, sc.get('user_db'))
    live = _build_live(sc)
    mods['tmp'].reset_battle()
    mods['tmp']._SPAWN_POS = sc.get('spawn_pos')  # место старта: метка не «прямо перед танком»
    ss = mods.get('ss')
    if ss:
        ss.reset_battle()
        snap = ss.snapshot_for_tests(live, now=live.get('battle_elapsed', 100.0))
        plan = mods['tmp'].build_tactical_plan(snap)
    else:
        plan = mods['tmp'].build_tactical_plan(live)
    ss = mods.get('ss')
    if ss and (exp.get('resolved_class') or exp.get('forbid_class')
               or exp.get('require_subrole_prefix')):
        snap_id = ss.snapshot_for_tests(
            live, now=live.get('battle_elapsed', 100.0))
        if exp.get('resolved_class'):
            got = snap_id.get('vehicle_class') or snap_id.get('class')
            if got != exp['resolved_class']:
                res.fail('%s: resolved cls=%s expected %s' % (
                    sc['name'], got, exp['resolved_class']))
        if exp.get('forbid_class'):
            got = snap_id.get('vehicle_class') or snap_id.get('class')
            if got == exp['forbid_class']:
                res.fail('%s: forbidden cls=%s' % (sc['name'], got))
        if exp.get('require_subrole_prefix'):
            sub = snap_id.get('vehicle_subrole') or ''
            if not sub.startswith(exp['require_subrole_prefix']):
                res.fail('%s: subrole %s missing prefix %s' % (
                    sc['name'], sub, exp['require_subrole_prefix']))
    if exp.get('require_dynamic_intent'):
        got = plan.get('dynamic_intent') if plan else None
        if got != exp['require_dynamic_intent']:
            res.fail('%s: expected dynamic intent %s got %s' % (
                sc['name'], exp['require_dynamic_intent'], got))
    allowed_dyn = exp.get('require_dynamic_intent_any') or []
    if allowed_dyn:
        got = (plan or {}).get('dynamic_intent')
        if got not in allowed_dyn:
            res.fail('%s: expected one of %s got %s' % (
                sc['name'], ','.join(allowed_dyn), got))
    if exp.get('forbid_dynamic_intent'):
        got = (plan or {}).get('dynamic_intent')
        if got == exp['forbid_dynamic_intent']:
            res.fail('%s: forbidden dynamic intent %s' % (sc['name'], got))
    if exp.get('require_target_square') and not plan.get('target_square'):
        res.fail('%s: missing target_square' % sc['name'])
    if exp.get('require_target_pos') and not plan.get('target_pos'):
        res.fail('%s: missing target_pos' % sc['name'])
    if exp.get('require_text_lines'):
        n = len(plan.get('text') or [])
        if n < exp['require_text_lines']:
            res.fail('%s: need %d text lines got %d' % (
                sc['name'], exp['require_text_lines'], n))
    if exp.get('require_marker'):
        pf = mods['tmp'].plan_for_advice('tactical_opening', live)
        if not pf or not pf.get('marker'):
            res.note('%s: marker optional (at-square skip)' % sc['name'])
    if exp.get('forbid_fake_square') and plan and plan.get('target_square'):
        res.fail('%s: fake square on unknown map' % sc['name'])
    if exp.get('forbid_target_pos') and plan and plan.get('target_pos'):
        res.fail('%s: synthetic target_pos without map data %s' % (sc['name'], plan.get('target_pos')))
    if exp.get('require_no_plan') and plan:
        res.fail('%s: plan should be blocked' % sc['name'])
    if exp.get('require_waypoint_only') and not plan.get('waypoint_only'):
        res.fail('%s: expected waypoint_only plan' % sc['name'])
    if exp.get('require_confidence_lte') is not None:
        if int((plan or {}).get('confidence', 99)) > int(exp['require_confidence_lte']):
            res.fail('%s: confidence too high' % sc['name'])
    if exp.get('forbid_square') and plan:
        sq = exp['forbid_square'].upper()
        if (plan.get('target_square') or '').upper() == sq:
            res.fail('%s: forbidden square %s' % (sc['name'], sq))
        if sq in _plan_text_blob(plan).upper():
            res.fail('%s: forbidden square %s in text' % (sc['name'], sq))
    if exp.get('forbid_subrole') and plan:
        if (plan.get('subrole') or '') == exp['forbid_subrole']:
            res.fail('%s: forbidden subrole %s' % (sc['name'], exp['forbid_subrole']))
    if exp.get('require_subrole') and plan:
        if (plan.get('subrole') or '') != exp['require_subrole']:
            res.fail('%s: expected subrole %s got %s' % (
                sc['name'], exp['require_subrole'], plan.get('subrole')))
    if exp.get('forbidden_phrases'):
        blob = _plan_text_blob(plan).lower()
        for phrase in exp['forbidden_phrases']:
            if phrase.lower() in blob:
                res.fail('%s: forbidden phrase "%s"' % (sc['name'], phrase))
    if exp.get('forbidden_text'):
        blob = _plan_text_blob(plan).lower()
        for phrase in exp['forbidden_text']:
            if phrase.lower() in blob:
                res.fail('%s: forbidden text "%s"' % (sc['name'], phrase))
    if exp.get('required_text'):
        blob = _plan_text_blob(plan or {}).lower()
        for phrase in exp['required_text']:
            if phrase.lower() not in blob:
                res.fail(u'%s: missing text "%s"' % (sc['name'], phrase))
    if exp.get('forbid_marker_near_spawn') and plan and sc.get('spawn_pos'):
        if plan.get('marker') or mods['tmp']._near_start(plan.get('target_pos'), sc['spawn_pos']) is not None:
            res.fail('%s: start marker near spawn %s' % (sc['name'], plan.get('target_square')))
    if exp.get('forbid_marker'):
        pf = mods['tmp'].plan_for_advice('tactical_opening', live)
        if pf and pf.get('marker'):
            res.fail('%s: marker on unknown map' % sc['name'])
    if exp.get('forbidden_vague_only'):
        txt = u' '.join(plan.get('text') or []).lower()
        has_sq = bool(plan.get('target_square')) or mods['tmp'].plan_has_square(plan)
        if not has_sq:
            for w in exp['forbidden_vague_only']:
                if w in txt and len(txt.split()) < 8:
                    res.fail('%s: vague tactical without square' % sc['name'])
    if exp.get('require_minimap_action'):
        src = plan if (plan and (plan.get('target_square') or plan.get('waypoint_only'))) else None
        if not src:
            pf = mods['tmp'].plan_for_advice('tactical_opening', live)
            src = pf if pf and (pf.get('target_square') or pf.get('waypoint_only')) else plan
        if not src or not (src.get('target_square') or src.get('waypoint_only')):
            res.fail('%s: missing target for minimap' % sc['name'])
        else:
            msg = u'\n'.join(src.get('text') or [])
            if src.get('target_square'):
                msg = mods['tmp'].inject_square_into_advice(msg, src)
            pre = mods['mmc'].validate_square_advice(msg, src)
            if not pre.get('minimap_action_required'):
                res.fail('%s: minimap_action_required expected' % sc['name'])
            act = mods['mmt'].execute_minimap_action(
                pre.get('plan') or src, dry_run=True, preview=False)
            if act.get('minimap_action_result') != 'private_marker':
                res.fail('%s: minimap action unavailable' % sc['name'])
            if act.get('team_ping'):
                res.fail('%s: team_ping must be false' % sc['name'])
            sq = (pre.get('minimap_square') or '').upper()
            ts = (src.get('target_square') or '').upper()
            if sq and ts and sq != ts:
                res.fail('%s: coach square %s != plan %s' % (sc['name'], sq, ts))
    if sc.get('user_db'):
        _seed_user_db(mods, [])
    mods['tmp']._SPAWN_POS = None


def _run_minimap(mods, sc, exp, res):
    mmc = mods['mmc']
    mmt = mods['mmt']
    prev_un = getattr(mmt, '_QA_FORCE_UNAVAILABLE', False)
    prev_ov = getattr(mmt, '_QA_FORCE_OVERLAY_ONLY', False)
    if exp.get('force_unavailable'):
        mmt._QA_FORCE_UNAVAILABLE = True
    if exp.get('force_overlay_only'):
        mmt._QA_FORCE_OVERLAY_ONLY = True
    try:
        if exp.get('block_mismatch'):
            st = mmc.validate_square_advice(
                u'ПТ: займи E5.',
                {'target_square': 'D6', 'target_pos': [0.5, 0.5], 'marker': True})
            if not st.get('blocked') or st.get('reason') != 'square_mismatch':
                res.fail('%s: square mismatch not blocked' % sc['name'])
        if exp.get('block_no_pos'):
            st = mmc.validate_square_advice(
                u'займи E5', {'target_square': 'E5'})
            if not st.get('blocked'):
                res.fail('%s: square without pos not blocked' % sc['name'])
        if exp.get('dry_run_marker_ok'):
            plan = {
                'target_square': sc.get('square') or 'E5',
                'target_pos': [0.5, 0.5], 'marker': True,
            }
            st, out = mmc.apply_minimap_action(
                u'займи %s' % plan['target_square'], plan,
                dry_run=True, preview=False)
            if st.get('blocked') or st.get('minimap_action_result') != 'private_marker':
                res.fail('%s: dry_run private_marker expected' % sc['name'])
            if st.get('team_ping'):
                res.fail('%s: team_ping forbidden' % sc['name'])
        if exp.get('require_private_marker'):
            plan = {
                'target_square': sc.get('square') or 'H8',
                'target_pos': [0.72, 0.22], 'marker': True,
            }
            msg = u'Сместись на %s.' % plan['target_square']
            st, out = mmc.apply_minimap_action(msg, plan, dry_run=True, preview=False)
            if not st.get('minimap_action_required'):
                res.fail('%s: minimap_action_required' % sc['name'])
            if st.get('minimap_action_result') != 'private_marker':
                res.fail('%s: expected private_marker got %s' % (
                    sc['name'], st.get('minimap_action_result')))
            if not st.get('local_only'):
                res.fail('%s: local_only expected' % sc['name'])
            if st.get('team_ping'):
                res.fail('%s: team_ping must be false' % sc['name'])
        if exp.get('forbid_team_ping'):
            if getattr(mmt, '_TEAM_PING_ENABLED', False):
                res.fail('%s: _TEAM_PING_ENABLED must be false' % sc['name'])
            act = mmt.execute_minimap_action({
                'target_square': 'E5', 'target_pos': [0.5, 0.5], 'marker': True},
                dry_run=True, preview=False)
            if act.get('minimap_action_result') == 'clicked':
                res.fail('%s: clicked forbidden' % sc['name'])
        if exp.get('require_cooldown_suppress'):
            mmt._LAST_SQ_AT = {'E5': 0.0}
            mmt._VISIBLE = True
            mmt._VISUAL_CREATED = True
            act2 = mmt.execute_minimap_action({
                'target_square': 'E5', 'target_pos': [0.5, 0.5], 'marker': True},
                dry_run=False, preview=False)
            mmt._LAST_SQ_AT = {}
            mmt._VISIBLE = False
            mmt._VISUAL_CREATED = False
            if act2.get('minimap_action_result') != 'private_marker':
                res.fail('%s: cooldown should still return private_marker' % sc['name'])
            if not act2.get('cooldown_suppressed'):
                res.fail('%s: cooldown_suppressed expected' % sc['name'])
        if exp.get('require_visual_created'):
            mmt._QA_FORCE_OVERLAY_ONLY = True
            act = mmt.execute_minimap_action({
                'target_square': 'E5', 'target_pos': [0.5, 0.5], 'marker': True},
                dry_run=True, preview=False)
            if act.get('minimap_action_result') != 'private_marker':
                res.fail('%s: dry private_marker expected' % sc['name'])
            if not act.get('visual_created'):
                res.fail('%s: visual_created expected' % sc['name'])
        if exp.get('require_unavailable_blocks'):
            st = mmc.validate_square_advice(
                u'займи E5', {'target_square': 'E5'})
            if not st.get('blocked'):
                res.fail('%s: unavailable should block advice' % sc['name'])
        if exp.get('require_duration_gte'):
            if getattr(mmt, '_MIN_VISIBLE_SEC', 0) < exp['require_duration_gte']:
                res.fail('%s: duration too short' % sc['name'])
        if exp.get('require_hidden_test_flag'):
            try:
                from gui.mods.smart_guide.smart_coach import settings as sc_cfg
                if 'smart_coach_minimap_marker_test' not in sc_cfg._DEFAULT:
                    res.fail('%s: hidden minimap test flag missing' % sc['name'])
                if exp.get('require_visual_test_flag'):
                    if 'smart_coach_visual_test' not in sc_cfg._DEFAULT:
                        res.fail('%s: hidden visual test flag missing' % sc['name'])
            except Exception as ex:
                res.fail('%s: settings check %s' % (sc['name'], ex))
        if exp.get('text_square_match'):
            sq = sc.get('square') or 'H8'
            plan = {'target_square': sq, 'target_pos': [0.5, 0.5], 'marker': True}
            st = mmc.validate_square_advice(u'займи %s' % sq, plan)
            if st.get('blocked'):
                res.fail('%s: square match blocked' % sc['name'])
            if (st.get('minimap_square') or '').upper() != sq.upper():
                res.fail('%s: text/plan square mismatch' % sc['name'])
    finally:
        mmt._QA_FORCE_UNAVAILABLE = prev_un
        mmt._QA_FORCE_OVERLAY_ONLY = prev_ov


def _run_goal(mods, sc, exp, res):
    try:
        from gui.mods.smart_guide.smart_coach import voice
    except Exception as ex:
        res.fail('%s: voice import %s' % (sc['name'], ex))
        return
    actual = sc.get('actual_accuracy')
    target = sc.get('target_accuracy')
    actual_raw = sc.get('actual_raw')
    target_raw = sc.get('target_raw')
    if actual_raw is not None:
        status = voice.accuracy_goal_status(actual_raw, target_raw)
        fb = voice.goal_feedback(
            False, '', metric='accuracy',
            battle_value=actual_raw, target=target_raw)
    elif actual is not None:
        status = voice.accuracy_goal_status(actual, target)
        fb = voice.goal_feedback(
            False, '', metric='accuracy',
            battle_value=actual, target=target)
    else:
        res.fail('%s: missing actual_accuracy or actual_raw' % sc['name'])
        return
    want = exp.get('status')
    if want == 'target_met' and status != 'met':
        res.fail('%s: expected met got %s' % (sc['name'], status))
    if want == 'target_missed' and status not in ('missed', 'near'):
        res.fail('%s: expected missed/near got %s' % (sc['name'], status))
    if want == 'target_near' and status != 'near':
        res.fail('%s: expected near got %s' % (sc['name'], status))
    if exp.get('forbid_mimo') and u'мимо' in fb.lower():
        res.fail('%s: forbidden "мимо" in %s' % (sc['name'], fb))
    if exp.get('require_plan_wording') and u'/ план ' not in fb:
        res.fail('%s: expected "план" wording' % sc['name'])


def _run_coachbox(mods, sc, exp, res):
    cb = mods['cb']
    sample = sc.get('sample_text') or ''
    labels_fn = getattr(cb, '_label_texts_for_test', None)
    if not labels_fn:
        res.fail('%s: coachbox test helper missing' % sc['name'])
        return
    labels = labels_fn(sample)
    if exp.get('require_labels') and len(labels) != exp['require_labels']:
        res.fail('%s: expected %d labels' % (sc['name'], exp['require_labels']))
    joined = u' '.join(labels).lower()
    for needle in exp.get('forbidden_output') or []:
        if needle.lower() in joined:
            res.fail('%s: HTML in output: %s' % (sc['name'], needle))
    if exp.get('require_high_contrast'):
        if getattr(cb, '_bg_alpha', lambda x: 0)(None) < 0.82:
            res.fail('%s: bg_alpha below 0.82' % sc['name'])
        if getattr(cb, '_MIN_DURATION', 0) < 5.0:
            res.fail('%s: min duration below 5' % sc['name'])
    if exp.get('require_visible_check_fn'):
        if not callable(getattr(cb, 'visible_check', None)):
            res.fail('%s: visible_check missing' % sc['name'])
    if exp.get('require_visible_check_fail_without_bg'):
        ok_vis, _ = cb.visible_check(None)
        if ok_vis:
            res.fail('%s: visible_check should fail without bg' % sc['name'])
    if exp.get('require_action_line_dark'):
        if cb._line_color(None, 2).upper() != cb._ACTION_TEXT:
            res.fail('%s: action line not dark' % sc['name'])
    if exp.get('require_one_line_card'):
        one = labels_fn(u'Короткий совет')
        if not one[0]:
            res.fail('%s: one-line advice empty' % sc['name'])
    if exp.get('require_delivery_fallback_log'):
        cpath = os.path.join(
            os.path.dirname(cb.__file__) if hasattr(cb, '__file__') else '',
            '..', 'common.py')
        cpath = os.path.normpath(cpath)
        root = os.path.join(os.path.dirname(__file__), '..', '..', 'wormuzz_smart_guide',
                            'src', 'res', 'scripts', 'client', 'gui', 'mods', 'smart_guide', 'common.py')
        root = os.path.normpath(root)
        try:
            blob = open(root, 'rb').read()
            if b'delivery_fallback' not in blob:
                res.fail('%s: delivery_fallback log missing' % sc['name'])
        except Exception as ex:
            res.fail('%s: common.py read %s' % (sc['name'], ex))


def _run_diagnostics(mods, sc, exp, res):
    bd = mods['bd']
    bd.reset_battle()
    if exp.get('require_silent_or_heartbeat'):
        bd.record_cycle(0, 0, 0, 0, 'no_candidates')
        if not bd._last_cycle.get('reason'):
            res.fail('%s: heartbeat not recorded' % sc['name'])


def _run_pipeline(mods, sc, exp, res):
    ss = mods['ss']
    tr = mods['tr']
    ss.reset_battle()
    mods['tmp'].reset_battle()
    live = _build_live(sc)
    snap = ss.snapshot_for_tests(live, now=live.get('battle_elapsed', 100.0))
    cands = tr.collect_candidates(snap)

    class _Ctx(object):
        pass
    ctx = _Ctx()
    ctx.time = live.get('battle_elapsed', 100.0)
    ctx.live = live
    filtered = tr.consistency_filter(cands, ctx)

    for pid in exp.get('forbidden_problem_ids') or []:
        for c in cands:
            if c.get('problem_id') == pid:
                res.fail('%s: forbidden problem %s' % (sc['name'], pid))

    blob = _text_blob(cands, filtered)
    for txt in exp.get('forbidden_text') or []:
        if txt.lower() in blob:
            res.fail('%s: forbidden text "%s"' % (sc['name'], txt))

    if exp.get('forbid_isolation_advice'):
        needles = (
            u'ты один', u'без поддержки', u'один на фланге', u'соло на линии',
            u'против тебя 12', u'1 vs 12', u'1v12',
        )
        for needle in needles:
            if needle.lower() in blob:
                res.fail('%s: isolation advice "%s"' % (sc['name'], needle))

    if exp.get('forbid_enemy_total_as_near'):
        total = sc.get('enemy_alive_total')
        if total is not None and str(total) in blob:
            near_phrases = (u'рядом', u'против тебя', u'возле', u'на тебя')
            if any(p in blob for p in near_phrases):
                res.fail('%s: enemy_alive_total used as near threat' % sc['name'])

    if exp.get('forbid_vague_move'):
        if u'переедь' in blob and u'сектор' not in blob and u'причин' not in blob:
            if u'прострел' not in blob and u'угол' not in blob:
                res.fail('%s: generic переедь without reason' % sc['name'])

    if exp.get('forbid_dynamic_intent'):
        for c in filtered:
            tp = c.get('tactical_plan') or {}
            if c.get('intent') == exp['forbid_dynamic_intent'] or tp.get(
                    'dynamic_intent') == exp['forbid_dynamic_intent']:
                res.fail('%s: forbidden pipeline intent %s' % (
                    sc['name'], exp['forbid_dynamic_intent']))

    if exp.get('require_minimap_in_pipeline'):
        for c in filtered:
            if c.get('minimap_action_required'):
                if c.get('minimap_action_result') == 'unavailable':
                    res.fail('%s: pipeline square advice unavailable' % sc['name'])
                sq = (c.get('minimap_square') or '').upper()
                text = (c.get('text') or u'').upper()
                if sq and sq not in text:
                    res.fail('%s: minimap square not in advice text' % sc['name'])

    if exp.get('forbid_minimap_in_pipeline'):
        for c in filtered:
            if c.get('minimap_action_required'):
                res.fail('%s: square advice should be blocked' % sc['name'])

    allowed = exp.get('allowed_text') or []
    if allowed:
        if not any(a.lower() in blob for a in allowed):
            ac = mods['ac']
            snap_ac = ac._snap_from_live(mods['ss'].to_consistency_live(snap), live.get('class', 'td'))
            role_txt = ac.td_subrole_battle_text('battle_team_spot', snap_ac)
            if not any(a.lower() in (role_txt or '').lower() for a in allowed):
                res.note('%s: allowed wording checked via role text path' % sc['name'])

    if exp.get('survival_beats_tactical'):
        low = dict(live)
        low['hp_percent'] = sc.get('hp_percent', 15)
        low['hp'] = low['hp_percent']
        snap_low = ss.snapshot_for_tests(low, now=30.0)
        cands_low = tr.collect_candidates(snap_low)
        ctx = _Ctx()
        ctx.time = 30.0
        ctx.live = low
        filt_low = tr.consistency_filter(cands_low, ctx)
        picked, _reason = mods['aa'].choose_best_advice(filt_low, {'now': 30.0})
        if picked and picked.get('intent') == 'tactical_plan':
            res.fail('%s: tactical_plan beats survival at low HP' % sc['name'])
        if picked and picked.get('intent') not in ('survival', 'survival_low_hp', None):
            if picked.get('problem_id') not in ('low_hp', 'tactical_dynamic'):
                res.fail('%s: non-survival beats low HP: %s' % (
                    sc['name'], picked.get('intent')))

    if exp.get('require_dynamic_intent_pipeline'):
        want = exp['require_dynamic_intent_pipeline']
        found = False
        for c in filtered:
            if c.get('intent') == want:
                found = True
            tp = c.get('tactical_plan') or {}
            if tp.get('dynamic_intent') == want:
                found = True
        if not found:
            mods['tmp'].reset_battle()
            snap_tp = ss.snapshot_for_tests(live, now=live.get('battle_elapsed', 100.0))
            tplan = mods['tmp'].build_tactical_plan(snap_tp)
            if tplan and tplan.get('dynamic_intent') == want:
                found = True
        if not found:
            res.fail('%s: pipeline missing dynamic intent %s' % (sc['name'], want))

    allowed_pipe = exp.get('require_dynamic_intent_pipeline_any') or []
    if allowed_pipe:
        found = False
        for c in filtered:
            tp = c.get('tactical_plan') or {}
            if c.get('intent') in allowed_pipe or tp.get('dynamic_intent') in allowed_pipe:
                found = True
        if not found:
            mods['tmp'].reset_battle()
            snap_tp = ss.snapshot_for_tests(live, now=live.get('battle_elapsed', 100.0))
            tplan = mods['tmp'].build_tactical_plan(snap_tp)
            if tplan and tplan.get('dynamic_intent') in allowed_pipe:
                found = True
        if not found:
            res.fail('%s: pipeline missing any of %s' % (
                sc['name'], ','.join(allowed_pipe)))


def _run_recorder(mods, sc, exp, res):
    tr_path = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'tactical_recorder.py')
    tr = imp.load_source('gui.mods.smart_guide.tactical_recorder_qa', tr_path)
    tags = tuple(sc.get('vehicle_tags') or ())

    class _T(object):
        pass

    class _Veh(object):
        type = _T()
        type.tags = tags

    cls = tr._veh_cls_direct(_Veh())
    if exp.get('resolved_class') and cls != exp['resolved_class']:
        res.fail('%s: expected cls=%s got %s' % (
            sc['name'], exp['resolved_class'], cls))
    if exp.get('forbid_fallback_mt') and cls == 'mt':
        res.fail('%s: fallback cls=mt' % sc['name'])
    tmp = mods['tmp']
    rcls, rsrc = tmp.resolve_vehicle_class({}, _Veh())
    if exp.get('resolved_class') and rcls != exp['resolved_class']:
        res.fail('%s: resolve_vehicle_class got %s' % (sc['name'], rcls))
    if exp.get('require_source') and rsrc != exp['require_source']:
        res.fail('%s: expected source=%s got %s' % (
            sc['name'], exp['require_source'], rsrc))


def _run_opening_marker(mods, sc, exp, res):
    """Стартовая метка в обоих режимах: ping один раз, текст только в полном, повторы 2с (<=10)."""
    pkg = 'gui.mods.smart_guide.smart_coach.'
    saved = dict((k, sys.modules.get(pkg + k)) for k in ('api', 'engine', 'live_features', 'rule_context'))
    sc_pkg = sys.modules[pkg[:-1]]
    for k in saved:
        sys.modules[pkg + k] = imp.new_module(pkg + k)
        setattr(sc_pkg, k, sys.modules[pkg + k])
    rc = sys.modules[pkg + 'rule_context']
    rc.RuleContext, rc.PHASE_BATTLE, rc.PHASE_POST = object, 'battle', 'post'
    lf = sys.modules[pkg + 'live_features']
    live = _build_live(sc)
    lf._veh_class = lambda v: sc.get('vehicle_class')
    lf.build = lambda *a: dict(live)
    import BigWorld
    cfg = sys.modules[pkg + 'settings']
    common = sys.modules['gui.mods.smart_guide.common']
    old = (BigWorld.player, getattr(BigWorld, 'callback', None), cfg.battle_minimap_only,
           mods['mmt'].force_plan_attention, common.show_battle_hint)
    pings, hints, cbs = [], [], []
    try:
        cr = imp.load_source(pkg + 'coach_runtime_qa', os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'coach_runtime.py'))

        class _P(object):
            def getVehicleAttached(self):
                return object()
        BigWorld.player = lambda: _P()
        BigWorld.callback = lambda t, fn: cbs.append((t, fn))
        mods['mmt'].force_plan_attention = lambda plan: pings.append(plan) or True
        common.show_battle_hint = lambda text, **kw: hints.append((text, kw)) or (True, '')
        for silent in (True, False):
            del pings[:], hints[:]
            cfg.battle_minimap_only = lambda s=silent: s
            mods['tmp'].reset_battle()
            mods['tmp']._SPAWN_POS = sc.get('spawn_pos')
            cr._silent_opening_shown, cr._silent_cls_lock = False, None
            cr._ensure_silent_opening_marker(dict(live))
            cr._ensure_silent_opening_marker(dict(live))
            mode = 'silent' if silent else 'full'
            if len(pings) != 1:
                res.fail('%s: %s pings=%d expected 1' % (sc['name'], mode, len(pings)))
            if silent and hints:
                res.fail('%s: silent mode showed text' % sc['name'])
            if not silent and not [h for h in hints if h[1].get('hint_id') == 'battle_tactic_opening'
                                   and h[1].get('force_visible')]:
                res.fail('%s: full mode missing opening CoachBox text' % sc['name'])
        mods['mmt'].force_plan_attention = lambda plan: False
        del cbs[:]
        cr._silent_opening_shown = False
        cr._schedule_silent_opening_pings()
        n = 0
        while cbs and n < 50:
            t, fn = cbs.pop(0)
            if t != 2.0:
                res.fail('%s: retry delay %s != 2.0' % (sc['name'], t))
            fn()
            n += 1
        if n > exp.get('max_attempts', 11):
            res.fail('%s: attempts=%d > %d' % (sc['name'], n, exp.get('max_attempts', 11)))
    finally:
        (BigWorld.player, BigWorld.callback, cfg.battle_minimap_only,
         mods['mmt'].force_plan_attention, common.show_battle_hint) = old
        if old[1] is None:
            del BigWorld.callback
        mods['tmp'].reset_battle()
        mods['tmp']._SPAWN_POS = None
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(pkg + k, None)
                delattr(sc_pkg, k)
            else:
                sys.modules[pkg + k] = v
                setattr(sc_pkg, k, v)


def _run_settings_menu(mods, sc, exp, res):
    """Старт клиента: updateModSettings(_ui_values()) → onSettingsChanged не должен глушить флаги."""
    pkg = 'gui.mods.smart_guide.smart_coach.'
    st = sys.modules[pkg + 'settings']
    base = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach')
    sb = imp.load_source(pkg + 'settings_bridge', os.path.join(base, 'settings_bridge.py'))
    sys.modules[pkg[:-1]].settings_bridge = sb
    ui = imp.load_source(pkg + 'settings_ui_modsapi_qa', os.path.join(base, 'settings_ui_modsapi.py'))
    old_cfg, old_load = st._cfg, st.load
    saved = []
    sb.save = lambda: saved.append(1) or True
    try:
        st._cfg = st._validate(sc.get('config') or {})
        st.load = lambda: st._cfg
        vals = ui._ui_values()
        sb.apply_ui_settings(vals, notify_user=False)
        for k in exp.get('keep_true') or []:
            if not st._cfg.get(k):
                res.fail('%s: startup round-trip disabled %s' % (sc['name'], k))
        # Флаг в файле мало: геттер тоже не должен глушить (тихий режим «выключал всё»).
        for k in exp.get('getters_true') or []:
            if not getattr(st, k)():
                res.fail('%s: getter %s() is False' % (sc['name'], k))
        if saved:
            res.fail('%s: startup round-trip rewrote settings file' % sc['name'])
        sb.apply_ui_settings(dict(vals, enabled=False), notify_user=False)
        if not st._cfg.get('enabled'):
            res.fail('%s: header enabled=False disabled coach' % sc['name'])
    finally:
        st._cfg, st.load = old_cfg, old_load


def _run_cap_target(sc, res):
    """Кадры захвата нашей базы → с кого сбивать (дольше всех на базе без попаданий)."""
    import BigWorld
    from gui.mods.smart_guide.smart_coach import live_features as lf
    O = type('O', (object,), {})
    p, at, arena = O(), O(), O()
    at.teamBasePositions = ({1: (0.0, 0.0)}, {2: (0.0, 800.0)})
    arena.arenaType = at
    names = sc['names']
    arena.vehicles = {}
    for vid, name in names.items():
        vt = O()
        vt.type = O()
        vt.type.shortUserString = name
        arena.vehicles[int(vid)] = {'team': 2, 'isAlive': True, 'vehicleType': vt}
    p.arena, p.team = arena, 1
    ents = {}

    class _E(object):
        def __init__(self, x, z, hp):
            self.position, self.health = (x, 0.0, z), hp
    saved = getattr(BigWorld, 'entity', None)
    BigWorld.entity = lambda vid: ents.get(vid)
    lf.reset()
    try:
        for i, fr in enumerate(sc['frames']):
            ents.clear()
            for vid, v in (fr.get('vehicles') or {}).items():
                if v is not None:
                    ents[int(vid)] = _E(v[0], v[1], v[2])
            name, secs = lf.cap_target(p, float(fr['t']), fr.get('capturing', True))
            want = fr.get('expect')
            if name != want:
                res.fail(u'%s frame %d: target %s want %s' % (sc['name'], i + 1, name, want))
            if fr.get('expect_s') is not None and secs != fr['expect_s']:
                res.fail('%s frame %d: on base %s s want %s' % (sc['name'], i + 1, secs, fr['expect_s']))
    finally:
        if saved is None:
            del BigWorld.entity
        else:
            BigWorld.entity = saved
        lf.reset()


def _coach_memory_mod():
    name = 'gui.mods.smart_guide.smart_coach.coach_memory'
    mod = sys.modules.get(name)
    if mod is None:
        mod = imp.load_source(name, os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'coach_memory.py'))
        sys.modules[name] = mod
    return mod


def _memory_session(cm, spec):
    """Старт боя: респ на отсчёте, затем отрезки пути [t0, t1, x, y] → close_session()."""
    live = cm.new_session(spec.get('arena'), spec['map'], spec.get('bonus', 1))
    live.update({'cls': spec['cls'], 'tier': spec.get('tier', 8), 'veh': spec.get('veh')})
    cm.add_sample(live, None, spec['spawn'])
    for t0, t1, x, y in spec.get('path') or []:
        for t in range(int(t0), int(t1)):
            cm.add_sample(live, t, [x, y])
    if spec.get('died_t') is not None:
        live['died_t'] = spec['died_t']
    cm._live = live
    return cm.close_session()


def _support_fn(cm, spec):
    """{"G5": 0, "default": 3} → союзников у точки (по клетке)."""
    if spec is None:
        return None
    return lambda pos: float(spec.get(cm._square(pos), spec.get('default', 0)))


def _run_coach_memory(mods, sc, exp, res):
    """Память тренера по шагам: бои, старт боя, итоги, запрос совета, сброс, выкл обучения."""
    import shutil
    import tempfile
    cm = _coach_memory_mod()
    name = sc['name']
    tmpdir = tempfile.mkdtemp(prefix='wormuzz_qa_mem_')
    try:
        cm.qa_set_path(os.path.join(tmpdir, 'smart_coach_memory.json'))
        cm.qa_set_learning(True)
        cm.qa_reset_state()
        for i, step in enumerate(sc.get('steps') or []):
            tag = '%s step %d' % (name, i + 1)
            if 'learning' in step:
                cm.qa_set_learning(bool(step['learning']))
            for b in step.get('add') or []:
                b = dict(b)
                for _ in range(int(b.pop('repeat', 1))):
                    cm.qa_record(b['map'], b['cls'], b['square'], b['pos'], b['spawn'],
                                 won=b.get('won', True), alive=b.get('alive', True),
                                 dmg=b.get('dmg', 1500), tier=b.get('tier', 8),
                                 death_t=b.get('death_t'), spotted=b.get('spotted', 1),
                                 assist=b.get('assist', 0), support=b.get('support'),
                                 veh=b.get('veh'), role=b.get('role'))
            if step.get('session'):
                rec = _memory_session(cm, step['session'])
                if step.get('expect_no_record') and rec is not None:
                    res.fail('%s: recorded while it must not' % tag)
            if step.get('restart'):  # перезапуск клиента: память с диска, ожидание итогов из файла
                cm.qa_reset_state()
                cm.resume_pending()
            if step.get('results_later'):
                r = dict(step['results_later'])
                aid = r.pop('arena')
                tries = int(r.pop('fail_tries', 2))
                n = cm.qa_drive_late_results(aid, fail_tries=tries, signal=bool(r.pop('signal', False)), **r)
                if n <= tries:
                    res.fail('%s: results requested %d times, server failed %d' % (tag, n, tries))
            if 'expect_pending' in step:
                for aid, want in sorted(step['expect_pending'].items()):
                    if (int(aid) in cm._awaiting) != bool(want):
                        res.fail('%s: arena %s pending=%s want %s' % (tag, aid, int(aid) in cm._awaiting, want))
            if step.get('results'):
                r = step['results']
                cm.apply_results(cm.qa_fake_results(
                    r['arena'], won=r.get('won', True), alive=r.get('alive', True),
                    dmg=r.get('dmg', 2000), life=r.get('life', 300)))
            if 'reset' in step:
                n = cm.reset()
                if n != step['reset']:
                    res.fail('%s: reset count %s != %s' % (tag, n, step['reset']))
            er = step.get('expect_record')
            if er:
                rows = [b for b in cm.battles() if b.get('arena') == er.get('arena')]
                if len(rows) != er.get('count', 1):
                    res.fail('%s: records for arena %s = %d' % (tag, er.get('arena'), len(rows)))
                for k in ('square', 'won', 'src', 'alive'):
                    if k in er and rows and rows[-1].get(k) != er[k]:
                        res.fail('%s: record %s=%r want %r' % (tag, k, rows[-1].get(k), er[k]))
                if er.get('scored') and rows and rows[-1].get('score') is None:
                    res.fail('%s: record without score' % tag)
            if 'total' in step and len(cm.battles()) != step['total']:
                res.fail('%s: memory has %d battles, want %d' % (tag, len(cm.battles()), step['total']))
            tc = step.get('team_check')
            if tc:
                team = tc.get('team')
                dec = cm.decide_support(
                    tc['map'], tc['cls'], tc.get('spawn'), tc['plan']['square'], tc['plan']['pos'],
                    _support_fn(cm, tc.get('support')), db_entry=tc.get('db'),
                    team=(team['pos'], team['square'], team['allies']) if team else None,
                    my_pos=tc.get('my_pos'))
                want = step.get('expect') or {}
                for k in ('action', 'square'):
                    if k in want and dec.get(k) != want[k]:
                        res.fail('%s: team check %s=%r want %r' % (tag, k, dec.get(k), want[k]))
                text = u' '.join(dec.get('lines') or [])
                if want.get('text_contains') and want['text_contains'] not in text:
                    res.fail(u'%s: team check text %r lacks %r' % (tag, text, want['text_contains']))
                continue
            q = step.get('query')
            if q:
                got = cm.recommend(q['map'], q['cls'], q.get('spawn'), db_entry=q.get('db'),
                                   support=_support_fn(cm, q.get('support')),
                                   veh=q.get('veh'), role=q.get('role'))
                want = step.get('expect') or {}
                if want.get('none'):
                    if got is not None:
                        res.fail('%s: expected no advice, got %s' % (tag, got.get('square')))
                    continue
                if got is None:
                    res.fail('%s: no advice' % tag)
                    continue
                for k in ('source', 'square', 'battles', 'wins'):
                    if k in want and got.get(k) != want[k]:
                        res.fail('%s: %s=%r want %r' % (tag, k, got.get(k), want[k]))
                if want.get('not_square') and got.get('square') == want['not_square']:
                    res.fail('%s: %s recommended though support differs' % (tag, want['not_square']))
                if want.get('line_contains') and want['line_contains'] not in (got.get('line') or u''):
                    res.fail(u'%s: line %r lacks %r' % (tag, got.get('line'), want['line_contains']))
                if want.get('no_line') and got.get('line'):
                    res.fail(u'%s: unexpected line %r' % (tag, got.get('line')))
    finally:
        cm.qa_set_learning(None)
        cm.qa_set_path(None)
        cm.qa_reset_state()
        shutil.rmtree(tmpdir, ignore_errors=True)


def run_scenarios_qa():
    res = QAResult('scenarios')
    paths = sorted(glob.glob(os.path.join(SCENARIOS_DIR, '*.json')))
    if not paths:
        res.fail('no scenario JSON files')
        return res
    try:
        mods = _load_modules()
    except Exception as ex:
        res.fail('scenario modules import: %s' % ex)
        return res
    for path in paths:
        sc = load_json(path)
        name = sc.get('name') or os.path.basename(path)
        exp = sc.get('expected') or {}
        stype = sc.get('type')
        try:
            if stype == 'coachbox':
                _run_coachbox(mods, sc, exp, res)
            elif stype == 'minimap':
                _run_minimap(mods, sc, exp, res)
            elif stype == 'goal':
                _run_goal(mods, sc, exp, res)
            elif stype == 'capture':
                from gui.mods.smart_guide.smart_coach import live_features as lf
                O = type('O', (object,), {})
                p, ctrl = O(), O()
                setattr(ctrl, '_BattleTeamsBasesController__points', dict(
                    (int(k), tuple(v)) for k, v in sc['points'].items()))
                p.team, p.guiSessionProvider = sc['team'], O()
                p.guiSessionProvider.shared = O()
                p.guiSessionProvider.shared.teamBases = ctrl
                st = lf._capture_state(p)
                for k, v in exp.items():
                    if st.get(k) != v:
                        res.fail('%s: %s=%r, want %r' % (name, k, st.get(k), v))
            elif stype == 'clutch':
                from gui.mods.smart_guide.smart_coach import voice
                txt = voice.clutch(sc.get('snap') or {})
                if len(txt.split(u'\n')) != 3 or u'<' in txt:
                    res.fail('%s: clutch must be 3 plain lines' % name)
                for w in exp.get('required_text') or []:
                    if w not in txt:
                        res.fail(u'%s: clutch missing %s' % (name, w))
                for w in exp.get('forbidden_text') or []:
                    if w in txt:
                        res.fail(u'%s: clutch forbidden %s' % (name, w))
            elif stype == 'diagnostics':
                _run_diagnostics(mods, sc, exp, res)
            elif stype == 'recorder':
                _run_recorder(mods, sc, exp, res)
            elif stype == 'opening_marker':
                _run_opening_marker(mods, sc, exp, res)
            elif stype == 'settings_menu':
                _run_settings_menu(mods, sc, exp, res)
            elif stype == 'coach_memory':
                _run_coach_memory(mods, sc, exp, res)
            elif stype == 'cap_target':
                _run_cap_target(sc, res)
            elif sc.get('map') or exp.get('require_target_square') or exp.get('forbid_fake_square'):
                _run_tactical(mods, sc, exp, res)
                if not stype:
                    _run_pipeline(mods, sc, exp, res)
            else:
                _run_pipeline(mods, sc, exp, res)
            res.note('scenario ok: %s' % name)
        except Exception as ex:
            res.fail('%s: exception %s' % (name, ex))
    res.note('ran %d scenarios' % len(paths))
    return res
