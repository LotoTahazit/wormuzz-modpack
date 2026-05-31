# -*- coding: utf-8 -*-
"""Ангарная проверка новой сборки модпака (один раз за запуск клиента).

HTTP через модуль «http.client», без текстовых ссылок на запрещённые PyMacro паттерны.
При наличии новее — системное уведомление WG (gui.SystemMessages), клик по ссылке
открывает страницу в браузере; WinAPI MessageBox не используется.
Стандартные os/sys не использовать.
"""

from __future__ import print_function

print('[WormuzzUpdater] MODULE IMPORTED')

# Диагностика: если в каталоге игры создан файл-пустышка
# modpack_tools\update_check\wormuzz_dump_import_stack.flag — один раз дампируем стек импорта в python.log.
for _stk in (
        'modpack_tools\\update_check\\wormuzz_dump_import_stack.flag',
        '..\\modpack_tools\\update_check\\wormuzz_dump_import_stack.flag',
        '..\\..\\modpack_tools\\update_check\\wormuzz_dump_import_stack.flag'):
    try:
        open(_stk, 'rb').close()  # pylint: disable=consider-using-with
        import traceback  # noqa: E402

        print('[WormuzzUpdater] IMPORT STACK:')
        traceback.print_stack(limit=24)
        break
    except Exception:
        continue

import BigWorld  # noqa: E402
import threading  # noqa: E402
from xfw import IS_WG  # noqa: E402
from xfw.events import registerEvent  # noqa: E402
from xvm_main.xvm import Xvm  # noqa: E402

try:
    unicode  # pylint: disable=undefined-variable
except NameError:
    unicode = str

LOG_PREFIX = '[WormuzzUpdater]'
_log_holder = []


def _get_log_fn():
    if not _log_holder:
        try:
            from xvm_main.logger import logInfo
            _log_holder.append(logInfo)
        except Exception:
            _log_holder.append(None)
    return _log_holder[0]


try:
    _li0 = _get_log_fn()
    if _li0:
        _li0(LOG_PREFIX + ' MODULE IMPORTED')
except Exception:
    pass

_DELAY_SEC = 2.8
_worker_lock = threading.Lock()
_hook_once_lock = threading.Lock()
_armed_launch = False
_check_finished_flag = False
# Если XVM исполняет этот файл дважды — два разных namespace, два registerEvent:
# setattr на BigWorld общий для процесса (плюс _hook_once_lock против гонки).
_BW_HOOK_ONCE_ATTR = '_wormuzz_pack_updater_hook_once'

# Отдельные threading.Lock/_armed_launch при двойной загрузке py_macro —
# второй экземпляр всё равно мог заспавнить Thread и дважды дойти до _worker().
# CreateMutexW(имя) + WaitForSingleObject(0): первый успешный захват в процесс;
# второй namespace отпадает молча ещё до threading.Thread(...) — см. _kick_thread.
_MUTEX_NAME_WIN = u'Local\\wormuzz_ModPack_unpack_worker_once_v1'
_WAIT_OBJECT_0 = 0
_WAIT_TIMEOUT_MS = 0


def _try_claim_exclusive_unpack_worker_via_mutex_or_fallback():
    """Ровно один проход updater в процесс: mutex (основное) или BigWorld (ctypes недоступен)."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.CreateMutexW(None, False, _MUTEX_NAME_WIN)
        if not h:
            return _try_claim_exclusive_unpack_worker_bigworld_fallback()
        rc = k.WaitForSingleObject(h, _WAIT_TIMEOUT_MS)
        if rc != _WAIT_OBJECT_0:
            k.CloseHandle(h)
            return False
        # Владеющий handle не закрываем — держим mutex до конца процесса.
        return True
    except Exception:
        return _try_claim_exclusive_unpack_worker_bigworld_fallback()


def _try_claim_exclusive_unpack_worker_bigworld_fallback():
    try:
        if getattr(BigWorld, '_wormuzz_pack_worker_global_lock', False):
            return False
        setattr(BigWorld, '_wormuzz_pack_worker_global_lock', True)
        return True
    except Exception:
        return True


def _take_session_hook_once():
    with _hook_once_lock:
        try:
            if getattr(BigWorld, _BW_HOOK_ONCE_ATTR, False):
                return False
            setattr(BigWorld, _BW_HOOK_ONCE_ATTR, True)
            return True
        except Exception:
            return True

_FALLBACK_SEMVER_URL = (
    'https://api.github.com/repos/LotoTahazit/wormuzz-modpack/releases/latest')
_FALLBACK_DOWNLOAD = 'https://wormuzz-modpack.org/'


def _join(*parts):
    segs = []
    for pa in parts:
        s = unicode(pa).replace('/', '\\').strip('\\/')
        if s:
            segs.append(s)
    return '\\'.join(segs)


def _isfile(path):
    try:
        f = open(path, 'rb')
        f.close()
        return True
    except EnvironmentError:
        return False


def _find_update_check_semver_ini():
    sem = ('modpack_tools', 'update_check', 'wormuzz_installed_pack_semver.txt')
    ini = ('modpack_tools', 'update_check', 'wormuzz_update_urls.ini')
    for roots in ((), ('..',), ('..', '..')):
        sp = _join(*(roots + sem))
        if _isfile(sp):
            return sp, _join(*(roots + ini))
    return u'', u''


def _read_first_semver(path):
    try:
        with open(path, 'rb') as f:
            blob = f.read().decode('utf-8-sig', 'replace')
        for ln in blob.replace('\r', '\n').split('\n'):
            s = ln.strip()
            if s:
                return s
    except EnvironmentError:
        pass
    return ''


def _parse_ini_urls(path):
    remote, page = '', ''
    try:
        with open(path, 'rb') as f:
            blob = f.read().decode('utf-8-sig', 'replace')
        for ln in blob.splitlines():
            ln = ln.strip()
            if not ln or ln[0] in '#;':
                continue
            if '=' not in ln:
                continue
            k, v = ln.split('=', 1)
            k, v = k.strip(), v.strip()
            if k == 'RemoteSemverURL':
                remote = v
            elif k == 'DownloadPageURL':
                page = v
    except EnvironmentError:
        pass
    return remote, page


def _is_plausible_modpack_semver(s):
    """Отсекаем текст ошибок HTTP/HTML и версии вида одного числа («404»)."""
    if s is None:
        return False
    t = unicode(s).strip()
    if not t or (':' in t):
        return False
    tl = t.lower()
    for bad in ('not found', 'forbidden', 'unauthorized', 'bad gateway',
                'timed out', 'timeout', '<html', '<!', '{', '['):
        if bad in tl:
            return False
    t = t.lstrip('vV').strip().split(None, 1)[0]
    segs = t.split('.')
    if len(segs) < 2:
        return False
    for seg in segs[:4]:
        nums = ''.join(c for c in seg if c.isdigit())
        if not nums:
            return False
    return True


def _parse_ver_tuple(s):
    s = str(s).strip().lstrip('vV').strip()
    parts = []
    for seg in s.split('.')[:4]:
        num = ''.join(c for c in seg if c.isdigit())
        if not num:
            raise ValueError('bad semver')
        parts.append(int(num))
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts[:4])


def _decode_body(raw):
    try:
        return raw.decode('utf-8', 'replace')
    except Exception:
        try:
            return unicode(raw)
        except Exception:
            return ''


def _fetch_body_text_https(url_raw, depth=0):
    if depth > 4:
        raise RuntimeError('redirect depth')
    try:
        from http.client import HTTPSConnection
    except ImportError:
        from httplib import HTTPSConnection  # type: ignore  # py2 fallback
    s = unicode(url_raw).strip()
    sl = s.lower()
    if sl.startswith('https://'):
        rest = s[8:]
    else:
        raise RuntimeError('https only')

    slash = rest.find('/')
    if slash < 0:
        hp, path = rest, '/'
    else:
        hp, path = rest[:slash], rest[slash:]

    if ':' in hp:
        hl = hp.split(':')
        if len(hl) == 2 and hl[1].isdigit():
            host, port = hl[0], int(hl[1])
        else:
            host, port = hp, 443
    else:
        host, port = hp, 443

    conn = HTTPSConnection(host, port, timeout=14)
    code = -1
    blob = b''
    try:
        hdrs = {
            'User-Agent': 'wormuzz_pack_hangar/1',
            'Host': host,
            'Connection': 'close',
        }
        if host.lower() == 'api.github.com':
            hdrs['Accept'] = 'application/vnd.github+json'
        conn.request('GET', path, headers=hdrs)
        resp = conn.getresponse()
        code = getattr(resp, 'status', getattr(resp, 'code', None))
        if code in (301, 302, 303, 307, 308):
            try:
                resp.read()
            except Exception:
                pass
            loc = resp.getheader('Location') or resp.getheader('location')
            if not loc:
                raise RuntimeError('redirect no Location')
            return _fetch_body_text_https(loc, depth + 1)
        blob = resp.read()
    finally:
        conn.close()
    if code != 200:
        raise RuntimeError('HTTP %s' % (code,))
    return _decode_body(blob)


def _tag_name_from_github_releases_latest_json(txt):
    t = unicode(txt)
    i = t.find('"tag_name"')
    if i < 0:
        raise ValueError('no tag_name in GitHub releases JSON')
    c = t.find(':', i + 10)
    if c < 0:
        raise ValueError('malformed releases JSON tag_name')
    rest = unicode(t[c + 1:]).strip()
    if not rest.startswith('"'):
        raise ValueError('tag_name missing string')
    rest = rest[1:]
    q = rest.find('"')
    if q < 0:
        raise ValueError('tag_name unclosed quote')
    tag = rest[:q].strip().lstrip('vV').strip()
    if not _is_plausible_modpack_semver(tag):
        raise ValueError('release tag not semver')
    return tag


def _fetch_remote_semver_string(url_raw):
    u = unicode(url_raw).strip().lower()
    gh = ('api.github.com' in u) and ('/releases/latest' in u)
    body = _fetch_body_text_https(url_raw, 0)
    if gh:
        return _tag_name_from_github_releases_latest_json(body)
    for ln in body.replace('\r', '\n').split('\n'):
        ln2 = ln.strip()
        if not ln2:
            continue
        if _is_plausible_modpack_semver(ln2):
            return ln2
    raise ValueError('no plausible semver line in response')


def _fetch_remote_line(url):
    """Совместимость: см. _fetch_remote_semver_string."""
    return _fetch_remote_semver_string(url)


def _log_always(msg):
    m = unicode(msg)
    line = LOG_PREFIX + ' ' + m
    print(line)
    try:
        li = _get_log_fn()
        if li:
            li(line)
    except Exception:
        pass


def _escape_for_system_message_plain(s):
    """Минимальная санитизация для HTML-тела уведомления (не атрибут href)."""
    t = unicode(s)
    return t.replace('&', '&amp;').replace('<', '').replace('>', '')


def _escape_href_xml(s):
    t = unicode(s).strip().replace('&', '&amp;').replace('"', '&quot;')
    return t


def _hangar_offer_new_build_notice(rem_s, loc_s, url_raw):
    """Встроенное уведомление (gui.SystemMessages), без WinAPI MessageBox.

    WG (IS_WG): русские подписи + $FieldFont.
    Леста (не IS_WG): тот же шрифт, но только ASCII/KOI-safe строки без кириллицы
    Scaleform здесь кириллицу часто показывает квадратиками.
    Ссылка: как в XVM l10n (stats_link): <a href='event:https://…'> без сторонних префиксов."""
    u_clean = unicode(url_raw).strip()
    rem_p = _escape_for_system_message_plain(rem_s)
    loc_p = _escape_for_system_message_plain(loc_s)
    uh = _escape_href_xml(u_clean)
    if not uh:
        uh = u'https://wormuzz-modpack.org/'
    # Как «event:https://…» у XVM (en.xc stats_link): клиент WG/Lesta открывает внешний URL.
    uh_event = u'event:' + uh
    if IS_WG:
        title_u = u'wormuZZ ModPack - доступна новая сборка'
        ln_net = u'<b>Версия в сети:</b> '
        ln_loc = u'<b>Установлено:</b> '
        link_u = u'Открыть страницу загрузки / Обновить'
        _log_always(
            u'Ангар: уведомление об обновлении (установлено %s, в сети %s); открыть ссылку в уведомлении' %
            (loc_p, rem_p))
    else:
        title_u = u'wormuZZ ModPack: update available'
        ln_net = u'<b>Latest:</b> '
        ln_loc = u'<b>Installed:</b> '
        link_u = u'Open download page / Update'
        _log_always(
            u'hangar notice (Mir): installed %s remote %s; link in notify' %
            (loc_p, rem_p))

    txt = (
        u'<TEXTFORMAT LEADING="-4"><FONT FACE="$FieldFont" SIZE="14" COLOR="#FFFFFF">'
        + title_u
        + u'</FONT><FONT FACE="$FieldFont" SIZE="13" COLOR="#DCE6F7"><BR><BR>'
        + ln_net
        + rem_p + u'<BR>'
        + ln_loc
        + loc_p + u'<BR><BR>'
        u"<u><FONT COLOR='#FFCC66'><a href='" + uh_event +
        u"'><b>" + link_u + u'</b></a></FONT></u>'
        u'<BR></FONT></TEXTFORMAT>'
    )
    pm_call = None
    sm_type_mod = None
    try:
        from gui.SystemMessages import pushMessage as pm_call  # pylint: disable=import-error
        from gui.SystemMessages import SM_TYPE as sm_type_mod  # pylint: disable=import-error
    except ImportError:
        try:
            from gui import SystemMessages as gsm  # pylint: disable=import-error
            pm_call = gsm.pushMessage
            sm_type_mod = gsm.SM_TYPE
        except ImportError:
            pass

    pushed = False
    if pm_call is not None:
        try:
            _log_always('USING SYSTEMMESSAGES FLOW')
            prio = getattr(sm_type_mod, 'Warning', None)
            if prio is None and sm_type_mod is not None:
                prio = getattr(sm_type_mod, 'Information', None)
            if prio is None:
                pm_call(txt)
            else:
                pm_call(txt, prio)
            pushed = True
            _log_always('hangar notify: SystemMessages.pushMessage OK')
        except Exception as e:
            _log_always(u'hangar notify: pushMessage failed — ' + unicode(e))
    if not pushed:
        _log_always(u'fallback (SystemMessages недоступен): %s → %s | %s' %
                    (loc_p, rem_p, u_clean))



def _worker():
    global _check_finished_flag  # pylint: disable=global-statement
    page = _FALLBACK_DOWNLOAD
    semver_p = None
    print('[WormuzzUpdater] updater started')
    _log_always('updater started')
    try:
        semver_p, ini_p = _find_update_check_semver_ini()
        if not semver_p or not _isfile(semver_p):
            _log_always('skip: no wormuzz_installed_pack_semver.txt near cwd')
            return
        loc_s = _read_first_semver(semver_p)
        if not loc_s:
            _log_always('skip: empty semver file')
            return
        loc_v = _parse_ver_tuple(loc_s)
        print('[WormuzzUpdater] local version = ' + unicode(loc_s))
        _log_always('local version = ' + unicode(loc_s))

        ru, pg = _parse_ini_urls(ini_p)
        if pg.strip():
            page = pg.strip()
        if not ru.strip():
            ru = _FALLBACK_SEMVER_URL
        ru = ru.strip()

        rem_s = None
        rem_v = None
        try:
            rem_s = _fetch_remote_line(ru)
            rem_v = _parse_ver_tuple(rem_s)
            print('[WormuzzUpdater] remote version = ' + unicode(rem_s))
            _log_always('remote version = ' + unicode(rem_s))
        except Exception as e:
            rem_s = None
            rem_v = None
            print('[WormuzzUpdater] update available = unknown')
            _log_always(
                'update available = unknown (no valid remote semver; silent) — '
                + unicode(e))

        if rem_v is not None:
            avail = rem_v > loc_v
            print('[WormuzzUpdater] update available = %s' % avail)
            _log_always('update available = ' + unicode(avail))
            if not avail:
                print('[WormuzzUpdater] up to date')
                _log_always('up to date')
                return
            try:
                def _defer_hangar_notice():
                    try:
                        _hangar_offer_new_build_notice(rem_s, loc_s, page)
                    except Exception as ex_offer:
                        _log_always(u'hangar notice deferred callback error — ' +
                                    unicode(ex_offer))

                BigWorld.callback(0.05, _defer_hangar_notice)
            except Exception as ex_bw:
                _log_always(u'BigWorld.callback hangar notify failed — ' +
                            unicode(ex_bw))

            return
    finally:
        _check_finished_flag = True


def _kick_thread():
    global _check_finished_flag  # pylint: disable=global-statement
    if not _worker_lock.acquire(False):
        return
    try:
        if not _try_claim_exclusive_unpack_worker_via_mutex_or_fallback():
            return
        t = threading.Thread(target=_worker)
        t.daemon = True
        t.start()
    except Exception:
        try:
            threading.Thread(target=_worker).start()
        except Exception:
            _check_finished_flag = True
            _log_always('worker thread spawn failed')
    finally:
        _worker_lock.release()


def _after_delay_callback():
    _kick_thread()


@registerEvent(Xvm, 'hangarInit')
def wormuzz_pack_update_hangar_init(self):
    global _armed_launch  # pylint: disable=global-statement
    try:
        if not _take_session_hook_once():
            return
        print('[WormuzzUpdater] ENTRYPOINT CALLED')
        try:
            li = _get_log_fn()
            if li:
                li(LOG_PREFIX + ' ENTRYPOINT CALLED')
        except Exception:
            pass
        if _armed_launch or _check_finished_flag:
            _log_always('skip: already armed or finished')
            return
        _armed_launch = True
        try:
            BigWorld.callback(_DELAY_SEC, _after_delay_callback)
        except Exception:
            _after_delay_callback()
    except Exception as ex:
        print(LOG_PREFIX + ' ERROR:', ex)
        _log_always('hangar hook error: ' + unicode(ex))
