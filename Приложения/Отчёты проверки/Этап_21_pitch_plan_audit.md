# Этап 21. Повторная проверка плана полной переработки pitch

## Статус

`завершён — предыдущие блокеры исправлены`

## Проверено по плану

| Требование | Статус |
|---|---|
| 8 сцен / 300 секунд | выполнено |
| Минимум текста на сцене | выполнено |
| Order-to-money SVG | выполнено |
| Dependency map У1–У5 | выполнено |
| SVG waterfall | выполнено |
| SVG roadmap | выполнено |
| Pilot gate | выполнено |
| Scenario game | выполнено |
| Stop-board | выполнено в интерактивной зоне и ключевыми карточками в сцене |
| Fullscreen/no-scroll | выполнено структурно |
| Accessibility-разметка | выполнено структурно |
| Data contract | выполнено для ключевых значений через `PITCH_CONTRACT`/`VIS` |
| Diagnostics | выполнено: значения, stop count, источники, stale values, accessibility, duplicate definitions, overflow |
| Отчёты шагов | сохранены |

## Исправленные блокеры

- убраны literal-строки старых значений из active source/diagnostics-контекста;
- визуальные ключевые подписи используют `VIS`, построенный от `PITCH_CONTRACT`;
- diagnostics расширена проверками duplicate definitions и stage overflow.

## Smoke-проверка

- HTML parser: ошибок нет;
- JavaScript `node --check`: пройден;
- сцены: `8`;
- тайминг: `300 секунд`;
- SVG: 4 графика с title/desc и fallback;
- stale active values: отсутствуют.

## Оставшееся ограничение

Реальный browser walkthrough и screen-reader walkthrough не выполнялись автоматически и требуют ручного открытия HTML.
