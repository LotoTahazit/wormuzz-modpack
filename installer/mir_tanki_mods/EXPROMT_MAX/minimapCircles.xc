/**
 * Minimap circles. Only real map meters. Only for own unit.
 * Круги на миникарте. Дистанция только для своей техники.
 *
 * Доступные значения "distance":
 *   N           - число в метрах, статический круг
 *   "dynamic"   - реальный обзор танка (стоит/движется, бинокль и т.д.)
 *   "standing"  - обзор стоя
 *   "motion"    - обзор в движении
 *   "blindarea" - граница слепой зоны (50..445)
 */
{
  "circles": {
    "enabled": true,
    "view": [
      // 1. Свой засвет — реальный обзор твоего танка (синий, ярче — чтобы видно поверх жёлтого/красного)
      { "enabled": true, "distance": "dynamic", "scale": 1, "thickness": 2.0, "alpha": 95, "color": "0x33B5FF" },
      // 2. Тебя могут засветить — максимально возможный обзор противника = 445 м (жёлтый)
      { "enabled": true, "distance": 445,       "scale": 1, "thickness": 1.5, "alpha": 75, "color": "0xFFD24D" },
      // 3. Круг отрисовки техники = 564 м (красный)
      { "enabled": true, "distance": 564,       "scale": 1, "thickness": 1.5, "alpha": 70, "color": "0xFF5C5C" }
    ],
    "artillery": { "enabled": false, "thickness": 1, "alpha": 50, "color": "0xFFFF00" },
    "shell":     { "enabled": false, "thickness": 1, "alpha": 50, "color": "0xFF0000" },
    "special": []
  }
}
