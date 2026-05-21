/**
 * Text substitutions.
 * Текстовые подстановки.
 */
{
  "texts": {
    // Text for {{vtype}}, {{v.type}} macros.
    // Текст для макросов {{vtype}}, {{v.type}}.
    "vtype": {
      // Text for light tanks / Текст для легких танков.
      "LT":  "&#x3A;",
      // Text for medium tanks / Текст для средних танков.
      "MT":  "&#x3B;",
      // Text for heavy tanks / Текст для тяжелых танков.
      "HT":  "&#x3F;",
      // Text for arty / Текст для арты.
      "SPG": "&#x2D;",
      // Text for tank destroyers / Текст для ПТ.
      "TD":  "&#x2E;"
    },
    // Text for {{marksOnGun}}, {{v.marksOnGun}} macros.
    // Текст для макросов {{marksOnGun}}, {{v.marksOnGun}}
    "marksOnGun": {
      "_0": "0",
      "_1": "1",
      "_2": "2",
      "_3": "3"
    },
    // Text for {{spotted}} macro.
    // Текст для макроса {{spotted}}
    "spotted": {
      "neverSeen": "<font color='{{c:spotted}}'><font face='CommonBullets' size='22' width='10' height='10'>=</font></font>",
      "lost": ${ "texts.spotted.neverSeen" },
      "revealed": ${ "texts.spotted.neverSeen" },
      "dead": "<font color='{{c:spotted}}'><font face='Tahoma' size='18' width='10' height='10'>+</font></font>",
      "neverSeen_arty": ${ "texts.spotted.neverSeen" },
      "lost_arty":      ${ "texts.spotted.lost" },
      "revealed_arty":  ${ "texts.spotted.revealed" },
      "dead_arty":      ${ "texts.spotted.dead" }
    },
    // Text for {{xvm-user}} macro.
    // Текст для макроса {{xvm-user}}
    "xvmuser": {
      // XVM with enabled statistics / XVM со включенной статистикой.
      "on": "on",
      // XVM with disabled statistics / XVM со выключенной статистикой.
      "off": "off",
      // Without XVM / Без XVM.
      "none": "none"
    },
    // Text for {{battletype}} macro.
    // Текст для макроса {{battletype}}
    "battletype": {
      // Неизвестный бой.
      "unknown": "unknown",
      // Случайный бой.
      "regular": "regular",
      // Тренировочный бой.
      "training": "training",
      // Ротный бой.
      "company": "company",
      // Турнир.
      "tournament": "tournament",
      // Клановый бой.
      "clan": "clan",
      // Учебный бой.
      "tutorial": "tutorial",
      // Командный бой.
      "cybersport": "cybersport",
      // Исторический бой.
      "historical": "historical",
      // Бой спецрежима (гонки, футбол и т.п.).
      "event_battles": "event_battles",
      // Вылазка.
      "sortie": "sortie",
      // Бой за укрепрайон.
      "fort_battle": "fort_battle",
      // Киберспортивный командный бой.
      "rated_cybersport": "rated_cybersport"
    },
    // Text for {{topclan}} macro.
    // Текст для макроса {{topclan}}
    "topclan": {
      "top": "top",
      "persist": "persist",
      "regular": ""
    }
  }
}