# wormuZZ Tank Advisor Probe — Stage 0A (diagnostic only)

Не входит в installer / ModPack. Только локальная диагностика ангара WG.

Включить:
1. Скопировать diag_output/wormuzz.tank_advisor_probe.wotmod
   → <WoT>/mods/<version из version.xml>/
2. Создать/править:
   <WoT>/res_mods/configs/wormuzz/tank_advisor_probe.json
   {"enabled": true}
3. Запустить клиент → ангар → сменить танк.
4. Смотреть python.log: строки [wormuzz.tank_advisor.probe]

Выключить: enabled=false или удалить .wotmod.
