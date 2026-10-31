# -*- coding: utf-8 -*-
"""Smart Coach — настройки smart_coach_settings.json."""
from __future__ import print_function

import json
import os

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach.rule_result import CATEGORIES

_SCHEMA_VERSION = 3

_DEFAULT = {
    'schema_version': _SCHEMA_VERSION,
    'enabled': True,
    'min_confidence': 60,
    'battle_hints': True,
    # True: маркер на миникарте без CoachBox/текста/разбора (silent «куда ехать»). Галочка в меню.
    'battle_minimap_only': False,
    'postbattle_analysis': True,
    'dry_run': False,
    'debug_rules': False,
    'legacy_random_hints': False,
    'show_startup_message': False,
    'postbattle_popup': True,
    'postbattle_delay_sec': 10,
    'battle_voice': 1,
    'battle_overlay_enabled': True,
    'battle_overlay_y': 0.64,
    'battle_overlay_width': 620,
    'battle_overlay_duration': 3.5,
    'battle_overlay_font_size': 14,
    'battle_overlay_fallback_panel': False,
    'battle_overlay_duplicate_to_panel': False,
    'battle_overlay_safe_fallback': False,
    'battle_overlay_backend': 'text_gui',
    # battle_coachbox_y: 0=верх, 0.5=центр, 1=низ экрана (screen_y -> gui_y инверсия)
    'battle_coachbox_y': 0.72,
    'battle_coachbox_y_guide': (
        u'0.56=на прицеле (не ставить); 0.64=чуть ниже прицела; '
        u'0.72=под прицелом (по умолчанию); 0.82=очень низко'),
    'battle_coachbox_width': 700,
    'battle_coachbox_duration': 5.0,
    'battle_coachbox_font_size': 24,
    'battle_coachbox_bg_alpha': 0.85,
    'battle_coachbox_text_color': '#FFFFFF',
    'battle_coachbox_title_color': '#FFD24A',
    'battle_coachbox_reason_color': '#FFF4B0',
    'battle_coachbox_shadow': True,
    'battle_coachbox_outline': True,
    'battle_coachbox_min_gap': 2.0,
    'battle_advice_style': 'normal',
    'battle_advice_min_interval': 2.0,
    'battle_advice_max_per_battle': 0,
    'battle_advice_audit': False,
    'battle_trace_logging': False,
    'smart_coach_debug_log': False,
    'smart_coach_minimap_marker_test': False,
    'smart_coach_visual_test': False,
    'advanced_menu': False,
    'battle_hint_local': False,
    'battle_hint_chat': False,
    'battle_hint_flash': True,
    'battle_hint_panel': False,
    'battle_hint_center': False,
    'battle_hint_hud': False,
    'battle_hint_test_mode': False,
    'hard_stabilize': False,
    'tactical_advisor': True,
    'tactical_prebattle': True,
    'tactical_early_check': True,
    'tactical_recorder_enabled': False,
    'tactical_recorder_auto_import': True,
    'tank_advice': True,
    'auto_tank_advice': True,
    # память тренера: где игрок встал на старте и чем кончился бой → совет клетки по его опыту
    'learn_from_battles': True,
    'categories': {
        'survival': True,
        'position': True,
        'aggression': True,
        'support': True,
        'awareness': True,
        'teamplay': True,
        'reload': True,
    },
}

_BOOL_KEYS = (
    'enabled', 'battle_hints', 'battle_minimap_only', 'postbattle_analysis', 'dry_run',
    'debug_rules', 'legacy_random_hints', 'show_startup_message', 'postbattle_popup',
    'advanced_menu', 'battle_hint_local', 'battle_hint_flash', 'battle_hint_panel',
    'battle_hint_center', 'battle_hint_hud', 'battle_hint_test_mode',
    'hard_stabilize',
    'tactical_advisor', 'tactical_prebattle', 'tactical_early_check',
    'tactical_recorder_enabled', 'tactical_recorder_auto_import',
    'tank_advice', 'auto_tank_advice', 'learn_from_battles',
    'battle_overlay_enabled', 'battle_overlay_fallback_panel', 'battle_overlay_duplicate_to_panel',
    'battle_overlay_safe_fallback', 'battle_overlay_backend',
    'battle_advice_audit', 'battle_trace_logging', 'smart_coach_debug_log',
    'battle_coachbox_shadow', 'battle_coachbox_outline',
)

_STYLE_KEYS = ('quiet', 'normal', 'active')
_STYLE_VOICE = {'quiet': 0, 'normal': 1, 'active': 2}
_STYLE_GAP_MUL = {'quiet': 1.35, 'normal': 1.0, 'active': 0.85}
_STYLE_CONF_DELTA = {'quiet': 12, 'normal': 0, 'active': -8}

_cfg = None
_visual_mig_pending = False
_VISUAL_FONT_FLOOR = 24
_VISUAL_ALPHA_FLOOR = 0.82


def _path():
    try:
        cwd = os.getcwd()
        if cwd:
            return os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'smart_coach_settings.json')
    except Exception:
        pass
    return None


def _vfs_defaults():
    try:
        import ResMgr
        for vfs in (
            'configs/wormuzz/smart_coach_settings.json',
            'res/configs/wormuzz/smart_coach_settings.json',
        ):
            try:
                if ResMgr.isFile(vfs):
                    sec = ResMgr.openSection(vfs)
                    if sec is not None:
                        return json.loads(str(sec.asBinary).decode('utf-8'))
            except Exception:
                pass
    except Exception:
        pass
    return None


def _copy_default():
    out = {}
    for k, v in _DEFAULT.iteritems():
        if k == 'categories':
            out[k] = dict(v)
        else:
            out[k] = v
    return out


def _deep_merge(user):
    out = _copy_default()
    if not user or not isinstance(user, dict):
        return out
    for k, v in user.iteritems():
        if k == 'categories' and isinstance(v, dict):
            cats = dict(out['categories'])
            cats.update(v)
            out['categories'] = cats
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            nested = dict(out[k])
            nested.update(v)
            out[k] = nested
        else:
            out[k] = v
    return out


def _as_bool(val, default):
    if isinstance(val, bool):
        return val
    if val in (0, 1):
        return bool(val)
    return default


def _parse_min_confidence(mc):
    default = _DEFAULT['min_confidence']
    try:
        val = int(mc)
    except Exception:
        return default, True, mc
    if val < 0 or val > 100:
        return default, True, mc
    return val, False, mc


def _validate(raw):
    global _visual_mig_pending
    merged = _deep_merge(raw)
    out = _copy_default()
    mig_parts = []
    unknown = set(raw.keys()) - set(_DEFAULT.keys()) if isinstance(raw, dict) else set()
    for key in sorted(unknown):
        common.info('[SmartCoach] settings: unknown key ignored: %s' % key)
    try:
        out['schema_version'] = int(merged.get('schema_version', _SCHEMA_VERSION))
    except Exception:
        out['schema_version'] = _SCHEMA_VERSION
    for k in _BOOL_KEYS:
        out[k] = _as_bool(merged.get(k), _DEFAULT[k])
    if 'battle_hint_local' in merged:
        out['battle_hint_local'] = _as_bool(merged.get('battle_hint_local'), _DEFAULT['battle_hint_local'])
        out['battle_hint_chat'] = out['battle_hint_local']
    elif 'battle_hint_chat' in merged:
        out['battle_hint_chat'] = _as_bool(merged.get('battle_hint_chat'), _DEFAULT['battle_hint_chat'])
        out['battle_hint_local'] = out['battle_hint_chat']
    else:
        out['battle_hint_local'] = _DEFAULT['battle_hint_local']
        out['battle_hint_chat'] = out['battle_hint_local']
    mc = merged.get('min_confidence', _DEFAULT['min_confidence'])
    mc_val, mc_bad, mc_raw = _parse_min_confidence(mc)
    out['min_confidence'] = mc_val
    if mc_bad:
        common.info('[SmartCoach][settings] invalid min_confidence=%s, using default=%d' % (
            mc_raw, _DEFAULT['min_confidence']))
    cats_in = merged.get('categories') or {}
    cats_out = dict(_DEFAULT['categories'])
    if isinstance(cats_in, dict):
        for ck, cv in cats_in.iteritems():
            if ck in cats_out:
                cats_out[ck] = _as_bool(cv, cats_out[ck])
            else:
                common.info('[SmartCoach] settings: unknown category ignored: %s' % ck)
    out['categories'] = cats_out
    try:
        delay = int(merged.get('postbattle_delay_sec', _DEFAULT['postbattle_delay_sec']))
        out['postbattle_delay_sec'] = max(0, min(60, delay))
    except Exception:
        out['postbattle_delay_sec'] = _DEFAULT['postbattle_delay_sec']
    try:
        bv = int(merged.get('battle_voice', _DEFAULT['battle_voice']))
        out['battle_voice'] = max(0, min(2, bv))
    except Exception:
        out['battle_voice'] = _DEFAULT['battle_voice']
    try:
        oy = float(merged.get('battle_overlay_y', _DEFAULT['battle_overlay_y']))
        out['battle_overlay_y'] = max(0.1, min(0.95, oy))
    except Exception:
        out['battle_overlay_y'] = _DEFAULT['battle_overlay_y']
    try:
        ow = int(merged.get('battle_overlay_width', _DEFAULT['battle_overlay_width']))
        out['battle_overlay_width'] = max(100, min(1920, ow))
    except Exception:
        out['battle_overlay_width'] = _DEFAULT['battle_overlay_width']
    try:
        od = float(merged.get('battle_overlay_duration', _DEFAULT['battle_overlay_duration']))
        out['battle_overlay_duration'] = max(0.5, min(15.0, od))
    except Exception:
        out['battle_overlay_duration'] = _DEFAULT['battle_overlay_duration']
    try:
        ofs = int(merged.get('battle_overlay_font_size', _DEFAULT['battle_overlay_font_size']))
        out['battle_overlay_font_size'] = max(8, min(72, ofs))
    except Exception:
        out['battle_overlay_font_size'] = _DEFAULT['battle_overlay_font_size']
    backend = merged.get('battle_overlay_backend', _DEFAULT['battle_overlay_backend'])
    if backend not in ('guiflash', 'text_gui', 'xvm_label'):
        backend = _DEFAULT['battle_overlay_backend']
    out['battle_overlay_backend'] = backend
    try:
        cy = float(merged.get('battle_coachbox_y', _DEFAULT['battle_coachbox_y']))
        out['battle_coachbox_y'] = max(0.05, min(0.95, cy))
    except Exception:
        out['battle_coachbox_y'] = _DEFAULT['battle_coachbox_y']
    try:
        cw = int(merged.get('battle_coachbox_width', _DEFAULT['battle_coachbox_width']))
        out['battle_coachbox_width'] = max(400, min(1920, cw))
    except Exception:
        out['battle_coachbox_width'] = _DEFAULT['battle_coachbox_width']
    try:
        cd = float(merged.get('battle_coachbox_duration', _DEFAULT['battle_coachbox_duration']))
        out['battle_coachbox_duration'] = max(2.0, min(12.0, cd))
    except Exception:
        out['battle_coachbox_duration'] = _DEFAULT['battle_coachbox_duration']
    try:
        cfs_raw = merged.get('battle_coachbox_font_size', _DEFAULT['battle_coachbox_font_size'])
        cfs = int(cfs_raw)
    except Exception:
        cfs = _DEFAULT['battle_coachbox_font_size']
    if 'battle_coachbox_font_size' not in merged or cfs < _VISUAL_FONT_FLOOR:
        if 'battle_coachbox_font_size' in merged and cfs < _VISUAL_FONT_FLOOR:
            mig_parts.append('font %d->%d' % (cfs, _VISUAL_FONT_FLOOR))
        out['battle_coachbox_font_size'] = _VISUAL_FONT_FLOOR
    else:
        out['battle_coachbox_font_size'] = max(_VISUAL_FONT_FLOOR, min(36, cfs))
    try:
        cba_raw = merged.get('battle_coachbox_bg_alpha', _DEFAULT['battle_coachbox_bg_alpha'])
        cba = float(cba_raw)
    except Exception:
        cba = _DEFAULT['battle_coachbox_bg_alpha']
    mig_alpha = _DEFAULT['battle_coachbox_bg_alpha']
    if 'battle_coachbox_bg_alpha' not in merged or cba < _VISUAL_ALPHA_FLOOR:
        if 'battle_coachbox_bg_alpha' in merged and cba < _VISUAL_ALPHA_FLOOR:
            mig_parts.append('bg_alpha %.2f->%.2f' % (cba, mig_alpha))
        out['battle_coachbox_bg_alpha'] = mig_alpha
    else:
        out['battle_coachbox_bg_alpha'] = max(_VISUAL_ALPHA_FLOOR, min(0.9, cba))
    try:
        cg = float(merged.get('battle_coachbox_min_gap', _DEFAULT['battle_coachbox_min_gap']))
        out['battle_coachbox_min_gap'] = max(0.5, min(8.0, cg))
    except Exception:
        out['battle_coachbox_min_gap'] = _DEFAULT['battle_coachbox_min_gap']
    out['battle_coachbox_y_guide'] = merged.get(
        'battle_coachbox_y_guide', _DEFAULT['battle_coachbox_y_guide'])
    tc = merged.get('battle_coachbox_text_color', _DEFAULT['battle_coachbox_text_color'])
    if isinstance(tc, basestring) and tc.strip():
        out['battle_coachbox_text_color'] = tc.strip()
    else:
        out['battle_coachbox_text_color'] = _DEFAULT['battle_coachbox_text_color']
    tlc = merged.get('battle_coachbox_title_color', _DEFAULT['battle_coachbox_title_color'])
    if isinstance(tlc, basestring) and tlc.strip():
        out['battle_coachbox_title_color'] = tlc.strip()
    else:
        out['battle_coachbox_title_color'] = _DEFAULT['battle_coachbox_title_color']
    rlc = merged.get('battle_coachbox_reason_color', _DEFAULT['battle_coachbox_reason_color'])
    if isinstance(rlc, basestring) and rlc.strip():
        out['battle_coachbox_reason_color'] = rlc.strip()
    else:
        out['battle_coachbox_reason_color'] = _DEFAULT['battle_coachbox_reason_color']
    out['battle_coachbox_shadow'] = bool(
        merged.get('battle_coachbox_shadow', _DEFAULT['battle_coachbox_shadow']))
    out['battle_coachbox_outline'] = bool(
        merged.get('battle_coachbox_outline', _DEFAULT['battle_coachbox_outline']))
    style = merged.get('battle_advice_style', _DEFAULT['battle_advice_style'])
    if style not in _STYLE_KEYS:
        if 'battle_advice_style' in merged:
            common.info('[SmartCoach][settings] invalid battle_advice_style=%s, using normal' % style)
        style = _DEFAULT['battle_advice_style']
    elif 'battle_advice_style' not in merged:
        bv = out.get('battle_voice', _DEFAULT['battle_voice'])
        if bv <= 0:
            style = 'quiet'
        elif bv >= 2:
            style = 'active'
        else:
            style = 'normal'
    out['battle_advice_style'] = style
    out['battle_voice'] = _STYLE_VOICE.get(style, 1)
    try:
        mi = float(merged.get('battle_advice_min_interval', _DEFAULT['battle_advice_min_interval']))
        out['battle_advice_min_interval'] = max(0.5, min(30.0, mi))
    except Exception:
        out['battle_advice_min_interval'] = _DEFAULT['battle_advice_min_interval']
    try:
        mpb = int(merged.get('battle_advice_max_per_battle', _DEFAULT['battle_advice_max_per_battle']))
        out['battle_advice_max_per_battle'] = max(0, min(99, mpb))
    except Exception:
        out['battle_advice_max_per_battle'] = _DEFAULT['battle_advice_max_per_battle']
    if out['schema_version'] < 3:
        # Фон из глифов █ в клиенте не рисуется: тёмный текст нечитаем, а y=0.56 лежит на прицеле.
        out['battle_minimap_only'] = False
        out['battle_coachbox_y'] = max(out['battle_coachbox_y'], _DEFAULT['battle_coachbox_y'])
        out['battle_coachbox_text_color'] = _DEFAULT['battle_coachbox_text_color']
        out['schema_version'] = 3
        mig_parts.append('schema->3')
    _visual_mig_pending = bool(mig_parts)
    if mig_parts:
        common.log_info('[SmartCoach][settings] visual migrated %s' % ' '.join(mig_parts))
    return out


def load():
    global _cfg
    data = None
    path = _path()
    if path and os.path.isfile(path):
        try:
            with open(path, 'rb') as f:
                data = json.loads(f.read().decode('utf-8'))
        except Exception as ex:
            common.info('[SmartCoach][rules] settings read error: %s' % ex)
    if data is None:
        data = _vfs_defaults()
    if data is None:
        data = {}
    disk_missing = bool(path and not os.path.isfile(path))
    _cfg = _validate(data)
    if _visual_mig_pending and path and os.path.isfile(path):
        if _write_disk(path, _cfg):
            common.log_info('[SmartCoach][settings] visual migration saved')
    if disk_missing and path:
        if _write_disk(path, _cfg):
            common.log_info('[SmartCoach][settings] created default file')
    if common.guard_once('settings_loaded'):
        common.log_info('[SmartCoach][settings] ui_version=%s style=%s' % (
            common.VERSION, _cfg.get('battle_advice_style', 'normal')))
        common.info('[SmartCoach] settings loaded v%s' % common.VERSION)
        common.info('[SmartCoach] settings schema version: %d' % _cfg.get('schema_version', 1))
        if _cfg.get('legacy_random_hints'):
            common.info('[SmartCoach] legacy random hints enabled by user settings')
        else:
            common.info('[SmartCoach] legacy random hints disabled by default')
        for cat in CATEGORIES:
            if not is_category_enabled(cat):
                common.info('[SmartCoach] category disabled: %s' % cat)
        if hard_stabilize():
            common.log_info('[SmartCoach] hard_stabilize ON — minimal rule set only')
        else:
            common.log_info('[SmartCoach] smart mode: DNA + voice + full rules')
            common.log_info('[SmartCoach] Tactical Advisor enabled')
            common.log_info('[SmartCoach] battle hints: coachbox(text_gui) -> panel -> local')
    return _cfg


def _get():
    global _cfg
    if _cfg is None:
        load()
    return _cfg


def enabled():
    return bool(_get().get('enabled', True))


def min_confidence():
    base = int(_get().get('min_confidence', 60))
    delta = _STYLE_CONF_DELTA.get(battle_advice_style(), 0)
    return max(40, min(100, base + delta))


def battle_hints():
    return bool(_get().get('battle_hints', True))


def battle_minimap_only():
    """Тихий режим: в бою без текста/голоса, метки на миникарте работают.
    НЕ глушит разбор/запись боя, советы в ангаре и тактику (было: «всё пропало»)."""
    return bool(_get().get('battle_minimap_only', False))


def postbattle_analysis():
    return bool(_get().get('postbattle_analysis', True))


def dry_run():
    return bool(_get().get('dry_run', False))


def debug_rules():
    return bool(_get().get('debug_rules', False))


def legacy_random_hints():
    return bool(_get().get('legacy_random_hints', False))


def postbattle_popup():
    # «Окно разбора после боя» слито с «Разбор после боя»: показывать — значит разбирать
    return bool(_get().get('postbattle_analysis', True))


def show_startup_message():
    if battle_minimap_only():
        return False
    return bool(_get().get('show_startup_message', False))


def postbattle_delay_sec():
    return int(_get().get('postbattle_delay_sec', 10))


def advanced_menu():
    return bool(_get().get('advanced_menu', False))


def battle_hint_chat():
    return battle_hint_local()


def battle_hint_local():
    c = _get()
    if 'battle_hint_local' in c:
        return bool(c.get('battle_hint_local', True))
    return bool(c.get('battle_hint_chat', True))


def battle_hint_hud():
    return bool(_get().get('battle_hint_hud', False))


def battle_hint_flash():
    return bool(_get().get('battle_hint_flash', True))


def battle_hint_panel():
    return bool(_get().get('battle_hint_panel', True))


def battle_hint_center():
    return bool(_get().get('battle_hint_center', False))


def hard_stabilize():
    """False = полный умный режим; True = только базовые правила (откат)."""
    return bool(_get().get('hard_stabilize', False))


def tactical_advisor():
    return bool(_get().get('tactical_advisor', True))


def tactical_prebattle():
    return bool(_get().get('tactical_prebattle', True))


def tactical_early_check():
    return bool(_get().get('tactical_early_check', True))


def tactical_recorder_enabled():
    return bool(_get().get('tactical_recorder_enabled', False))


def tactical_recorder_auto_import():
    return bool(_get().get('tactical_recorder_auto_import', True))


def learn_from_battles():
    return bool(_get().get('learn_from_battles', True))


def battle_hint_test_mode():
    return bool(_get().get('battle_hint_test_mode', False))


def battle_advice_audit():
    return bool(_get().get('battle_advice_audit', False))


def battle_advice_style():
    st = _get().get('battle_advice_style', 'normal')
    return st if st in _STYLE_KEYS else 'normal'


def battle_trace_logging():
    return bool(_get().get('battle_trace_logging', False))


def smart_coach_debug_log():
    return bool(_get().get('smart_coach_debug_log', False))


def minimap_marker_test():
    """Скрытый dev-флаг: self-test маркера при старте боя (не в UI)."""
    return bool(_get().get('smart_coach_minimap_marker_test', False))


def visual_test():
    """Скрытый dev-флаг: CoachBox + маркер при старте боя (не в UI)."""
    return bool(_get().get('smart_coach_visual_test', False))


def battle_advice_min_interval():
    try:
        return float(_get().get('battle_advice_min_interval', 2.0))
    except Exception:
        return 2.0


def battle_advice_max_per_battle():
    try:
        return int(_get().get('battle_advice_max_per_battle', 0))
    except Exception:
        return 0


def battle_voice():
    """Болтливость голоса напарника в бою: 0 тихо, 1 норма, 2 часто."""
    try:
        return max(0, min(2, int(_get().get('battle_voice', 1))))
    except Exception:
        return 1


def tank_advice():
    return bool(_get().get('tank_advice', True))


def auto_tank_advice():
    return bool(_get().get('auto_tank_advice', True))


def battle_overlay_enabled():
    return bool(_get().get('battle_overlay_enabled', True))


def battle_overlay_y():
    try:
        return float(_get().get('battle_overlay_y', 0.64))
    except Exception:
        return 0.64


def battle_overlay_width():
    try:
        return int(_get().get('battle_overlay_width', 620))
    except Exception:
        return 620


def battle_overlay_duration():
    try:
        return float(_get().get('battle_overlay_duration', 3.5))
    except Exception:
        return 3.5


def battle_overlay_font_size():
    try:
        return int(_get().get('battle_overlay_font_size', 14))
    except Exception:
        return 14


def battle_overlay_fallback_panel():
    return bool(_get().get('battle_overlay_fallback_panel', False))


def battle_overlay_duplicate_to_panel():
    return bool(_get().get('battle_overlay_duplicate_to_panel', False))


def battle_overlay_safe_fallback():
    return bool(_get().get('battle_overlay_safe_fallback', False))


def battle_overlay_backend():
    b = _get().get('battle_overlay_backend', 'text_gui')
    if b not in ('guiflash', 'text_gui', 'xvm_label'):
        return 'text_gui'
    return b


def battle_coachbox_y():
    try:
        return float(_get().get('battle_coachbox_y', 0.56))
    except Exception:
        return 0.56


def battle_coachbox_width():
    try:
        return int(_get().get('battle_coachbox_width', 700))
    except Exception:
        return 700


def battle_coachbox_duration():
    try:
        return float(_get().get('battle_coachbox_duration', 5.0))
    except Exception:
        return 5.0


def battle_coachbox_font_size():
    try:
        return max(_VISUAL_FONT_FLOOR, int(_get().get('battle_coachbox_font_size', _VISUAL_FONT_FLOOR)))
    except Exception:
        return _VISUAL_FONT_FLOOR


def battle_coachbox_bg_alpha():
    try:
        return max(_VISUAL_ALPHA_FLOOR, float(_get().get(
            'battle_coachbox_bg_alpha', _DEFAULT['battle_coachbox_bg_alpha'])))
    except Exception:
        return _DEFAULT['battle_coachbox_bg_alpha']


def battle_coachbox_text_color():
    v = _get().get('battle_coachbox_text_color', '#FFFFFF')
    if isinstance(v, basestring) and v.strip():
        return v.strip()
    return '#FFFFFF'


def battle_coachbox_title_color():
    v = _get().get('battle_coachbox_title_color', '#FFD24A')
    if isinstance(v, basestring) and v.strip():
        return v.strip()
    return '#FFD24A'


def battle_coachbox_reason_color():
    v = _get().get('battle_coachbox_reason_color', '#FFF4B0')
    if isinstance(v, basestring) and v.strip():
        return v.strip()
    return '#FFF4B0'


def battle_coachbox_shadow():
    return bool(_get().get('battle_coachbox_shadow', True))


def battle_coachbox_outline():
    return bool(_get().get('battle_coachbox_outline', True))


def battle_coachbox_min_gap():
    try:
        base = float(_get().get('battle_coachbox_min_gap', 2.0))
    except Exception:
        base = 2.0
    gap = base * _STYLE_GAP_MUL.get(battle_advice_style(), 1.0)
    try:
        floor = float(_get().get('battle_advice_min_interval', 2.0))
        if floor > gap:
            gap = floor
    except Exception:
        pass
    return gap


def _write_disk(path, data):
    if not path:
        return False
    if 'battle_hint_local' in data:
        data['battle_hint_chat'] = bool(data.get('battle_hint_local', True))
    try:
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with open(path, 'wb') as f:
            f.write(json.dumps(data, indent=2, sort_keys=True).encode('utf-8'))
        return True
    except Exception as ex:
        common.log_info('[SmartCoach] settings write error: %s' % ex)
        return False


def save():
    global _cfg
    path = _path()
    if not path:
        return False
    ok = _write_disk(path, _get())
    if ok:
        common.log_info('[SmartCoach] settings saved')
    return ok


def sanity_run_visual_migration_tests():
    """(missed, label) — миграция старых coachbox значений."""
    out = _validate({
        'battle_coachbox_font_size': 20,
        'battle_coachbox_bg_alpha': 0.55,
    })
    tests = []
    tests.append((out.get('battle_coachbox_font_size') != 24, 'migrate_font_20'))
    tests.append((float(out.get('battle_coachbox_bg_alpha', 0)) < 0.82, 'migrate_alpha_055'))
    fresh = _validate({})
    tests.append((fresh.get('battle_coachbox_font_size', 0) < 24, 'default_font_ge_24'))
    tests.append((float(fresh.get('battle_coachbox_bg_alpha', 0)) < 0.82, 'default_alpha_ge_082'))
    return tests


def toggle_enabled():
    from gui.mods.smart_guide.smart_coach import settings_bridge
    return settings_bridge.toggle_enabled()


def is_category_enabled(cat):
    cats = _get().get('categories') or {}
    return bool(cats.get(cat, True))
