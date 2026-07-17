/**
 * Options for alive with Alt markers.
 * Настройки маркеров для живых с Alt.
 */
{
"def": {
          "textFields": [
            {
              "name": "Танк",
              "enabled": true,
              "x": 0,
              "y": -46,
              "alpha": 100,
              "font": {
                "name": "Tahoma",
                "size": 13,
                "align": "center",
                "bold": true,
                "italic": false
              },
              "shadow": {
                "alpha": 100,
                "color": "0x000000",
                "angle": 45,
                "strength": 350,
                "distance": 0,
                "size": 1
              },
              "format": "<font face='Tahoma' size='13' color='{{c:wn8}}'><b>{{vehicle}}</b></font>"
            },
            {
              "name": "WN8",
              "enabled": true,
              "x": 42,
              "y": -10,
              "alpha": 100,
              "font": {
                "name": "Tahoma",
                "size": 11,
                "align": "center",
                "bold": false,
                "italic": false
              },
              "shadow": {
                "alpha": 100,
                "color": "0x000000",
                "angle": 45,
                "strength": 180,
                "distance": 0,
                "size": 1
              },
              "format": "<font face='Tahoma' size='11' color='{{c:wn8}}'>{{wn8%4d|--}}</font>"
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
