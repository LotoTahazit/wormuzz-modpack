/**
 * Main configuration file (hereinafter - the configuration).
 *
 * Attention! Use \n as linefeed character instead of <br> tag
 *
 * --------------------------------------------------------------------------
 * Esli vy vidite nizhe bessmyslennyj nabor simvolov - smenite kodirovku
 * na UTF8+BOM
 *
 * Главный конфигурационный файл (далее - конфиг).
 *
 * Внимание! Для перехода на новую строку используйте \n вместо тэга <br>
 *
 * Внимание! Кодировка файлов должна оставаться UTF8+BOM. В противном случае
 * вместо кириллицы в игре будут пустые глифы.
 * Для редактирования используйте Notepad++. http://goo.gl/y6iet
 * В случае блокнота Windows: Сохранить как -> Кодировка: UTF.
 */
{
  // Version of the config. Do not remove or change it unnecessarily.
  // Версия конфига. Не удаляйте и не изменяйте её без необходимости.
  "configVersion": "5.1.0",

  // automatically reload config. Can reduce performance.
  // автоматически перезагружать конфиг. Может понизить производительность.
  "autoReloadConfig": false,

  // Language used in mod
  // "auto" - automatically detect language from game client,
  // or specify file name located in res_mods/xvm/l10n/ (ex: "en")
  // Используемый язык в моде
  // "auto" - автоматически определять язык клиента игры,
  // или укажите имя файла в папке res_mods/xvm/l10n/ (например, "en")
  "language": "auto",

  // Game Region
  // "auto" - automatically detect game region from game client,
  // or specify one of: "RU", "EU", "NA", "ASIA", "KR", "CN"
  // Регион (игровой кластер)
  // "auto" - автоматически определять регион из клиента игры,
  // или укажите один из: "RU", "EU", "NA", "ASIA", "KR", "CN"
  "region": "auto",

  // Common config options. All settings information in the mod not being used.
  // Общие параметры конфига. Все параметры информационные, в моде не используются.
  "definition": {
    // Config author.
    // Автор конфига.
    "author": "EXPROMT_MAX",

    // Config description.
    // Описание конфига.
    "description": "Конфиг New Death с широкой полоской HP",

    // Address to config updates.
    // Адрес, где выкладываются обновления конфига.
    "url": "http://expromt-max.ru/forum/sborki-full/topic-162.html",

    // Config last modified.
    // Дата последней модификации конфига.
    "date": "26.04.2015",

    // Supported version of the game.
    // Поддерживаемая версия игры.
    "gameVersion": "0.9.7",

    // The minimum required version of the XVM mod.
    // Минимально необходимая версия мода XVM.
    "modMinVersion": "6.1.0"
  },

  // Parameters for login screen.
  // Параметры экрана логина.
  "login": ${ "login.xc":"login" },

  // Parameters for hangar.
  // Параметры ангара.
  "hangar": ${ "hangar.xc":"hangar" },

  // Parameters for userinfo window.
  // Параметры окна достижений.
  "userInfo": ${"userInfo.xc":"userInfo"},

  // General parameters for the battle interface.
  // Общие параметры боевого интерфейса.
  "battle": ${ "battle.xc":"battle" },

  // Frag counter panel.
  // Панель счёта в бою.
  "fragCorrelation": ${ "battle.xc":"fragCorrelation" },

  // XVM 13: hitLog отрисовывается через battleLabels (def.hitLogBody → py:xvm.hitLog.log)
  "battleLabels": ${ "battleLabels.xc":"labels" },
  "damageLog": ${ "damageLog.xc":"damageLog" },

  // Ingame crits panel by "expert" skill.
  // Внутриигровая панель критов от навыка "эксперт".
  "expertPanel": ${ "battle.xc":"expertPanel" },

  // Special XVM hotkeys.
  // Специальные горячие клавиши XVM.
  "hotkeys": ${ "hotkeys.xc":"hotkeys" },

  // Parameters of the Battle Loading screen.
  // Параметры экрана загрузки боя.
  "battleLoading": ${ "battleLoading.xc":"battleLoading" },

  // Parameters of the Battle Statistics form.
  // Параметры окна статистики по клавише Tab.
  "statisticForm": ${ "statisticForm.xc":"statisticForm" },

  // Parameters of the Players Panels ("ears").
  // Параметры панелей игроков ("ушей").
  "playersPanel": ${ "playersPanel.xc":"playersPanel" },

  // Parameters of the After Battle Screen.
  // Параметры окна послебоевой статистики.
  "battleResults": ${"battleResults.xc":"battleResults"},

  // Hit log (my hits calculator).
  // Лог попаданий (счетчик своих попаданий).
  "hitLog": ${ "hitLog.xc":"hitLog" },

  // Capture bar.
  // Полоса захвата.
  "captureBar": ${ "captureBar.xc":"captureBar" },

  // Minimap.
  // Миникарта.
  "minimap": ${ "minimap.xc":"minimap" },

  // Minimap (alternative mode).
  // Миникарта (альтернативный режим).
  "minimapAlt": ${"minimapAlt.xc":"minimap"},

  // Over-target markers.
  // Маркеры над танками.
  "markers": ${ "markers.xc":"markers" },

  // Color settings.
  // Настройки цветов.
  "colors": ${ "colors.xc":"colors" },

  // Options for dynamic transparency.
  // Настройки динамической прозрачности.
  "alpha": ${ "alpha.xc":"alpha" },

  // Text substitutions.
  // Текстовые подстановки.
  "texts": ${ "texts.xc":"texts" },

  // Icon sets.
  // Наборы иконок.
  "iconset": ${ "iconset.xc":"iconset" },

  // Vehicle names mapping.
  // Замена названий танков.
  "vehicleNames": ${ "vehicleNames.xc":"vehicleNames" },

  // Export data
  // Выгрузка данных
  "export": ${"export.xc":"export"},

  // Parameters for tooltips
  // Параметры всплывающих подсказок
  "tooltips": ${"tooltips.xc":"tooltips"},

  // Extra sounds settings
  // Настройки дополнительных звуков
  "sounds": ${"sounds.xc":"sounds"},

  // Constants.
  // Константы.
  "consts": {
  // Darking factors of vehicle class marks.
  // Коффициенты затемнения значков класса техники.
  "VM_COEFF_VMM": 0.88,		// vehicle markers manager (alive) / маркеры над танком (живые)
  "VM_COEFF_VMM_DEAD": 0.7,	// vehicle markers manager (dead) / маркеры над танком (мертвые) 
  "VM_COEFF_MM_PLAYER": 0.93,	// minimap (player) / игроки на миникарте
  "VM_COEFF_MM_BASE": 0.8,	// minimap (base) / базы на миникарте
  "VM_COEFF_FC": 0.93		// frag correlation / значки в панели счета
  }
}