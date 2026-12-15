# Набор дополнений карты: {{NAME}} ({{DATE}})

Для сборок: {{BUILDS}} · статус: **{{TAG}}**

## Состав

| Файл | Тип | SHA-256 |
|---|---|---|
{{FILE_ROWS}}

Типы: `MODxx.Z50` — меню/профиль · `.Z3D` — 3D LUT · `.D4P` — прямой LUT · `.H32` — оттенок · `.NKC` — кривая ·
`.GDE` — сетка · `.NKA` — приложение · `.NES` — игра (только собственная) · `.CFG` — настройки пользователя (в набор не класть).

## Установка

Скопировать файлы в корень карты рядом с `EG1630*.BIN` подходящей сборки. Прошивку менять не нужно.
Формат и команды `MODxx.Z50` — [z50-sd-mods/GUIDE.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md) ([`../../../z50-sd-mods/GUIDE.ru.md`](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md)).

## Исходники

LUT: `.cube` → `pack_cube.py X.cube X.Z3D`; исходные `.cube` — {{SOURCES}}.
