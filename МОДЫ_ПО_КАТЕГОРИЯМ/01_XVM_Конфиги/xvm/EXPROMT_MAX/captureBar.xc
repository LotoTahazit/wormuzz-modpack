/**
 * Capture bar.
 * Полоса захвата.
 */
{
  "captureBar": {
    // false - Disable.
    // false - отключить.
    "enabled": true,
    // Upper textfield offset in case of big font size.
    // Смещение верхнего поля вверх на случай больших размеров шрифтов.
    "primaryTitleOffset": 7,
    // Append plus to three capturers. Cant calculate more than three.
    // Дописывать плюс к тройке захватчиков. Невозможно рассчитать более трёх.
    "appendPlus" : true,
    // Capture format (macros allowed, see readme-en.txt).
    // Формат захвата (допускаются макроподстановки, см. readme-ru.txt).
    "enemy": { // Вражеской.
      // Upper textfield.
      // Верхнее текстовое поле.
      "primaryTitleFormat":   "<font face='Tahoma' size='11'><font size='11' color='#FCFCFC'><font color='#60FF00'>База атакована!</font>  <font size='11'>{{extra}}</font></font>",
      // Lower textfield.
      // Нижнее текстовое поле.
      "secondaryTitleFormat": "<font face='Tahoma' size='11'><font size='12' color='#00FF00'>{{points}}\u0025</font>",
      // Full capture text.
      // Текст полного захвата.
      "captureDoneFormat":    "<font face='Tahoma' size='11'><font size='14' color='#00FF00'>База захвачена!</font>    </font><font face='Tahoma' size='22' color='#00FF00'>@",
      // Extra text available after necessary calculations.
      // Дополнительный текст после необходимого расчета.
      "extra":"На захвате: <b><font color='#00FF00'>{{tanks}}</font></b>  Осталось: <b><font color='#00FF00'>{{time}}</font><b>",
      // Fields shadow
      // Тень полей.
      "shadow": {
        // Цвет.
        "color": "0x000000",
        // Opacity 0-100.
        // Прозрачность 0-100.
        "alpha": 32,
        // Blur 0-255; 6 is recommended.
        // Размытие 0-255; 6 рекомендовано.
        "blur": 1,
        // Intensity 0-255; 3 is recommended.
        // Интенсивность 0-255; 3 рекомендовано.
        "strength":10
      }
    },
    "ally": { // Союзников.
      "primaryTitleFormat":   "<font face='Tahoma' size='11'><font size='11' color='#352ea7'><font color='#d1cffa'>База атакована!</font>  <font size='11'>{{extra}}</font></font>",
      "secondaryTitleFormat": "<font face='Tahoma' size='11'><font size='12' color='#d1cffa'>{{points}}\u0025</font>",
      "captureDoneFormat":    "<font face='Tahoma' size='11'><font size='14' color='#d1cffa'>База захвачена!</font>    </font><font face='Tahoma' size='22' color='#d1cffa'>@",
      "extra":"На захвате: <b><font color='#d1cffa'>{{tanks}}</font></b>  Осталось: <b><font color='#d1cffa'>{{time}}</font><b>",
      "shadow": {
        "color": "0x000000",
        "alpha": 32,
        "blur": 1,
        "strength":10
      }
    }
  }
}
