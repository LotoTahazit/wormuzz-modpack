/**
 * Options for alive with Alt markers.
 * Настройки маркеров для живых с Alt.
 */
{
"def": {
          "textFields": [
		  
        // Текстовое поле ника
            {
              "name": "Ник",             // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y": "{{xvm-stat?-55|-37}}",                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": null,                  // цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 17,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": true,                 //   обычный (false) или жирный (true)
                "italic": false                 //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": "0x000000",          //   цвет
                "angle": 45,                  //   угол смещения
                "strength": 517,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 1.2                     //   размер
              },
              "format": "<font face='Tahoma' size='17' color='{{c:wn8}}'>{{name%.12s~..}}</font> <font size='14' color='{{c:wn8}}'>{{clannb}}</font>"
            },
        // Текстовое поле общей инфы
            {
              "name": "Инфа общая",             // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y": -36,                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": null,                  // цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 13,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": false,                 //   обычный (false) или жирный (true)
                "italic": false                 //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": "0x000000",          //   цвет
                "angle": 45,                  //   угол смещения
                "strength": 517,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 3.5                     //   размер
              },
              "format": "<font size='{{xvm-stat?13|0}}' color='#FFFFFF'>Общ -<font color='{{c:winrate}}'>{{winrate%d~%|--%}}</font>/<font color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%d~k|--k}}}}</font>/<font color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%d|----}}}}}}</font>"         // формат текста. См. описание макросов в readme-ru.txt
            },
            // Текстовое поле инфы по танку
            {
              "name": "Инфа по танку",             // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y":-5,                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": null,                  // цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 13,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": false,                 //   обычный (false) или жирный (true)
                "italic": false                 //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": "0x000000",          //   цвет
                "angle": 45,                  //   угол смещения
                "strength": 517,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 3.5                     //   размер
              },
              "format": "<font size='{{xvm-stat?13|0}}' color='#FFFFFF'>Танк-<font color='{{c:t-winrate}}'>{{t-winrate%d~%|--%}}</font>/<font color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%d~h|--h}}}}</font>/<font face='Tahoma' color='{{c:xte}}'>{{xte%s|--}}</font></font><font size='{{xvm-stat?0|13}}' color='#FFFFFF'>{{hp-ratio~%}}</font>"            // формат текста. См. описание макросов в readme-ru.txt
            }
        ]
 },
  "damageText": {                     // всплывающий урон — off: дубль с hit/damage log
            "enabled": false,                  //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -70,                         //   положение по оси Y
            "alpha": 100,                     //   прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
            "color": null,                    //   цвет (допускается использование динамического цвета, см. readme-ru.txt)
            "font": {                         //   параметры шрифта
              "name": "Tahoma",           //     название
              "size": 13,                     //     размер
              "align": "center",              //     выравнивание текста (left, center, right)
              "bold": true,                    //     обычный (false) или жирный (true)
              "italic": true                 //     обычный (false) или курсив (true)
            },
            "shadow": {                       //   параметры тени
              "alpha": 100,                   //     прозрачность
              "color": "0x000000",            //     цвет
              "angle": 45,                    //     угол смещения
              "strength": 400,                //     интенсивность
              "distance": 0,                  //     дистанция смещение
              "size": 6                       //     размер
            },
            "speed": 3,                       //   время отображения отлетающего урона
            "maxRange": 50,                   //   расстояние, на которое отлетает урон
            "damageMessage":"-{{dmg}}"      //   текст при уроне (см. описание макросов в readme-ru.txt)
  },
  "ally": {
          "vehicleIcon": {                    // иконка типа танка (тт/ст/лт/пт/арта)
            "enabled": false,
            "showSpeaker": false,
            "x": 0,
            "y": -16,
            "alpha": 100,
            "color": null,
            "maxScale": 130,
            "offsetX": 0,
            "offsetY": 16,
            "shadow": {
              "alpha": 100,
              "color": "0x000000",
              "angle": 45,
              "strength": 120,
              "distance": 0,
              "size": 1
            }
          },
          "healthBar": {
            "enabled": true,
            "x": -41,
            "y": -29,
            "alpha": 100,
            "color": "{{c:hp-ratio}}",
            "lcolor": "{{c:hp-ratio}}",
            "width": 120,
            "height": 10,
            "border": {
              "alpha": 80,
              "color": "0x000000",
              "size": 1
            },
            "fill": {
              "alpha": 90
            },
            "damage": {
              "alpha": 80,
              "color": "0xFFFFFF",
              "fade": 1
            }
          },
          "contourIcon": {
            "enabled": false,
            "x": 6,
            "y": -65,
            "alpha": 100,
            "color": "0x6FA86F",
            "amount": 0
          },
          "clanIcon": {                       // Иконка игрока/клана
            "enabled": false,                 //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -67,                         //   положение по оси Y
            "w": 16,                          //   ширина
            "h": 16,                          //   высота
            "alpha": 100                      //   прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
          },
          "actionMarker": {                   // маркеры "Нужна помощь" и "Атакую"
            "enabled": true,                  //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -100,                         //   положение по оси Y
            "alpha": 100                      //   прозрачность
          },
          "levelIcon": {                      // уровень танка
            "enabled": false,                 //   false - не отображать
            "x": 0,                           //   положение по оси X
            "y": -21,                         //   положение по оси Y
            "alpha": 100                      //   прозрачность
          },
          "damageText": {                     // всплывающий урон
            "$ref": {"path":"damageText"}
          },
          "damageTextPlayer": {
            "$ref": {"path":"damageText"}
          },
          "damageTextSquadman": {
            "$ref": {"path":"damageText"}
          },
          "vehicleDist": {
            "enabled": false,
            "x": 0,
            "y": -66,
            "alpha": 100,
            "align": "center",
            "textFormat": {
              "font": "$FieldFont",
              "size": 13,
              "color": null,
              "bold": false,
              "italic": false
            },
            "shadow": {
              "enabled": true,
              "distance": 0,
              "angle": 45,
              "color": "0x000000",
              "alpha": 100,
              "blur": 6,
              "strength": 2
            }
          },
          "hoverMarker": {
            "enabled": true,
            "x": 0,
            "y": -88,
            "alpha": 100,
            "glow": {
              "enabled": true,
              "x": 0,
              "y": 85,
              "alpha": 50
            }
          },
          "vehicleStatusMarker": {
            "enabled": true,
            "x": 0,
            "y": -92,
            "alpha": 100
          },
          "damageIndicator": {
            "enabled": true,
            "showText": true,
            "x": 53,
            "y": -27,
            "alpha": 100
          },
          // Блок текстовых полей
  "textFields": 
            ${"def.textFields"}
        },
  "enemy": {
            "$ref": { "path": "ally" },
          "contourIcon": {
            "enabled": false,
            "x": 6,
            "y": -65,
            "alpha": 100,
            "color": "0xC06060",
            "amount": 0
          }
        }
}
