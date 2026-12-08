/**
 * Battle interface text fields.
 * Текстовые поля боевого интерфейса.
 */
{
  // Definitions.
  // Шаблоны.
  "def": {
    // Header of the log of applied damage.
    // Заголовок лога нанесенного урона.
    // x: отступ от левого края ушей (Lesta): +300 уводило лог к центру; ~110 — ближе к колонке союзников.
    "hitLogHeader": {
      "enabled": true,
      "updateEvent": "PY(ON_TOTAL_EFFICIENCY), ON_PANEL_MODE_CHANGED",
      "x": "{{pp.mode=0?{{battletype-key=epic_battle?100|{{py:sum({{pp.widthLeft}}, 110)}}}}|{{py:sum({{pp.widthLeft}}, 110)}}}}",
      "y": 120,
      "width": 540,
      "height": 28,
      "layer": "top",
      "screenHAlign": "left",
      "screenVAlign": "top",
      "textFormat": { "color": "0xE8E4DC", "size": 13 },
      "format": "{{py:xvm.totalDamage=0?<font face='Tahoma' size='13' color='#E8E4DC'>Проб:<font color='#FFFFFF'>0</font> x <font color='#FFFFFF'>0</font> Посл:<font color='#FFFFFF'>0</font></font>|<font face='Tahoma' size='13' color='#E8E4DC'>Проб:<font color='#FF5555'><b>#{{py:xvm.numberHitsDealt}}</b></font> x <font color='{{py:xvm.totalDamageColor}}'><b>{{py:xvm.totalDamage}}</b></font> Посл:<font color='{{py:xvm.dmgKindColor}}'><b>{{py:xvm.dmg}}</b></font></font>}}",
      "shadow": { "distance": 1, "angle": 90, "color": "0x000000", "alpha": 92, "blur": 5, "strength": 2.2 }
    },
    // Нанесённый: только format={{py:xvm.hitLog.log}}; строки в hitLog.xc. Не отключать — иначе лог не рисуется.
    "hitLogBody": {
      "enabled": true,
      "updateEvent": "PY(ON_HIT_LOG), ON_PANEL_MODE_CHANGED",
      "x": "{{pp.mode=0?{{battletype-key=epic_battle?100|{{py:sum({{pp.widthLeft}}, 110)}}}}|{{py:sum({{pp.widthLeft}}, 110)}}}}",
      "y": 154,
      "width": 480,
      "height": 300,
      "layer": "top",
      "screenHAlign": "left",
      "screenVAlign": "top",
      "textFormat": { "color": "0xE8E4DC", "size": 13 },
      "shadow": { "distance": 1, "angle": 90, "color": "0x000000", "alpha": 92, "blur": 5, "strength": 2.2 },
      "format": "{{py:xvm.hitLog.log}}",
      "mouseEvents": {
        "mouseDown": "hitLog_mouseDown",
        "mouseUp": "hitLog_mouseUp",
        "mouseMove": "hitLog_mouseMove",
        "mouseWheel": "hitLog_mouseWheel"
      }
    },
    // Background of the log of applied damage.
    // Подложка лога нанесенного урона.
    "hitLogBackground": {
      "enabled": false,
      "$ref": { "path":"def.hitLogBody" },
      "format": "{{py:xvm.hitLog.log.bg}}"
    },
    // Panel with total player efficiency.
    // Панель с общей эффективностью игрока.
    "totalEfficiency": {
      "enabled": true,
      "updateEvent": "PY(ON_TOTAL_EFFICIENCY), ON_PANEL_MODE_CHANGED",
      "x": "{{pp.mode=0?{{battletype-key=epic_battle?240|5}}|{{py:sum({{pp.widthLeft}},96)}}}}",
      "y": "{{pp.mode=0?{{battletype-key=epic_battle?55|65}}|48}}",
      "width": "{{py:xvm.isStuns?390|300}}",
      "height": 24,
      "textFormat": { "size": 15, "bold": true },
      "shadow": { "distance": 1, "angle": 90, "color": "0x000000", "alpha": 92, "blur": 5, "strength": 2.2 },
      "format": "<textformat tabstops='[50,98,146,194,242]' leading='-3'><img src='xvm://res/icons/Efficiency/damage.png' vspace='-2'> <font color='{{py:xvm.totalDamageColor}}'><b>{{py:xvm.totalDamage}}</b></font><tab><img src='xvm://res/icons/Efficiency/assist.png' vspace='-2'> <font color='{{py:xvm.totalAssistColor}}'><b>{{py:xvm.totalAssist}}</b></font><tab><img src='xvm://res/icons/Efficiency/reflect.png' vspace='-2'> <font color='{{py:xvm.totalBlockedColor}}'><b>{{py:xvm.totalBlocked}}</b></font><tab><img src='xvm://res/icons/Efficiency/discover.png' vspace='-2'> <font color='{{py:xvm.detectionColor}}'><b>{{py:xvm.detection}}</b></font><tab><img src='xvm://res/icons/Efficiency/stun.png' vspace='-2'> <font color='{{py:xvm.totalStunColor}}'><b>{{py:xvm.totalStun}}</b></font><tab><font size='15' color='{{c:wn8}}'><b>{{wn8}}</b></font></textformat>"
    },
    // Total hp indicator.
    // Индикатор общего HP команд.
    "totalHP": {
      "enabled": false,
      "updateEvent": "PY(ON_UPDATE_HP)",
      "x": 0,
      "y": 45,
      "screenHAlign": "center",
      "align": "center",
      "shadow": { "distance": 1, "angle": 90, "alpha": 80, "blur": 5, "strength": 1.5 },
      "textFormat": { "font": "mono", "size": 18, "align": "center" },
      "format": "{{battletype-key!=epic_battle?{{py:xvm.total_hp.text}}}}"
    },
    // Avg damage on current vehicle.
    // Средний урон на текущей технике.
    "avgDamage": {
      "enabled": false,
      "updateEvent": "PY(ON_TOTAL_EFFICIENCY)",
      "x": -170,
      "y": 45,
      "screenHAlign": "center",
      "align": "right",
      "shadow": { "distance": 1, "angle": 90, "alpha": 80, "blur": 5, "strength": 1.5 },
      "textFormat": { "size": 15, "align": "center" },
      "format": "{{py:xvm.total_hp.avgDamage('{{l10n:avgDamage}}: ',{{py:xvm.totalDamage}})}}"
    },
    // Threshold necessary for achievements "High caliber".
    // Порог необходимый для получения достижения "Основной калибр".
    "mainGun": {
      "enabled": false,
      "updateEvent": "PY(ON_TOTAL_EFFICIENCY)",
      "x": 170,
      "y": 45,
      "screenHAlign": "center",
      "shadow": { "distance": 1, "angle": 90, "alpha": 80, "blur": 5, "strength": 1.5 },
      "textFormat": { "size": 15, "align": "center" },
      "format": "{{py:xvm.total_hp.mainGun('{{l10n:mainGun}}: ',{{py:xvm.totalDamage}})}}"
    },
    // Полученный: только format={{py:xvm.damageLog.log}}; строки в damageLog.xc.
    // Не ставить layer:top + широкий hitbox: 580×240 поверх панели снарядов съедает hover
    // у слотов 1–2 (AP/gold), слот 3 (HE) ещё торчит. Stock XVM: width~300, layer:bottom.
    // moveInBattle=false → mouseEnabled false, иначе прозрачный hitbox блокирует tooltips.
    "damageLog": {
      "enabled": true,
      "updateEvent": "PY(ON_HIT)",
      "x": "{{pp.mode=0?{{battletype-key=epic_battle?288|288}}|{{py:sum({{pp.widthLeft}}, 44)}}}}",
      "y": 90,
      "width": 360,
      "height": 210,
      "layer": "bottom",
      "screenHAlign": "left",
      "screenVAlign": "bottom",
      "mouseEnabled": false,
      "shadow": {
        "distance": "{{py:xvm.damageLog.log.shadow('distance')}}",
        "angle": "{{py:xvm.damageLog.log.shadow('angle')}}",
        "color": "{{py:xvm.damageLog.log.shadow('color')}}",
        "alpha": "{{py:xvm.damageLog.log.shadow('alpha')}}",
        "blur": "{{py:xvm.damageLog.log.shadow('blur')}}",
        "strength": "{{py:xvm.damageLog.log.shadow('strength')}}",
        "hideObject": "{{py:xvm.damageLog.log.shadow('hideObject')}}",
        "inner": "{{py:xvm.damageLog.log.shadow('inner')}}",
        "knockout": "{{py:xvm.damageLog.log.shadow('knockout')}}",
        "quality": "{{py:xvm.damageLog.log.shadow('quality')}}"
      },
      "textFormat": { "color": "0xF4EFE8", "size": 18 },
      "format": "{{py:xvm.damageLog.log}}"
    },
    // Background of the log of the received damage (see damageLog.xc).
    // Подложка лога полученного урона (см. damageLog.xc).
    "damageLogBackground": {
      "enabled": false,
      "$ref": { "path":"def.damageLog" },
      "format": "{{py:xvm.damageLog.log.bg}}"
    },
    // Display the last damage (hit) (see damageLog.xc).
    // Отображение последнего урона (попадания) (см. damageLog.xc).
    "lastHit": {
      "enabled": false,
      "updateEvent": "PY(ON_LAST_HIT)",
      "tweens": [
        // "damageLog"/"timeDisplayLastHit"
        [ "fromTo", 0.75, { "scaleX": 0, "scaleY": 0 }, { "scaleX": 1, "scaleY": 1 } ],
        [ "delay", 3.75 ],
        [ "fromTo", 0.5, { "scaleX": 1, "scaleY": 1 }, { "scaleX": 0, "scaleY": 0 } ]
      ],
      "x": "{{py:xvm.damageLog.lastHit.x}}",
      "y": "{{py:xvm.damageLog.lastHit.y}}",
      "width": 200,
      "height": 100,
      "layer": "bottom",
      "screenHAlign": "center",
      "screenVAlign": "center",
      "shadow": {
        "distance": "{{py:xvm.damageLog.lastHit.shadow('distance')}}",
        "angle": "{{py:xvm.damageLog.lastHit.shadow('angle')}}",
        "color": "{{py:xvm.damageLog.lastHit.shadow('color')}}",
        "alpha": "{{py:xvm.damageLog.lastHit.shadow('alpha')}}",
        "blur": "{{py:xvm.damageLog.lastHit.shadow('blur')}}",
        "strength": "{{py:xvm.damageLog.lastHit.shadow('strength')}}",
        "hideObject": "{{py:xvm.damageLog.lastHit.shadow('hideObject')}}",
        "inner": "{{py:xvm.damageLog.lastHit.shadow('inner')}}",
        "knockout": "{{py:xvm.damageLog.lastHit.shadow('knockout')}}",
        "quality": "{{py:xvm.damageLog.lastHit.shadow('quality')}}"
      },
      "textFormat": { "align": "center", "color": "0xF4EFE8", "size": 16 },
      "format": "{{py:xvm.damageLog.lastHit}}",
      "mouseEvents": {
        "mouseDown": "lastHit_mouseDown",
        "mouseUp": "lastHit_mouseUp",
        "mouseMove": "lastHit_mouseMove"
      }
    },
    // Background of the last damage (hit) (see damageLog.xc).
    // Подложка последнего урона (попадания) (см. damageLog.xc).
    "lastHitBackground": {
      "enabled": false,
      "$ref": { "path":"def.lastHit" },
      "format": "{{py:xvm.damageLog.lastHit.bg}}"
    },
    // Message in case of fire in vehicle.
    // Сообщение при возникновении пожара в технике.
    "fire": {
      "enabled": false,
      "updateEvent": "PY(ON_FIRE)",
      "x": 120,
      "y": 200,
      "width": 200,
      "height": 100,
      "alpha": "{{py:xvm.damageLog.fire}}",
      "layer": "bottom",
      "screenHAlign": "center",
      "screenVAlign": "center",
      "shadow": { "distance": 1, "angle": 90, "alpha": 80, "blur": 5, "strength": 3 },
      "textFormat": { "align": "center", "color": "0xF4EFE8", "size": 16 },
      "format": "{{l10n:fireMsg}}"
    },
    // Тащометр: справа на экране, слева от таймера боя (клиент: время в правом верхнем углу).
    // y ниже, чтобы не наезжать на подпись режима («Карта со случайными событиями» и т.п.).
    // Позицию можно перетаскивать мышью (Ctrl в бою для активации курсора), сохраняется между боями.
    "battleScore": {
      "enabled": true,
      "updateEvent": "PY(ON_TOTAL_EFFICIENCY), PY(ON_TACH_MOVE), ON_BATTLE_STATE_CHANGED, ON_VEHICLE_DESTROYED, ON_DAMAGE_CAUSED",
      "x": "{{py:wormuzz.tach_x()}}",
      "y": "{{py:wormuzz.tach_y()}}",
      "width": 340,
      "height": 34,
      "layer": "top",
      "screenHAlign": "right",
      "screenVAlign": "top",
      "shadow": { "enabled": true, "color": "0x000000", "distance": 0, "angle": 90, "alpha": 255, "blur": 4, "strength": 10 },
      "textFormat": { "align": "right", "color": "0xFFFFFF", "size": 18 },
      "format": "<font face='Tahoma' size='16' color='#FFFFFF'><b>Тащометр\u00A0</b></font><font face='Tahoma'>{{py:wormuzz.fmtTach()}}</font>",
      "mouseEnabled": true,
      "selectable": false,
      "mouseEvents": {
        "mouseDown": "tach_mouseDown",
        "mouseUp": "tach_mouseUp",
        "mouseMove": "tach_mouseMove"
      }
    },
    // HP над своей / при «сидении» на чужом танке — отключено по запросу (мешает; обычные маркеры XVM остаются).
    "attachHpStripe": {
      "enabled": false,
      "updateEvent": "ON_EVERY_FRAME, ON_MY_HP_CHANGED, ON_PLAYERS_HP_CHANGED, ON_BATTLE_STATE_CHANGED, ON_VEHICLE_DESTROYED, ON_CURRENT_VEHICLE_DESTROYED",
      "x": "{{py:wormuzz.attach_hp_x()}}",
      "y": "{{py:wormuzz.attach_hp_y()}}",
      "width": 260,
      "height": 88,
      "layer": "top",
      "screenHAlign": "left",
      "screenVAlign": "top",
      "shadow": { "enabled": true, "color": "0x000000", "distance": 0, "angle": 45, "alpha": 255, "blur": 2, "strength": 26, "inner": false, "knockout": false, "quality": 2 },
      "textFormat": { "align": "center", "color": "0xFFFFFF", "size": 13 },
      "format": "{{py:wormuzz.activeHpBar()}}"
    }
  }
}
