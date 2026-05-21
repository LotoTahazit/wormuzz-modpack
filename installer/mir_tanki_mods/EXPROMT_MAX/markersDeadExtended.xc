/**
 * Options for dead with Alt markers.
 * Настройки маркеров для трупов с Alt.
 */
{
"def": {
          "textFields": [
            // Текстовое поле с именем игрока
            {
              "name": "Ник",             // название текстового поля, ни на что не влияет
              "visible": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y": -40,                       // положение по оси Y
              "alpha": 80,                    // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": null,                  // цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 15,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": true,                 //   обычный (false) или жирный (true)
                "italic": false                 //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": "0x000000",          //   цвет
                "angle": 45,                  //   угол смещения
                "strength": 200,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 1                     //   размер
              },
              "format": "<font color='#666666'>{{vehicle}}\n{{nick}}</font>"            // формат текста. См. описание макросов в readme-ru.txt
            }
        ]
 },
          "damageText": {                     // всплывающий урон
            "visible": true,                  //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -70,                         //   положение по оси Y
            "alpha": 100,                     //   прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
            "color": null,                    //   цвет (допускается использование динамического цвета, см. readme-ru.txt)
            "font": {                         //   параметры шрифта
              "name": "Tahoma",           //     название
              "size": 14,                     //     размер
              "align": "center",              //     выравнивание текста (left, center, right)
              "bold": false,                    //     обычный (false) или жирный (true)
              "italic": false                 //     обычный (false) или курсив (true)
            },
            "shadow": {                       //   параметры тени
              "alpha": 100,                   //     прозрачность
              "color": "0x000000",            //     цвет
              "angle": 45,                    //     угол смещения
              "strength": 517,                //     интенсивность
              "distance": 0,                  //     дистанция смещение
              "size": 6                       //     размер
            },
            "speed": 3,                       //   время отображения отлетающего урона
            "maxRange": 50,                   //   расстояние, на которое отлетает урон
      "damageMessage": "<font face='Tahoma' size='12'><font face='Tahoma' size='30'>+</font>-{{dmg}}\n Олень !</font>",       //   текст при обычном уроне (см. описание макросов в readme-ru.txt)
      "blowupMessage": "<font face='Tahoma' size='12'>БК!<font face='Tahoma' size='28'>,</font>-{{dmg}}\n Олень !</font>"      //   текст при взрыве боеукладки (см. описание макросов в readme-ru.txt)
  },
  "ally": {
          "healthBar": {                      // индикатор здоровья
            "visible": false,                  //   false - не отображать
            "x": -31,                         //   положение по оси X
            "y": -37,                         //   положение по оси Y
            "alpha": 100,                     //   прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
            "color": null,                    //   цвет основной (допускается использование динамического цвета, см. readme-ru.txt)
            "lcolor": null,                   //   цвет дополнительный (для градиента)
            "width": 100,                      //   ширина полосы здоровья
            "height": 8,                     //   высота полосы здоровья
            "border": {                       //   параметры подложки и рамки
              "alpha": 80,                    //     прозрачность
              "color": "0x000000",            //     цвет
              "size": 1                       //     размер рамки
            },
            "fill": {                         //   параметры оставшегося здоровья
              "alpha": 90                     //     прозрачность
            },                                //
            "damage": {                       //   параметры анимации отнимаемого здоровья
              "alpha": 80,                    //     прозрачность
              "color": "0xFFFFFF",                  //     цвет
              "fade": 1                       //     время затухания в секундах
            }
          },
          "vehicleIcon": {                    // иконка типа танка (тт/ст/лт/пт/арта)
            "visible": true,                  //   false - не отображать
            "showSpeaker": false,             //   true - Показывать спикер даже если visible=false
            "x": 0,                           //   положение по оси X
            "y": -16,                         //   положение по оси Y
            "alpha": 100,                     //   прозрачность
            "color": null,                    //   цвет (в данный момент не используется)
            "maxScale": 130,                  //   максимальный масштаб (~1.3 от базы)
            "scaleX": 0,                      //   смещение по оси X (?)
            "scaleY": 16,                     //   смещение по оси Y (?)
            "shadow": {                       //   параметры тени
              "alpha": 100,                   //     прозрачность
              "color": "0x000000",            //     цвет
              "angle": 45,                    //     угол смещения
              "strength": 120,                //     интенсивность
              "distance": 0,                  //     дистанция смещение
              "size": 1                       //     размер
            }
          },
          "contourIcon": {
            "visible": true,
            "x": 6,
            "y": -65,
            "alpha": 100,
            "color": "0x6FA86F",
            "amount": 44
          },
          "clanIcon": {                       // Иконка игрока/клана
            "visible": false,                 //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -67,                         //   положение по оси Y
            "w": 16,                          //   ширина
            "h": 16,                          //   высота
            "alpha": 100                      //   прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
          },
          "actionMarker": {                   // маркеры "Нужна помощь" и "Атакую"
            "visible": true,                  //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -100,                         //   положение по оси Y
            "alpha": 100                      //   прозрачность
          },
          "levelIcon": {                      // уровень танка
            "visible": false,                 //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -21,                         //   положение по оси Y
            "alpha": 100                      //   прозрачность
          },
          "damageText": {
            "$ref": {"path":"damageText"},
            "damageMessage": "<font face='xvm' size='30' color='#DDDDDD'>&#x77;</font>\n<font face='Arial Black' size='22' color='#DDDDDD'>-{{dmg}}</font>\n<font face='Arial Black' size='20' color='#FF4444'>ОЛЕНЬ!</font>",
            "blowupMessage": "<font face='xvm' size='30' color='#FF6633'>&#x77;</font>\n<font face='Arial Black' size='22' color='#DDDDDD'>-{{dmg}} БК!</font>\n<font face='Arial Black' size='20' color='#FF4444'>ОЛЕНЬ!</font>"
          },
          "damageTextPlayer": {
            "$ref": {"path":"damageText"},
            "damageMessage": "<font face='xvm' size='30' color='#DDDDDD'>&#x77;</font>\n<font face='Arial Black' size='22' color='#DDDDDD'>-{{dmg}}</font>\n<font face='Arial Black' size='20' color='#FF4444'>ОЛЕНЬ!</font>",
            "blowupMessage": "<font face='xvm' size='30' color='#FF6633'>&#x77;</font>\n<font face='Arial Black' size='22' color='#DDDDDD'>-{{dmg}} БК!</font>\n<font face='Arial Black' size='20' color='#FF4444'>ОЛЕНЬ!</font>"
          },
          "damageTextSquadman": {
            "$ref": {"path":"damageText"},
            "damageMessage": "<font face='xvm' size='30' color='#DDDDDD'>&#x77;</font>\n<font face='Arial Black' size='22' color='#DDDDDD'>-{{dmg}}</font>\n<font face='Arial Black' size='20' color='#FF4444'>ОЛЕНЬ!</font>",
            "blowupMessage": "<font face='xvm' size='30' color='#FF6633'>&#x77;</font>\n<font face='Arial Black' size='22' color='#DDDDDD'>-{{dmg}} БК!</font>\n<font face='Arial Black' size='20' color='#FF4444'>ОЛЕНЬ!</font>"
          },
          // Только ник/техника — «ОЛЕНЬ!» всплывает через damageMessage и улетает вверх
          "textFields": [
            {
              "name": "Ник", "visible": true, "x": 0, "y": -40, "alpha": 80, "color": null,
              "font": { "name": "Tahoma", "size": 15, "align": "center", "bold": true, "italic": false },
              "shadow": { "alpha": 100, "color": "0x000000", "angle": 45, "strength": 200, "distance": 0, "size": 1 },
              "format": "<font color='#666666'>{{vehicle}}\n{{nick}}</font>"
            }
          ]
        },
  "enemy": {
            "$ref": { "path": "ally" },
          "contourIcon": {
            "visible": true,
            "x": 6,
            "y": -65,
            "alpha": 100,
            "color": "0xC06060",
            "amount": 44
          },
          "damageText": {
            "$ref": {"path":"damageText"},
            "damageMessage": "<font face='xvm' size='30' color='#FFC800'>&#x77;</font>\n<font face='Arial Black' size='22' color='#FFC800'>-{{dmg}}</font>\n<font face='Arial Black' size='20' color='#FFC800'>В АНГАР!</font>",
            "blowupMessage": "<font face='xvm' size='30' color='#FF6633'>&#x77;</font>\n<font face='Arial Black' size='22' color='#FFC800'>-{{dmg}} БК!</font>\n<font face='Arial Black' size='20' color='#FFC800'>В АНГАР!</font>"
          },
          "damageTextPlayer": {
            "$ref": {"path":"damageText"},
            "damageMessage": "<font face='xvm' size='30' color='#FFC800'>&#x77;</font>\n<font face='Arial Black' size='22' color='#FFC800'>-{{dmg}}</font>\n<font face='Arial Black' size='20' color='#FFC800'>В АНГАР!</font>",
            "blowupMessage": "<font face='xvm' size='30' color='#FF6633'>&#x77;</font>\n<font face='Arial Black' size='22' color='#FFC800'>-{{dmg}} БК!</font>\n<font face='Arial Black' size='20' color='#FFC800'>В АНГАР!</font>"
          },
          "damageTextSquadman": {
            "$ref": {"path":"damageText"},
            "damageMessage": "<font face='xvm' size='30' color='#FFC800'>&#x77;</font>\n<font face='Arial Black' size='22' color='#FFC800'>-{{dmg}}</font>\n<font face='Arial Black' size='20' color='#FFC800'>В АНГАР!</font>",
            "blowupMessage": "<font face='xvm' size='30' color='#FF6633'>&#x77;</font>\n<font face='Arial Black' size='22' color='#FFC800'>-{{dmg}} БК!</font>\n<font face='Arial Black' size='20' color='#FFC800'>В АНГАР!</font>"
          }
        }
}
