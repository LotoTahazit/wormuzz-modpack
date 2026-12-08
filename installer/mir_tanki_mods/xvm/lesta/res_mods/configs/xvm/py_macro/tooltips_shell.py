"""
SPDX-License-Identifier: GPL-3.0-or-later
Copyright (c) 2013-2026 XVM Contributors

wormuZZ hardened for WG 2.4.2.x / Lesta:
Vanilla shell tooltips (speed / penetration) must never be lost when the
extra "vehicles using this shell" block fails.

Root cause of "slots 1-2 dead, only HE works":
CommonStatsBlockConstructor.construct is wrapped to append every vehicle that
uses the shell. AP/gold shells map to huge vehicle sets; building that block
could raise (or produce an oversized tooltip) and discard the whole tooltip
after vanilla base() already built damage/pen/speed. HE shells stay small,
so slot 3 still worked.
"""

import ResMgr
import nations
from gui.Scaleform.daapi.view.common.vehicle_carousel.carousel_data_provider import CarouselDataProvider
from gui.shared.formatters import text_styles
from gui.shared.tooltips import formatters
from gui.shared.tooltips.shell import CommonStatsBlockConstructor
from helpers import dependency
from helpers.i18n import makeString
from constants import ITEM_DEFS_PATH
from skeletons.gui.shared import IItemsCache

from xvm_main.logger import *
from xfw import *


shells = {}
myVehicles = set()
nation = None

# Cap the optional vehicle list so common AP/gold shells cannot blow up the tooltip.
_MAX_VEHICLES_LISTED = 40


def getShots():
    xmlPath = '%svehicles/%s/components/guns.xml' % (ITEM_DEFS_PATH, nation)
    section = ResMgr.openSection(xmlPath)
    shared = section['shared']
    result = {}
    for gun, val in shared.items():
        shots = val['shots']
        result.update({shot: (result.get(shot, set()) | {gun}) for shot in shots.keys()})
    return result


def getGuns():
    xmlPath = '%svehicles/%s/list.xml' % (ITEM_DEFS_PATH, nation)
    vehicles = ResMgr.openSection(xmlPath)
    result = {}
    for veh, v_v in vehicles.items():
        if (veh == 'Observer') or (veh == 'xmlns:xmlref'):
            continue
        i18n_veh = v_v['userString'].asString
        xmlPath = '%svehicles/%s/%s.xml' % (ITEM_DEFS_PATH, nation, veh)
        vehicle = ResMgr.openSection(xmlPath)
        if vehicle is None:
            warn('py_macro/tooltips_shell: %s is present in nation\'s list.xml but missing in VFS!' % xmlPath)
            continue
        turrets0 = vehicle['turrets0']
        result.update({gun: (result.get(gun, set()) | {makeString(i18n_veh)}) for turret in turrets0.values() for gun in turret['guns'].keys()})
    return result


def _safe_build_shell_maps():
    """Build nation->shell->vehicles maps; never abort py_macro load on one bad nation."""
    global nation
    built = {}
    for nat in nations.NAMES:
        nation = nat
        try:
            shots = getShots()
            guns = getGuns()
            built[nat] = {}
            for k_s, v_s in shots.iteritems():
                for gun in v_s:
                    built[nat][k_s] = built[nat].get(k_s, set()) | guns.get(gun, set())
        except Exception:
            err('py_macro/tooltips_shell: failed to index shells for nation=%s' % nat)
            built[nat] = {}
    return built


try:
    shells = _safe_build_shell_maps()
except Exception:
    err('py_macro/tooltips_shell: shell index unavailable; vehicle list disabled')
    shells = {}


def _format_vehicle_names(names):
    ordered = sorted(names)
    if len(ordered) > _MAX_VEHICLES_LISTED:
        ordered = ordered[:_MAX_VEHICLES_LISTED] + ['...']
    return ', '.join(ordered)


@overrideMethod(CommonStatsBlockConstructor, 'construct')
def CommonStatsBlockConstructor_construct(base, self):
    # Always keep the vanilla block (damage / penetration / speed).
    block = base(self)
    try:
        if not self.configuration.params:
            return block
        n_shell = shells.get(getattr(self.shell, 'nationName', None))
        if not n_shell:
            return block
        select_shell = n_shell.get(getattr(self.shell, 'name', None), set())
        if not select_shell:
            return block
        topPadding = formatters.packPadding(top=5)
        block.append(formatters.packTitleDescBlock(
            title=text_styles.middleTitle(makeString('#tooltips:quests/vehicles/header')),
            padding=formatters.packPadding(top=8)))
        if myVehicles:
            owned = select_shell & myVehicles
            others = select_shell - owned
            if owned:
                block.append(formatters.packTitleDescBlock(
                    title=text_styles.stats(_format_vehicle_names(owned)),
                    padding=topPadding))
            if others:
                block.append(formatters.packTitleDescBlock(
                    title=text_styles.standard(_format_vehicle_names(others)),
                    padding=topPadding))
        else:
            block.append(formatters.packTitleDescBlock(
                title=text_styles.standard(_format_vehicle_names(select_shell)),
                padding=topPadding))
    except Exception:
        err('py_macro/tooltips_shell: vehicle list skipped (vanilla shell tooltip kept)')
    return block


def updateMyVehicles():
    global myVehicles
    try:
        itemsCache = dependency.instance(IItemsCache)
        vehicles = itemsCache.items.getVehicles()
        myVehicles = {v.userName for v in vehicles.itervalues() if v.invID >= 0}
    except Exception:
        myVehicles = set()


@registerEvent(CarouselDataProvider, 'buildList')
def buildList(self):
    updateMyVehicles()
