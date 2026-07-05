# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — шина событий (pub/sub)."""
from __future__ import print_function

_subs = {}


def subscribe(event, handler):
    _subs.setdefault(event, []).append(handler)


def unsubscribe(event, handler):
    lst = _subs.get(event, [])
    if handler in lst:
        lst.remove(handler)


def publish(event, **payload):
    for fn in list(_subs.get(event, ())):
        try:
            fn(**payload)
        except Exception as ex:
            try:
                from gui.mods.smart_guide import common
                common.info('coach2 bus %s: %s' % (event, ex))
            except Exception:
                pass
