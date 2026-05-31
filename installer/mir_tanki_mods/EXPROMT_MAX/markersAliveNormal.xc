/**
 * Options for alive without Alt markers.
 * Настройки маркеров для живых без Alt.
 */
{
"def": {
            // Текстовое поле с названием танка
    "vehicle": {
              "name": "Название танка",       // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y": -35,                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": null,                  // цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 17,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": false,                 //   обычный (false) или жирный (true)
                "italic": true                //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": "0x000000",          //   цвет
                "angle": 45,                  //   угол смещения
                "strength": 517,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 1.2                     //   размер
              },
              "format": "{{vehicle}}"         // формат текста. См. описание макросов в readme-ru.txt
            },

            // Название танка над целью: без WN8 (он в ушах). Цвет только «свой/чужой».
    "nickAlly": {
              "name": "Ник",       // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y": -53,                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": null,
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 17,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": true,                 //   обычный (false) или жирный (true)
                "italic": false                 //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": ${"colors.xc":"def.uiBlack"},
                "angle": 45,                  //   угол смещения
                "strength": 517,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 1.2                     //   размер
              },
              "format": "<font face='Tahoma' size='17' color='#52B870'><b>{{vehicle}}</b></font>"
            },
    "nickEnemy": {
              "$ref": {"path": "def.nickAlly"},
              "format": "<font face='Tahoma' size='17' color='#E85858'><b>{{vehicle}}</b></font>"
            },
			
            // Текстовое поле с текущим здоровьем
    "hp": {
              "name": "Здоровье",             // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 0,                         // положение по оси X
              "y": -17,                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": "{{c:hp-ratio}}",            // HP → цвета из colors.hp_ratio
              "font": {                       // параметры шрифта
                "name": "Tahoma",         //   название
                "size": 17,                   //   размер
                "align": "center",            //   выравнивание текста (left, center, right)
                "bold": false,                  //   обычный (false) или жирный (true)
                "italic": true                 //     обычный (false) или курсив (true)
              },
              "shadow": {                     // параметры тени
                "alpha": 100,                 //   прозрачность
                "color": ${"colors.xc":"def.uiBlack"},
                "angle": 45,                  //   угол смещения
                "strength": 350,               //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 1                     //   размер
              },
              "format": "<font face='Tahoma' size='17' color='{{c:hp-ratio}}'>{{hp}}</font>"
            },
			// Текстовое поле эффективности по танку
    "xte": {
              "name": "xte",               //  название текстового поля, ни на что не влияет
              "enabled": true,                //  false - не отображать
              "x": 35,                        //  положение по оси X
              "y": -11,                       //  положение по оси Y
              "alpha": "{{a:t-battles|0}}",          //  прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": "{{c:xte}}",        //  цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       //  parameters / параметры
                "name": "Tahoma",
                "size": 12,
                "align": "center",
                "bold": false,
                "italic": false
              },
              "shadow": {                     //  parameters / параметры
                "alpha": "{{a:t-battles|0}}",
                "color": "0x000000",
                "angle": 45,
                "strength": 200,
                "distance": 0,
                "size": 1
              },
              "format": "<font color='{{c:xte}}'>{{xte%s|--}}</font>"
            },
			
            // Текстовое поле стоковой башни
    "turret": {
              "name": "Сток башня",       // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 49,                         // положение по оси X
              "y": -20,                        // положение по оси Y
              "format": "<img src='cfg://EXPROMT_MAX/img/EM-img/{{turret}}.png' width='16' height='16'>"         // формат текста. См. описание макросов в readme-ru.txt
            },
            // Статистика
    "stat": {
              "name": "Статистика",       // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x":-47,                         // положение по оси X
              "y": -21,                       // положение по оси Y
              "alpha": 100,                   // прозрачность (допускается использование динамической прозрачности, см. readme-ru.txt)
              "color": "{{c:r|#DBDBDB}}",     // цвет (допускается использование динамического цвета, см. readme-ru.txt)
              "font": {                       // параметры шрифта
                "name": "",         //   название
                "size": 17,                   //   размер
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
                "size": 1.2                     //   размер
              },
              "format": "<font face='Webdings' size='{{xvm-stat?18|0}}'>4</font>"         // формат текста. См. описание макросов в readme-ru.txt
            },
            // Рамка полосы
    "frame": {
              "name": "Рамка",       // название текстового поля, ни на что не влияет
              "enabled": true,                // false - не отображать
              "x": 12,                         // положение по оси X
              "y": -30,                       // положение по оси Y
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
                "strength": 0,              //   интенсивность
                "distance": 0,                //   дистанция смещение
                "size": 0                     //   размер
              },
              "format": "<img src='cfg://EXPROMT_MAX/img/EM-img/Svoy.png' width='121' height='35'>"         // формат текста. См. описание макросов в readme-ru.txt
            }
     },
  "damageText": {                     // всплывающий урон (я и взводники дамажим) — off: дубль с hit/damage log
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
            "enabled": true,                  //   false - не отображать
            "showSpeaker": false,             //   true - Показывать спикер даже если visible=false
            "x": 0,                           //   положение по оси X
            "y": -16,                         //   положение по оси Y
            "alpha": 100,                     //   прозрачность
            "color": null,                    //   цвет (в данный момент не используется)
            "maxScale": 130,
            "offsetX": 0,
            "offsetY": 16,
            "shadow": {                       //   параметры тени
              "alpha": 100,                   //     прозрачность
              "color": "0x000000",            //     цвет
              "angle": 45,                    //     угол смещения
              "strength": 120,                //     интенсивность
              "distance": 0,                  //     дистанция смещение
              "size": 1                       //     размер
            }
          },
          "healthBar": {
            "enabled": true,
            "x": -41,
            "y": -33,
            "alpha": 100,
            "color": "{{c:hp-ratio}}",
            "lcolor": "{{c:hp-ratio}}",
            "width": 120,
            "height": 10,
            "border": {
              "alpha": 65,
              "color": "0x000000",
              "size": 1
            },
            "fill": {
              "alpha": 100
            },
            "damage": {
              "alpha": 80,
              "color": "0xFFFFFF",
              "fade": 1
            }
          },
          "contourIcon": {
            "enabled": false,
            "x": 0,
            "y": -45,
            "alpha": 100,
            "color": "0x6FA86F",
            "amount": 0
          },
          "clanIcon": {                       // Иконка игрока/клана
            "enabled": false,                 //   убрана: меньше шума над танком
            "x": 0,                           //   положение по оси X
            "y": -70,                         //   положение по оси Y
            "w": 17,                          //   ширина
            "h": 17,                          //   высота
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
          "damageText": {                     // всплывающий урон(ВСЕМ от ВСЕХ обычный урон)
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
          // Название танка (цвет свой/чужой) + HP
          "textFields": [
            ${"def.nickAlly"},
            ${"def.hp"}
          ]
        },
  "enemy": {
            "$ref": { "path": "ally" },
          "healthBar": {
            "enabled": true,
            "x": -41,
            "y": -33,
            "alpha": 100,
            "color": "{{c:hp-ratio}}",
            "lcolor": "{{c:hp-ratio}}",
            "width": 120,
            "height": 10,
            "border": {
              "alpha": 65,
              "color": "0x000000",
              "size": 1
            },
            "fill": {
              "alpha": 100
            },
            "damage": {
              "alpha": 80,
              "color": "0xFFFFFF",
              "fade": 1
            }
          },
          "contourIcon": {
            "enabled": false,
            "x": 0,
            "y": -45,
            "alpha": 100,
            "color": "0xC06060",
            "amount": 0
          },
          "textFields": [
            ${"def.nickEnemy"},
            ${"def.hp"}
          ]
        }
}
