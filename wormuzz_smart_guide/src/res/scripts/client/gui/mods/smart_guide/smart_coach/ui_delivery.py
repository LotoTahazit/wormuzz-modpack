# -*- coding: utf-8 -*-
"""Smart Coach — гарантированный UI-вывод после ангара."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import postbattle_text

_pending = None
_startup_pending = None
_hangar_notice = None
_hangar_ready = False
_MAX_ATTEMPTS = 3
_SHOW_DELAY = 3.0


def _ui_log(msg):
    common.log_info('[SmartCoach][ui] ' + msg)


def reset_session():
    global _hangar_ready, _pending, _startup_pending, _hangar_notice
    _hangar_ready = False
    _pending = None
    _startup_pending = None
    _hangar_notice = None


def _log_postbattle_result(system_ok, local_ok, panel_ok, text):
    n = len(text) if text else 0
    _ui_log('postbattle shown system=%s local=%s panel=%s len=%d' % (
        'true' if system_ok else 'false',
        'true' if local_ok else 'false',
        'true' if panel_ok else 'false',
        n))
    if system_ok and not local_ok and not panel_ok:
        _ui_log('postbattle weak delivery system_only')


def queue_postbattle(text):
    global _pending
    if not text or not text.strip():
        return
    _pending = text.strip()
    _ui_log('postbattle queued')
    ensure_hangar_ready()
    if _hangar_ready:
        _schedule_postbattle_show()


def queue_startup(text):
    global _startup_pending
    if not text or not text.strip():
        return
    _startup_pending = text.strip()
    if _hangar_ready:
        _schedule_startup_show()


def ensure_hangar_ready():
    """Ангар уже открыт до загрузки мода — onAccountShowGUI мог не сработать."""
    if common.in_lobby() and not _hangar_ready:
        on_hangar_ready()
        return True
    return _hangar_ready


def queue_hangar_notice(text):
    global _hangar_notice
    if not text or not text.strip():
        return
    _hangar_notice = text.strip()
    _ui_log('hangar notice queued')
    ensure_hangar_ready()
    if _hangar_ready:
        _schedule_hangar_notice()


def on_hangar_ready():
    global _hangar_ready
    _hangar_ready = True
    _ui_log('hangar ready')
    _schedule_postbattle_show()
    _schedule_startup_show()
    _schedule_hangar_notice()


def _popup_enabled():
    try:
        from gui.mods.smart_guide.smart_coach import settings
        return settings.postbattle_popup()
    except Exception:
        return True


def _show_delay():
    delay = _SHOW_DELAY
    try:
        from gui.mods.smart_guide.smart_coach import settings
        delay = float(settings.postbattle_delay_sec())
    except Exception:
        pass
    if delay < _SHOW_DELAY:
        delay = _SHOW_DELAY
    return delay


def _schedule_postbattle_show():
    global _pending
    if _pending is None:
        return
    if not _popup_enabled():
        _ui_log('postbattle popup disabled by settings')
        _pending = None
        return
    try:
        BigWorld.callback(_show_delay(), lambda: show_pending_postbattle(1))
    except Exception:
        show_pending_postbattle(1)


def _schedule_startup_show():
    if _startup_pending is None:
        return
    try:
        BigWorld.callback(_SHOW_DELAY, lambda: _show_startup(1))
    except Exception:
        _show_startup(1)


def _schedule_hangar_notice():
    if _hangar_notice is None:
        return
    try:
        BigWorld.callback(1.5, lambda: _show_hangar_notice(1))
    except Exception:
        _show_hangar_notice(1)


def show_pending_postbattle(attempt=1):
    global _pending
    if _pending is None:
        return
    if not _popup_enabled():
        _ui_log('postbattle popup disabled by settings')
        _pending = None
        return
    if not common.in_lobby():
        if attempt < _MAX_ATTEMPTS:
            _ui_log('postbattle waiting lobby attempt=%d' % attempt)
            try:
                BigWorld.callback(2.0, lambda: show_pending_postbattle(attempt + 1))
            except Exception:
                pass
        else:
            text = postbattle_text.sanitize(_pending) if _pending else u''
            _log_postbattle_result(False, False, False, text)
            _ui_log('postbattle dropped after retries')
            _pending = None
        return
    text = postbattle_text.sanitize(_pending)
    system_ok, local_ok, panel_ok = common.deliver_postbattle(text)
    _log_postbattle_result(system_ok, local_ok, panel_ok, text)
    if system_ok or local_ok or panel_ok:
        _pending = None
        return
    _ui_log('postbattle show failed attempt=%d error=no_channel' % attempt)
    if attempt < _MAX_ATTEMPTS:
        try:
            BigWorld.callback(2.0, lambda: show_pending_postbattle(attempt + 1))
        except Exception:
            _ui_log('postbattle dropped after retries')
            _pending = None
    else:
        text = postbattle_text.sanitize(_pending) if _pending else u''
        _log_postbattle_result(False, False, False, text)
        _ui_log('postbattle dropped after retries')
        _pending = None


def _show_startup(attempt=1):
    global _startup_pending
    if _startup_pending is None:
        return
    if not common.in_lobby():
        if attempt < _MAX_ATTEMPTS:
            try:
                BigWorld.callback(2.0, lambda: _show_startup(attempt + 1))
            except Exception:
                _startup_pending = None
        return
    ok, err = common.show_user_message(_startup_pending)
    if ok:
        _ui_log('startup shown via SystemMessages')
        _startup_pending = None
    elif attempt < _MAX_ATTEMPTS:
        try:
            BigWorld.callback(2.0, lambda: _show_startup(attempt + 1))
        except Exception:
            _startup_pending = None
    else:
        _ui_log('startup dropped error=%s' % (err or 'unknown'))
        _startup_pending = None


def _show_hangar_notice(attempt=1):
    global _hangar_notice
    if _hangar_notice is None:
        return
    if not common.in_lobby():
        if attempt < _MAX_ATTEMPTS:
            try:
                BigWorld.callback(2.0, lambda: _show_hangar_notice(attempt + 1))
            except Exception:
                _hangar_notice = None
        return
    ok, err = common.show_user_message(_hangar_notice)
    if ok:
        _ui_log('hangar notice shown via SystemMessages')
        _hangar_notice = None
    elif attempt < _MAX_ATTEMPTS:
        _ui_log('hangar notice retry attempt=%d' % attempt)
        try:
            BigWorld.callback(2.0, lambda: _show_hangar_notice(attempt + 1))
        except Exception:
            _hangar_notice = None
    else:
        _ui_log('hangar notice dropped error=%s' % (err or 'unknown'))
        _hangar_notice = None
