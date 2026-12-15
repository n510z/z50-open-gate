# EG1630{{REV}} — {{TITLE}}

Дата сборки: {{DATE}} · база: {{PARENT}} · на камере: **{{CAMERA}}**

| Файл | SHA-256 |
|---|---|
| `EG1630{{REV}}.BIN` | `{{BIN_SHA}}` |
{{ARCHIVE_ROWS}}

## Что изменено относительно {{PARENT}}

- 

## Установка

1. Батарея ≥ 30 %, USB отключён. Сохраните на ПК текущий `EG1630*.BIN` и файлы карты.
2. Распакуйте `{{REV}}-card.zip` в корень карты, отформатированной в камере (на карте должен остаться ровно один `EG1630*.BIN`),
   или `{{REV}}-update.zip` поверх карты с предыдущей сборкой.
3. MENU → SETUP → Firmware version → обновление. Не выключать до конца.

Собрать этот же образ из официальной прошивки: `py z50fw.py build {{REV}} --package Z_50_0260.bin`
(FIRMWARE-BUILD ([`../../../z50-sd-mods/FIRMWARE-BUILD.ru.md`](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md))).

## Проверки

| Где | Что | Результат | Метка |
|---|---|---|---|
| сборщик | `build_*.py`, тесты рядом | | `[UNI]` |
| эмулятор | загрузка, MENU, запись MOV | | `[QEMU]` |
| камера | см. протокол испытания | не проводилось | — |

## Откат

Предыдущая сборка: `py z50fw.py build {{PARENT}} --package Z_50_0260.bin`, установка тем же путём.
Если камера не включается — [z50-sapp/docs/rescue-guide.ru.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md) ([`../../../z50-sapp/docs/rescue-guide.ru.md`](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md)).
