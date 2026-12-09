# Этап 18. Accessibility pitch deck

## Статус

`завершён — структурная accessibility-проверка и исправления выполнены`

## Изменения

В `Презентация/pitch_deck_ПР5_5мин.html` добавлены:

- `role="img"`, `title`, `desc` и `tabindex` для четырёх SVG-графиков;
- `role="dialog"`, `aria-modal` и `aria-labelledby` для игровой карты;
- скрытый доступный заголовок overlay;
- `sr-only` utility class;
- сохранены focus-visible и reduced-motion правила.

## Проверка

- SVG-графики: 4;
- SVG descriptions: 4;
- dialog: 1;
- HTML parser: ошибок нет;
- keyboard focus на SVG и кнопках предусмотрен;
- `Escape` закрывает игровую карту;
- reduced-motion CSS присутствует.

## Ограничение

Полный screen-reader и manual keyboard walkthrough требует запуска в браузере; статический audit подтверждает семантические атрибуты и структуру.
