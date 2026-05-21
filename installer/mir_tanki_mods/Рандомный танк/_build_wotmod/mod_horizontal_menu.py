# -*- coding: utf-8 -*-
import BigWorld

_initialized = False
_scan_count = 0
_MAX_SCANS = 30


def _log(msg):
    print('[HorizontalMenu] %s' % str(msg))


def _periodicScan():
    global _scan_count
    _scan_count += 1
    if _scan_count > _MAX_SCANS:
        _log('Max scans reached, stopping.')
        return

    try:
        # Пробуем разные способы получить app
        app = None

        # Способ 1: через ServicesLocator
        try:
            from helpers import dependency
            from skeletons.gui.app_loader import IAppLoader
            appLoader = dependency.instance(IAppLoader)
            if appLoader is not None:
                app = appLoader.getApp()
        except Exception as e:
            if _scan_count <= 2:
                _log('dependency way: %s' % e)

        # Способ 2: через прямой импорт
        if app is None:
            try:
                from gui.app_loader import sf_lobby
                app = sf_lobby.getApp() if sf_lobby else None
            except Exception as e:
                if _scan_count <= 2:
                    _log('sf_lobby way: %s' % e)

        # Способ 3: через app_loader.g_appLoader
        if app is None:
            try:
                import gui.app_loader as al
                for attr in dir(al):
                    obj = getattr(al, attr, None)
                    if obj is not None and hasattr(obj, 'getApp'):
                        app = obj.getApp()
                        if app is not None:
                            _log('Found app via al.%s' % attr)
                            break
            except Exception as e:
                if _scan_count <= 2:
                    _log('app_loader way: %s' % e)

        if app is not None:
            _log('App found: %s (scan #%d)' % (type(app).__name__, _scan_count))
            _exploreApp(app)
            return
        else:
            BigWorld.callback(2.0, _periodicScan)

    except Exception as e:
        _log('Scan error: %s' % e)
        BigWorld.callback(2.0, _periodicScan)


def _exploreApp(app):
    """Исследуем объект приложения."""
    _log('=== Exploring App ===')
    attrs = [x for x in dir(app) if not x.startswith('_')]
    _log('Public attrs: %s' % str(attrs))

    # Ищем что-то с Flash/movie/root
    for attr in attrs:
        try:
            val = getattr(app, attr, None)
            if val is None:
                continue
            t = type(val).__name__
            if hasattr(val, 'numChildren'):
                _log('FLASH: app.%s type=%s children=%s' % (attr, t, val.numChildren))
                _dumpFlash(val, 0, 4)
                _findMenu(val)
                return
        except Exception:
            pass

    # Ищем через приватные атрибуты
    all_attrs = [x for x in dir(app)]
    for attr in all_attrs:
        try:
            val = getattr(app, attr, None)
            if val is None:
                continue
            if hasattr(val, 'numChildren'):
                _log('FLASH (private): app.%s children=%s' % (attr, val.numChildren))
                _dumpFlash(val, 0, 4)
                _findMenu(val)
                return
            # Ищем вложенные объекты с Flash
            if hasattr(val, 'movie') or hasattr(val, 'flashObject'):
                _log('Has movie/flash: app.%s type=%s' % (attr, type(val).__name__))
                sub = getattr(val, 'movie', None) or getattr(val, 'flashObject', None)
                if sub is not None and hasattr(sub, 'numChildren'):
                    _dumpFlash(sub, 0, 4)
                    _findMenu(sub)
                    return
        except Exception:
            pass

    _log('No Flash root found in app, retrying...')
    BigWorld.callback(3.0, _periodicScan)


def _hookHangarDirect():
    """Прямой хук Hangar с немедленным выводом."""
    try:
        from gui.Scaleform.daapi.view.lobby.hangar.Hangar import Hangar
        _log('Patching Hangar._populate directly...')

        _orig = Hangar._populate

        def _patched(self):
            _log('>>> Hangar._populate CALLED <<<')
            try:
                _orig(self)
            except Exception as e:
                _log('orig _populate error: %s' % e)
                raise

            _log('Hangar self type: %s' % type(self).__name__)

            # Сразу проверяем flashObject
            fo = getattr(self, 'flashObject', None)
            _log('flashObject: %s' % (type(fo).__name__ if fo else 'None'))

            if fo is not None:
                try:
                    _dumpFlash(fo, 0, 2)
                except Exception as e:
                    _log('dump error: %s' % e)

            # Также через callback
            BigWorld.callback(0.5, lambda: _delayedHangarCheck(self))
            BigWorld.callback(2.0, lambda: _delayedHangarCheck(self))
            BigWorld.callback(5.0, lambda: _delayedHangarCheck(self))

        Hangar._populate = _patched
        _log('Hangar._populate patched OK')
        return True
    except Exception as e:
        _log('Hangar patch failed: %s' % e)
        return False


def _delayedHangarCheck(hangar):
    _log('=== Delayed hangar check ===')
    try:
        fo = getattr(hangar, 'flashObject', None)
        _log('flashObject: %s' % (type(fo).__name__ if fo else 'None'))

        # Проверяем все атрибуты hangar
        interesting = []
        for attr in dir(hangar):
            try:
                val = getattr(hangar, attr, None)
                if val is not None and not callable(val) and not attr.startswith('__'):
                    t = type(val).__name__
                    if t not in ('bool', 'int', 'float', 'str', 'NoneType', 'list', 'dict', 'tuple'):
                        interesting.append('%s=%s' % (attr, t))
            except Exception:
                pass

        _log('Hangar objects: %s' % str(interesting[:20]))

        if fo is not None and hasattr(fo, 'numChildren'):
            _log('Flash children: %d' % fo.numChildren)
            _dumpFlash(fo, 0, 3)
            _findMenu(fo)
        else:
            # Пробуем через app
            _log('No flash on hangar, trying app...')
            _periodicScan()

    except Exception as e:
        _log('Delayed check error: %s' % e)


def _dumpFlash(obj, depth, max_depth):
    if depth > max_depth:
        return
    indent = '  ' * depth
    try:
        name = getattr(obj, 'name', '?')
        x = getattr(obj, 'x', '?')
        y = getattr(obj, 'y', '?')
        w = getattr(obj, 'width', '?')
        h = getattr(obj, 'height', '?')
        vis = getattr(obj, 'visible', '?')
        nc = 0
        try:
            nc = obj.numChildren
        except Exception:
            pass
        _log('%s[%s] x=%s y=%s w=%s h=%s vis=%s ch=%s' % (
            indent, name, x, y, w, h, vis, nc))
        for i in range(min(nc, 20)):
            try:
                child = obj.getChildAt(i)
                if child is not None:
                    _dumpFlash(child, depth + 1, max_depth)
            except Exception:
                _log('%s  [child %d] err' % (indent, i))
    except Exception as e:
        _log('%s[ERR] %s' % (indent, e))


def _findMenu(flash):
    _log('--- Searching menu ---')
    try:
        nc = 0
        try:
            nc = flash.numChildren
        except Exception:
            return
        for i in range(nc):
            try:
                child = flash.getChildAt(i)
                if child is None:
                    continue
                cname = str(getattr(child, 'name', ''))
                keywords = ['nav', 'menu', 'header', 'button',
                            'bar', 'side', 'left']
                for kw in keywords:
                    if kw in cname.lower():
                        _log('MATCH: %s' % cname)
                        _rearrange(child)
                        return
            except Exception:
                pass
    except Exception as e:
        _log('findMenu err: %s' % e)


def _rearrange(container):
    try:
        nc = container.numChildren
        _log('Rearranging %d items...' % nc)
        items = []
        for i in range(nc):
            try:
                c = container.getChildAt(i)
                if c is not None:
                    items.append({
                        'obj': c,
                        'y': float(getattr(c, 'y', 0)),
                        'w': float(getattr(c, 'width', 100)),
                        'name': str(getattr(c, 'name', '?'))
                    })
            except Exception:
                pass
        items.sort(key=lambda c: c['y'])
        container.x = 200
        container.y = 5
        cx = 0
        sp = 8
        for item in items:
            o = item['obj']
            o.x = cx
            o.y = 0
            w = item['w'] if item['w'] > 0 else 100
            cx += w + sp
            _log('  -> %s x=%d' % (item['name'], int(o.x)))
        _log('Done! width=%d' % cx)
    except Exception as e:
        _log('rearrange err: %s' % e)


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _log('=== v1.2.0 init ===')

    # Прямой хук Hangar._populate
    _hookHangarDirect()

    # Периодический скан через app
    BigWorld.callback(8.0, _periodicScan)

    _log('=== Init complete ===')


def fini():
    _log('unloaded')
