# -*- coding: utf-8 -*-
"""Smart Coach — runtime: бой / ангар через единый Engine."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import api, engine, live_features
from gui.mods.smart_guide.smart_coach.rule_context import RuleContext, PHASE_BATTLE, PHASE_POST

_still_since = 0.0
_battle_start = 0.0
_last_pulse = 0.0
_PULSE_SEC = 6.0
_HOOKED = False
_greeted = [False]
_clutch_fired = [False]
_last_marker_t = 0.0
_last_marker_rid = None
_silent_opening_shown = False
_silent_cls_lock = None
_GREET_AFTER = 8.0
_TACTIC_PRE_DELAY = 10.0
_tactic_ctx = {}
_tactic_pre_done = [False]
_tactic_early_done = [False]
_ever_lit = [False]


def _enrich_snap(snap):
    if snap.get('lit'):
        _ever_lit[0] = True
    snap['ever_lit'] = _ever_lit[0]
    return snap


def _apply_tactic_role(snap):
    """player_role в ctx — dict; в snap нужны строки role/subrole."""
    pr = _tactic_ctx.get('player_role')
    if not pr:
        return snap
    if isinstance(pr, dict):
        role = pr.get('role') or ''
    else:
        role = pr if isinstance(pr, basestring) else ''
    if role and role != 'unknown':
        snap['role'] = role
        if not snap.get('vehicle_subrole') or snap.get('vehicle_subrole') in (
                '', 'generic', 'unknown'):
            snap['vehicle_subrole'] = role
    return snap


def _avatar():
    try:
        from Avatar import PlayerAvatar
        import BigWorld
        p = BigWorld.player()
        return p if isinstance(p, PlayerAvatar) else None
    except Exception:
        return None


def _tactic_active():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return (sc_cfg.enabled() and sc_cfg.battle_hints()
                and sc_cfg.tactical_advisor())
    except Exception:
        return False


def _show_tactic_hint(text, hint_id):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if sc_cfg.battle_minimap_only():
            return True, 'silent'
    except Exception:
        pass
    ok, err = common.show_battle_hint(text, hint_id=hint_id)
    return ok, err
    if not ok and err not in common.DELIVERY_SKIP_REASONS:
        common.log_info('[SmartCoach][battle] delivery_failed id=%s reason=%s' % (
            hint_id, err or '?'))


def _run_tactic_prebattle():
    global _tactic_ctx
    if _tactic_pre_done[0] or not _tactic_active():
        return
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.tactical_prebattle():
            return
    except Exception:
        return
    if not common.in_battle():
        return
    p = _avatar()
    if p is None:
        return
    try:
        veh = p.getVehicleAttached()
    except Exception:
        veh = None
    try:
        from gui.mods.smart_guide.smart_coach.tactics.lineup_analyzer import analyze_lineups
        from gui.mods.smart_guide.smart_coach.tactics.tactic_advisor import (
            build_prebattle_advice, collect_lineups, log_lineup, log_player_role)
        from gui.mods.smart_guide.smart_coach.tactics.tank_roles import (
            get_vehicle_role, vehicle_info_from_entity)
        our, enemy = collect_lineups(p, veh)
        vi = vehicle_info_from_entity(veh)
        if vi is None and our:
            vi = our[0]
        if vi is None:
            return
        player_role = get_vehicle_role(vi)
        lineup = analyze_lineups(our, enemy)
        from gui.mods.smart_guide import tank_traits as tt
        enemy_rows = [tt.row_for((e or {}).get('name')) for e in enemy]
        _tactic_ctx = {
            'player_role': player_role,
            'lineup': lineup,
            'own_name': (vi or {}).get('name') or '',
            'enemy_traits': tt.enemy_picture(enemy_rows),
            'base_reload': tt.base_reload(veh),
        }
        _tactic_pre_done[0] = True
        tt.clear_enemy()
        log_player_role(player_role)
        log_lineup(lineup)
        advice = build_prebattle_advice(player_role, lineup)
        if not advice:
            return
        common.log_info('[SmartCoach][tactics] prebattle advice queued id=battle_tactic_start')
        if common.hints_combat_active():
            _show_tactic_hint(advice, 'battle_tactic_start')
    except Exception as ex:
        common.log_info('[SmartCoach][tactics] prebattle failed error=%s' % ex)


def _run_tactic_early(snap):
    if _tactic_early_done[0] or not _tactic_active():
        return
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.tactical_early_check():
            _tactic_early_done[0] = True
            return
    except Exception:
        return
    if snap.get('battle_elapsed', 0) < 60:
        return
    _tactic_early_done[0] = True
    role = (_tactic_ctx.get('player_role') or {}).get('role', 'unknown')
    try:
        from gui.mods.smart_guide.smart_coach.tactics.tactic_advisor import build_early_advice
        early = build_early_advice(_tactic_ctx.get('player_role'), snap)
        if not early:
            reason = 'role_ok_or_insufficient_data'
            if role == 'unknown':
                reason = 'unknown_role'
            common.log_info('[SmartCoach][tactics] early advice skipped reason=%s' % reason)
            return
        hid, text = early
        common.log_info('[SmartCoach][tactics] early advice shown id=%s' % hid)
        if common.hints_combat_active():
            _show_tactic_hint(text, hid)
    except Exception as ex:
        common.log_info('[SmartCoach][tactics] early advice skipped reason=error_%s' % ex)


def _schedule_tactics():
    try:
        import BigWorld
        BigWorld.callback(_TACTIC_PRE_DELAY, _run_tactic_prebattle)
    except Exception:
        _run_tactic_prebattle()


def _now():
    try:
        import BigWorld
        return BigWorld.time()
    except Exception:
        return 0.0


def _show(result):
    if not common.hints_combat_active():
        return
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.enabled() or not sc_cfg.battle_hints():
            return
    except Exception:
        if not common.cfg('hints'):
            return
    rid = result.rule_id or result.problem
    msg = result.message
    plan = getattr(result, 'tactical_plan', None)
    silent = False
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        silent = bool(sc_cfg.battle_minimap_only())
    except Exception:
        silent = False
    # Silent (тихий режим): те же метки «куда ехать», что и в обычном, только без текста.
    if not plan:
        try:
            from gui.mods.smart_guide import tactical_map_planner as tmp
            from gui.mods.smart_guide.smart_coach import live_features
            plan = tmp.plan_for_advice(rid, live_features.prev() or {})
            if plan and plan.get('marker') and plan.get('target_square'):
                msg = tmp.inject_square_into_advice(msg, plan)
        except Exception as ex:
            common.log_info('hint %s plan_err=%s' % (rid, unicode(ex)))
    try:
        from gui.mods.smart_guide.smart_coach import minimap_contract as mmc
        if plan and plan.get('marker'):
            state, msg = mmc.apply_minimap_action(msg, plan, dry_run=False, preview=True)
            mmc.attach_contract_fields(result, state)
            if state.get('blocked') or (not msg and not silent):
                intent = plan.get('dynamic_intent') if plan else ''
                common.log_info(
                    '[SmartCoach][blocked] id=%s intent=%s reason=%s' % (
                        rid, intent or '-', state.get('reason') or 'minimap_unavailable'))
                if not silent:
                    return
            if state.get('minimap_action_result') == 'private_marker':
                global _last_marker_t, _last_marker_rid
                _last_marker_t = _now()
                _last_marker_rid = rid
        else:
            state = {}
    except Exception as ex:
        common.log_info('hint %s minimap_contract_err=%s' % (rid, unicode(ex)))
    common.log_info('hint %s square=%s kind=%s marker=%s' % (
        rid,
        (plan or {}).get('target_square') or '-',
        (plan or {}).get('advice_kind') or '-',
        'yes' if plan and plan.get('marker') else 'no'))
    if silent:
        common.log_info('[SmartCoach][silent] id=%s minimap_only' % rid)
        try:
            from gui.mods.smart_guide.smart_coach import battle_diagnostics as bd
            bd.record_shown(rid, _now())
        except Exception:
            pass
        try:
            from gui.mods.smart_guide import hint_coord as _hc
            _hc.mark_coach_shown(result.problem or rid)
        except Exception:
            pass
        return
    ok, err = common.show_battle_hint(msg, hint_id=rid, force_visible=True)
    if ok:
        try:
            from gui.mods.smart_guide.smart_coach import settings as sc_cfg
            if sc_cfg.battle_advice_audit():
                intent = (plan or {}).get('dynamic_intent') or rid
                sq = (plan or {}).get('target_square') or '-'
                preview = (msg or u'')[:80].replace('\n', ' ')
                common.log_info(
                    '[SmartCoach][shown] id=%s intent=%s square=%s text="%s"' % (
                        rid, intent, sq, preview))
        except Exception:
            pass
        try:
            from gui.mods.smart_guide.smart_coach import battle_diagnostics as bd
            bd.record_shown(rid, _now())
        except Exception:
            pass
        try:
            from gui.mods.smart_guide import hint_coord as _hc
            _hc.mark_coach_shown(result.problem or rid)
        except Exception:
            pass
    elif err not in common.DELIVERY_SKIP_REASONS:
        common.log_info('[SmartCoach][battle] delivery_failed id=%s reason=%s' % (rid, err or '?'))


def _schedule_goal_reminder():
    try:
        from gui.mods.smart_guide.smart_coach import storage
        goal = storage.get_meta('next_goal')
        if not goal or not goal.get('text'):
            return
        from gui.mods.smart_guide.smart_coach import voice, settings as sc_cfg
        if sc_cfg.battle_voice() < 1 or sc_cfg.battle_minimap_only():
            return
        text = voice.goal_reminder(goal) or goal['text']
        import BigWorld
        def _show_goal():
            if common.hints_combat_active():
                common.show_battle_hint(text, hint_id='coach_goal_reminder')
        BigWorld.callback(25.0, _show_goal)
    except Exception:
        pass


def _reschedule_greet(tries):
    if tries <= 0 or _greeted[0]:
        return
    try:
        import BigWorld
        BigWorld.callback(2.0, lambda: _maybe_greet(tries - 1))
    except Exception:
        pass


def _fire_clutch(snap):
    """Остался последним (1 на 1 / 1 против N): тактика, не только поддержка."""
    try:
        from gui.mods.smart_guide.smart_coach import voice, settings as sc_cfg
        if sc_cfg.battle_minimap_only():
            return
        line = voice.clutch(snap)
        if line:
            common.show_battle_hint(line, hint_id='coach_clutch', duration=10.0)
    except Exception:
        pass


def _greet_cls():
    """Класс своего танка для приветствия. Без клиента — пусто, фраза без «дай свет»."""
    try:
        import BigWorld
        p = BigWorld.player()
        veh = getattr(p, 'vehicle', None) if p is not None else None
        tags = veh.typeDescriptor.type.tags if veh is not None else ()
        if 'SPG' in tags:
            return 'spg'
        if 'AT-SPG' in tags:
            return 'td'
        if 'lightTank' in tags or 'wheeledVehicle' in tags:
            return 'lt'
        if 'mediumTank' in tags:
            return 'mt'
        if 'heavyTank' in tags:
            return 'ht'
    except Exception:
        pass
    return ''


def _maybe_greet(tries=5):
    """Приветствие напарника (один раз, адаптивно к истории).

    Единственная реплика, разрешённая во время 30-сек отсчёта (allow_prebattle).
    Тактика молчит до начала боя. Ретраит, пока не покажется.
    """
    if _greeted[0]:
        return
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if (not sc_cfg.enabled() or not sc_cfg.battle_hints()
                or sc_cfg.battle_voice() < 1 or sc_cfg.battle_minimap_only()):
            _greeted[0] = True
            return
    except Exception:
        pass
    if not common.in_battle():
        _reschedule_greet(tries)
        return
    try:
        from gui.mods.smart_guide.smart_coach import voice
        line = voice.battle_greeting(voice.read_memory(), _greet_cls())
        if line:
            ok, _err = common.show_battle_hint(
                line, hint_id='coach_greeting', allow_prebattle=True)
            if ok:
                _greeted[0] = True
                return
    except Exception:
        pass
    _reschedule_greet(tries)


def on_battle_start():
    global _still_since, _battle_start, _last_pulse, _ever_lit
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        ui_delivery.reset_session()
    except Exception:
        pass
    live_features.reset()
    try:
        from gui.mods.smart_guide import hint_coord as _hc
        _hc.reset()
    except Exception:
        pass
    engine.instance().reset_battle()
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        from gui.mods.smart_guide import minimap_tactics as mmt
        tmp.reset_battle()
        mmt.hide_tactical_marker('battle_reset')
        try:
            from gui.mods.smart_guide.smart_coach import settings as sc_cfg
            if sc_cfg.visual_test() or sc_cfg.minimap_marker_test():
                import BigWorld
                def _visual_test():
                    try:
                        from gui.mods.smart_guide.smart_coach import coachbox
                        if sc_cfg.visual_test():
                            coachbox.run_visual_self_test(5.0)
                    except Exception:
                        pass
                    if sc_cfg.visual_test() or sc_cfg.minimap_marker_test():
                        mmt.run_marker_self_test(5.0)
                BigWorld.callback(3.0, _visual_test)
        except Exception:
            pass
    except Exception:
        pass
    try:
        from gui.mods.smart_guide.smart_coach import battle_diagnostics as bd
        bd.reset_battle()
    except Exception:
        pass
    common.reset_battle_hints()
    _battle_start = _now()
    _still_since = _battle_start
    _last_pulse = 0.0
    _greeted[0] = False
    _clutch_fired[0] = False
    global _tactic_ctx, _tactic_pre_done, _tactic_early_done
    _tactic_ctx = {}
    try:
        from gui.mods.smart_guide import tank_traits as tt
        tt.clear_enemy()
    except Exception:
        pass
    _tactic_pre_done[0] = False
    _tactic_early_done[0] = False
    _ever_lit[0] = False
    global _last_marker_t, _last_marker_rid, _silent_opening_shown, _silent_cls_lock
    _last_marker_t = 0.0
    _last_marker_rid = None
    _silent_opening_shown = False
    _silent_cls_lock = None
    try:
        from gui.mods.smart_guide.smart_coach import coachbox
        coachbox.reset_battle()
    except Exception:
        pass
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.hard_stabilize():
            import BigWorld
            BigWorld.callback(_GREET_AFTER, lambda: _maybe_greet(5))
            _schedule_goal_reminder()
        if sc_cfg.tactical_advisor():
            _schedule_tactics()
    except Exception:
        pass
    try:
        _schedule_silent_opening_pings()
    except Exception as ex:
        common.log_info('[SmartCoach][silent] schedule_err=%s' % ex)


def _maybe_refresh_marker(snap):
    global _last_marker_t, _last_marker_rid
    if not snap:
        return
    stale_sec = int(snap.get('stale_sec', 0) or 0)
    urgent = snap.get('alone') or snap.get('low_hp') or (snap.get('stale') and stale_sec >= 60)
    if not urgent:
        return
    now = _now()
    if now - _last_marker_t < 18.0:
        return
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        from gui.mods.smart_guide import minimap_tactics as mmt
        rid = _last_marker_rid or 'battle_alone'
        if rid.startswith('tactical_dynamic_'):
            pass  # точка динамического совета = его текст в CoachBox
        elif snap.get('low_hp'):
            rid = 'battle_low_hp'
        elif snap.get('alone'):
            rid = 'battle_alone'
        plan = tmp.plan_for_advice(rid, snap)
        if plan and plan.get('marker') and mmt.reping_plan(plan):
            _last_marker_t = now
            _last_marker_rid = rid
    except Exception:
        pass


def _ensure_silent_opening_marker(snap):
    """Стартовая метка по классу+роли+базе (любой режим). Прямой клик, без arbiter; в полном режиме + текст."""
    global _silent_opening_shown, _last_marker_t, _last_marker_rid, _silent_cls_lock
    if _silent_opening_shown:
        return True
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        from gui.mods.smart_guide import tactical_map_planner as tmp
        from gui.mods.smart_guide import minimap_tactics as mmt
        snap = dict(snap or {})
        veh = None
        # Класс с танка в бою (tags/comp) — не ждать identity; lock на бой.
        try:
            import BigWorld
            from gui.mods.smart_guide.smart_coach.live_features import _veh_class
            p = BigWorld.player()
            veh = p.getVehicleAttached() if p is not None else None
            vcls = _veh_class(veh) if veh is not None else 'unknown'
            if (not vcls or vcls == 'unknown') and _silent_cls_lock:
                vcls = _silent_cls_lock
            if vcls and vcls != 'unknown':
                _silent_cls_lock = vcls
                snap['class'] = vcls
                snap['vehicle_class'] = vcls
        except Exception:
            veh = None
        _run_tactic_prebattle()
        _apply_tactic_role(snap)
        cls, sub, blocked = tmp.log_vehicle_class(snap, veh)
        if (blocked or cls == 'unknown') and snap.get('class') not in (
                None, '', 'unknown'):
            cls = snap.get('class')
            blocked = False
            sub = snap.get('vehicle_subrole') or tmp._default_subrole(cls)
        if blocked or cls == 'unknown':
            return False
        snap['class'] = cls
        snap['vehicle_class'] = cls
        _silent_cls_lock = cls
        if not sub or sub in ('', 'generic'):
            sub = tmp._default_subrole(cls)
        snap['vehicle_subrole'] = sub
        snap['spawn_side'] = snap.get('spawn_side') or tmp.get_spawn_side(snap)
        if cls == 'lt' and not (_tactic_ctx or {}).get('own_name') and not _tactic_pre_done[0]:
            return False
        plan = tmp.choose_opening_position(snap)
        if cls == 'lt' and plan:
            plan = tmp.commit_light_direction(plan, snap)
        if not plan or not (plan.get('target_pos') or []):
            if cls == 'td' and not tmp._spawn_pos():
                return False  # ПТ: точка у респа появится, когда станет известна позиция
            # карты нет в базе: один раз за бой — общий текст класса без метки (не фейковая точка)
            common.log_info('[SmartCoach][silent] opening no_map_data map=%s spawn=%s cls=%s subrole=%s' % (
                tmp.get_map_key(snap) or '-', snap.get('spawn_side') or '-', cls, sub))
        else:
            ok = mmt.force_plan_attention(plan)
            common.log_info(
                '[SmartCoach][silent] opening map=%s spawn=%s cls=%s subrole=%s sq=%s ping=%s' % (
                    plan.get('map'), plan.get('spawn'), cls, sub,
                    plan.get('target_square') or '-', '1' if ok else '0'))
            if not ok:
                return False
            tmp._ACTIVE = plan
            if plan.get('target_square'):
                tmp._LAST_SQUARE = plan.get('target_square')
            _last_marker_t = _now()
            _last_marker_rid = 'tactical_opening'
        _silent_opening_shown = True
        tmp._OPENING_DONE = True  # иначе планировщик выпустит свой tactical_opening вторым текстом
        txt = (plan or {}).get('text')
        if not (plan or {}).get('target_pos') and cls != 'spg' and not (plan or {}).get('hold_base'):
            # клетки нет — сказать сразу, что она будет (разъезд команды с 12 с), а не молчать
            txt = (list(txt) if isinstance(txt, list) else ([txt] if txt else [])) + [
                u'Куда едут свои — подскажу через несколько секунд.']
        if txt and not sc_cfg.battle_minimap_only():
            common.show_battle_hint(u' '.join(txt) if isinstance(txt, list) else txt,
                                    hint_id='battle_tactic_opening', force_visible=True)
        return True
    except Exception as ex:
        common.log_info('[SmartCoach][silent] opening_err=%s' % ex)
        return False


def _schedule_silent_opening_pings():
    """Попытки клика каждые 2с до успеха (макс ~20с)."""
    try:
        import BigWorld
    except Exception:
        return
    common.log_info('[SmartCoach][silent] schedule attention pings')

    def _attempt(n):
        if _silent_opening_shown:
            return
        try:
            import BigWorld as BW
            from gui.mods.smart_guide.smart_coach import live_features
            p = BW.player()
            veh = p.getVehicleAttached() if p is not None else None
            if veh is None:
                if n < 10:
                    BW.callback(2.0, lambda nn=n: _attempt(nn + 1))
                return
            snap = _enrich_snap(live_features.build(p, veh, _still_since, _battle_start))
            _apply_tactic_role(snap)
            if _ensure_silent_opening_marker(snap):
                return
        except Exception as ex:
            common.log_info('[SmartCoach][silent] attempt_err n=%s %s' % (n, ex))
        if n < 10:
            BigWorld.callback(2.0, lambda nn=n: _attempt(nn + 1))

    BigWorld.callback(2.0, lambda: _attempt(0))


def on_tick(p, veh, still_since=None):
    from gui.mods.smart_guide.smart_coach import settings as sc_cfg
    if not sc_cfg.enabled() or not sc_cfg.battle_hints():
        return
    if not common.hints_combat_active():
        return
    # камера только на своём танке
    own = common.player_own_vehicle()
    if own is None or veh is None:
        return
    try:
        if int(veh.id) != int(own.id):
            return
    except Exception:
        return
    global _still_since, _last_pulse, _battle_start
    if still_since is not None:
        _still_since = still_since
    if _battle_start <= 0:
        _battle_start = _now()
    snap = _enrich_snap(live_features.build(p, veh, _still_since, _battle_start))
    _apply_tactic_role(snap)
    _ensure_silent_opening_marker(snap)
    # Тихий режим НЕ глушит движок: метки идут, текст режут _show/show_battle_hint.
    if snap.get('enemies_alive') == 0:
        live_features.set_prev(snap)  # врагов не осталось — победа, советы не нужны
        return
    # клатч: заново при каждом изменении числа врагов (1x3 → 1x2 → 1x1)
    if snap.get('allies_alive', -1) == 0 and snap.get('enemies_alive', 0) >= 1 \
            and _clutch_fired[0] != snap.get('enemies_alive') and not sc_cfg.hard_stabilize():
        _clutch_fired[0] = snap.get('enemies_alive')
        _fire_clutch(snap)
    old = live_features.prev()
    triggers = live_features.diff_triggers(snap, old)
    now = _now()
    if snap.get('battle_elapsed', 0) > 15 and (now - _last_pulse) >= _PULSE_SEC:
        _last_pulse = now
        triggers |= live_features.active_triggers(snap)
    elapsed = int(snap.get('battle_elapsed', 0) or 0)
    if elapsed < 120:
        triggers.add('tactical_opening')
    if elapsed >= 45:
        triggers.add('tactical_update')
    if snap.get('alone'):
        triggers.add('alone')
    if snap.get('stale') and int(snap.get('stale_sec', 0) or 0) >= 60:
        triggers.add('stale')
    snap['just_unlit'] = 'unlit' in triggers
    snap['reload_done'] = 'reload_done' in triggers
    live_features.set_prev(snap)
    try:
        from gui.mods.smart_guide.smart_coach import battle_diagnostics as bd
        bd.heartbeat(_now(), snap)
    except Exception:
        pass
    if _tactic_active():
        _run_tactic_early(snap)
    if sc_cfg.debug_rules() and triggers and not sc_cfg.hard_stabilize():
        common.log_info('[SmartCoach][battle] live %s' % live_features.describe_active(snap))
    if not triggers:
        return
    ctx = RuleContext(
        phase=PHASE_BATTLE, live=snap, tank={'name': snap.get('tank'), 'class': snap.get('class')},
        tank_class=snap.get('class'), dna=api.get_dna('last50'), time=_now(),
    )
    results = engine.instance().run(ctx, triggers)
    if results:
        _show(results[0])
    else:
        _maybe_refresh_marker(snap)
        if sc_cfg.debug_rules():
            common.log_info('[SmartCoach][battle] shown: 0')


def note_damage(p, veh, still_since=None):
    from gui.mods.smart_guide.smart_coach import settings as sc_cfg
    if not sc_cfg.enabled() or not sc_cfg.battle_hints():
        return
    if not common.hints_combat_active():
        return
    global _still_since
    if still_since is not None:
        _still_since = still_since
    snap = _enrich_snap(live_features.build(p, veh, _still_since, _battle_start))
    _apply_tactic_role(snap)
    snap['damage_pulse'] = True
    ctx = RuleContext(
        phase=PHASE_BATTLE, live=snap,
        tank={'name': snap.get('tank'), 'class': snap.get('class')},
        tank_class=snap.get('class'), dna=api.get_dna('last50'), time=_now(),
    )
    results = engine.instance().run(ctx, {'damage_taken'})
    if results:
        _show(results[0])
    live_features.set_prev(snap)


def build_post_context(last_battle):
    from gui.mods.smart_guide.smart_coach import feature_extractor, statistics
    last_battle = dict(last_battle or {})
    resolved = statistics._class_from_comp(last_battle.get('veh'))
    if resolved:
        last_battle['class'] = resolved
    live = dict(feature_extractor.battle_features(last_battle))
    live.update(last_battle)
    tank_cls = last_battle.get('class') or 'mt'
    return RuleContext(
        phase=PHASE_POST,
        dna=api.get_dna('last100'),
        metrics=api.get_metrics('last50'),
        features=api.get_features('last50'),
        progress=api.get_progress(),
        last_battle=last_battle,
        tank={'name': last_battle.get('tank'), 'class': tank_cls},
        tank_class=tank_cls,
        live=live,
        time=_now(),
    )


def _check_prev_goal(last_battle):
    try:
        from gui.mods.smart_guide.smart_coach import storage
        goal = storage.get_meta('next_goal')
        if not goal:
            return
        metric = goal.get('metric', '')
        goal_text = goal.get('text', u'').replace(u'Цель следующего боя: ', u'').strip()
        target = goal.get('target')
        battle_value = None
        if metric == 'survival':
            alive = last_battle.get('alive', False)
            survival = int(last_battle.get('survival') or last_battle.get('battleTime') or 0)
            battle_value = float(survival)
            achieved = alive or survival >= 180
        elif metric == 'accuracy':
            shots = int(last_battle.get('shots') or 0)
            pens = int(last_battle.get('pens') or last_battle.get('hits') or 0)
            if shots < 4:
                achieved = False
                battle_value = pens * 100.0 / max(shots, 1) if shots else 0.0
            else:
                battle_value = pens * 100.0 / shots
                try:
                    from gui.mods.smart_guide.smart_coach import voice
                    achieved = voice.accuracy_goal_status(
                        battle_value, target) == 'met'
                except Exception:
                    achieved = battle_value >= float(target or 55.0)
        elif metric == 'damage':
            battle_value = float(int(last_battle.get('damage') or 0))
            achieved = battle_value >= float(target or 9999)
        else:
            return
        storage.set_meta('prev_goal_result', {
            'achieved': achieved,
            'text': goal_text,
            'metric': metric,
            'target': target,
            'battle_value': battle_value,
        })
    except Exception:
        pass


def _set_next_goal(ctx):
    try:
        from gui.mods.smart_guide.smart_coach import storage
        from gui.mods.smart_guide import common
        m = ctx.metrics or {}
        early = m.get('early_death_rate', 0)
        acc = m.get('accuracy', 0)
        dmg = m.get('avg_damage', 0)
        surv = m.get('survival_rate', 0)
        idle = m.get('idle_rate', 0)
        role = (ctx.tank_class or '').lower()
        lb = ctx.last_battle or {}
        goal = None
        goal_type = None
        if role == 'spg':
            lb_dmg = int(lb.get('damage') or lb.get('dmg') or 0)
            lb_idle = int(lb.get('idleSec') or 0)
            if early > 25:
                goal = {
                    'metric': 'survival',
                    'text': u'Цель следующего боя: дожить до поздней стадии (ранние смерти в %.0f%% боёв)' % early,
                }
                goal_type = 'survival'
            elif lb_dmg >= 1800 and lb_idle < 90:
                goal = {
                    'metric': 'reposition',
                    'text': u'Цель следующего боя: сохранить урон и чаще менять позицию после выстрела.',
                }
                goal_type = 'reposition'
            elif dmg < 1200:
                target = max(1800, int(dmg * 1.15)) if dmg else 1800
                goal = {
                    'metric': 'damage',
                    'target': float(target),
                    'text': u'Цель следующего боя: набить %d+ урона (сейчас ~%.0f за бой)' % (target, dmg),
                }
                goal_type = 'damage'
            elif idle > 15 or lb_idle >= 90:
                goal = {
                    'metric': 'reposition',
                    'text': u'Цель следующего боя: не стоять на одной точке больше 60–90 сек, менять куст после залпа.',
                }
                goal_type = 'reposition'
            elif m.get('avg_assist', 0) < 200:
                goal = {
                    'metric': 'assist',
                    'text': u'Цель следующего боя: работать по свету союзников (стан/ассист).',
                }
                goal_type = 'assist'
            else:
                goal = {
                    'metric': 'reposition',
                    'text': u'Цель следующего боя: после выстрела менять позицию.',
                }
                goal_type = 'reposition'
            common.log_info('[SmartCoach][goal] role=spg goal_type=%s' % goal_type)
            storage.set_meta('next_goal', goal)
            return
        if early > 25:
            goal = {
                'metric': 'survival',
                'text': u'Цель следующего боя: прожить 3+ мин. (сейчас ранние смерти в %.0f%% боёв)' % early,
            }
            goal_type = 'survival'
        elif acc < 50:
            goal = {
                'metric': 'accuracy',
                'target': 55.0,
                'text': u'Цель следующего боя: точность выше 55%% (сейчас %.0f%%)' % acc,
            }
            goal_type = 'accuracy'
        elif surv < 35 and dmg < 700:
            goal = {
                'metric': 'damage',
                'target': dmg * 1.2,
                'text': u'Цель следующего боя: урон выше %.0f (сейчас ~%.0f за бой)' % (dmg * 1.2, dmg),
            }
            goal_type = 'damage'
        if goal_type:
            common.log_info('[SmartCoach][goal] role=%s goal_type=%s' % (role or 'unknown', goal_type))
        storage.set_meta('next_goal', goal)
    except Exception:
        pass


def run_postbattle(last_battle, skip_prev_goal_check=False):
    from gui.mods.smart_guide.smart_coach import settings as sc_cfg
    if not api.is_cap_enabled('postBattleAnalysis'):
        return []
    if not sc_cfg.enabled() or not sc_cfg.postbattle_analysis():
        return []
    if not skip_prev_goal_check:
        _check_prev_goal(last_battle)
    ctx = build_post_context(last_battle)
    results = engine.instance().run(ctx, triggers={'battle_end'})
    _set_next_goal(ctx)
    try:
        from gui.mods.smart_guide.smart_coach import advice
        advice.save_advice_state()
    except Exception:
        pass
    return results


def hook():
    global _HOOKED
    if _HOOKED:
        return
    _HOOKED = True