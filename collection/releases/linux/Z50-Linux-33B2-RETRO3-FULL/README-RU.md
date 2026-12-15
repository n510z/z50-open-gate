# Nikon Z50 · Linux 6.1.176 · 33B.2 + RETRO3 · 9 файлов (16.12.2026)

> Архивная документация. Ссылки на неопубликованные сборки заменены именами файлов.

**На пустой карте старого ZIP с пометкой FULL недостаточно.** В нём отсутствуют [DESK3D.SFS и MEDIA3D.SFS](../desktop-layers-33B2/README.ru.md). Первый нужен рабочему столу, второй содержит приложения. Для подготовки 11 файлов в PowerShell из корня `github2` выполните

```powershell
py -3.12 -B z50-linux/build_retro3.py --restore
```

[Инструкция по установке](https://github.com/n510z/z50-linux/blob/main/GUIDE.ru.md) · [English guide](https://github.com/n510z/z50-linux/blob/main/GUIDE.md)

## Состав (9 файлов, все сверены)

| Файл на карте | Откуда | SHA-256 |
|---|---|---|
| `SAPP.BIN`, `LNXSTG.BIN`, `INITRD.GZ`, `Z50.DTB`, `RETRO/PLAYER.TGZ` | RETRO3 (`sega-builds/20261216-005907`) | совпали со [`SHA256.txt`](SHA256.txt) RETRO3 |
| `ZIMAGE` | ядро 33B с DMA (`linux4-stageB/updates/20261215-224320`); 33B.2 и RETRO3 ядро не меняют | совпал со [`SHA256.txt`](SHA256.txt) 33B |
| `WIFI4V.BIN`, `SURF4V.TGZ`, `APPS4Z.BIN` | v32 (`linux4/output/20261215-162602`); ни одно обновление их не меняло | совпали со [`SHA256.txt`](SHA256.txt) v32 |

Полный список хешей — [SHA256.txt](SHA256.txt), хеш архива — [ZIP-SHA256.txt](ZIP-SHA256.txt), журнал сверки —
../../../tools/releases.log (`../../../tools/releases.log`). Пояснения авторов пакетов: [notes-RETRO3](notes-RETRO3/README-RU.md),
[notes-33B2](notes-33B2/CARD-33B2-RU.md).

## Установка

Скопируйте содержимое папки `card/` из результата `--restore` по [инструкции](https://github.com/n510z/z50-linux/blob/main/GUIDE.ru.md). Исторические `SHA256.txt` и `ZIP-SHA256.txt` рядом с этим README относятся только к старой девятке и её ZIP. Для новой карточки используйте манифест на 11 файлов из результата команды.

## Что внутри (по пакетам)

- **v32**: быстрые настройки и файловый менеджер на C, виртуальная клавиатура, касания, Wi-Fi с
  сохранением пароля, Bluetooth и 8BitDo Pro 2, аппаратный H.264 (видеоплеер z50play4k), ранняя
  заставка, выключение с возвратом в Nikon (exmcu27), звук WM8962 через SIO6 (pio32).
- **33A/33B**: ядро 33B с DMA, исправления звука.
- **33B.2**: колесо громкости (0–30, шкала справа), исправленный процесс звука, тесты в QEMU.
- **SEGA → SEGA2 → RETRO3**: PicoDrive для Sega, FCEUmm для NES (по умолчанию; Mednafen — кнопкой «Ядро»),
  Snes9x; прямой RGB565 на весь экран; звук pcm31; MOV со звуком PCM sowt 48 кГц.

## Что проверено, а что нет

| Проверка | Где | Результат |
|---|---|---|
| NES (тест-картридж) | QEMU | 60,16 такт/с, в тестовой очереди dropped=0 |
| SNES PAL / NTSC | QEMU | 50,07 / 60,15 такт/с |
| Sega, Sonic 1991 | QEMU | 59,46 такт/с; на камере (первая Sega) 46–51 |
| MOV со звуком | QEMU | 63 840 ненулевых отсчётов из 64 000 за 4 с |
| **Весь RETRO3 на физической Z50** | — | **не ставился** (`[QEMU]`) |
| 33B.2 после холодной загрузки (плавность, громкость, окна) | — | не измерено |

Известные ограничения: ALSA нет (звук только через pcm31), Bluetooth-аудио нет, HDMI и сенсор из Linux
недоступны, полный темп SNES со звуком на камере ранее не достигался (22,8–28,0 такта логики/с с временным pcm33 на v32, см.
[31-HANDOFF](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md)).

## Откат

Вернуть сохранённые файлы целиком набором. Альтернатива — пакеты из [../updates/](../updates) (там есть
`Z50-33A-rollback.zip`, `Z50-v32-rollback.zip`) или полная v32 из [../base-v32-full-20261215-162602/](../base-v32-full-20261215-162602).

## Сборка из исходников

[Сценарий и зависимости](https://github.com/n510z/z50-linux/blob/main/README.ru.md). Из корня `github2` запустите `py -3.12 -B z50-linux/build_retro3.py`. Сценарий пересобирает FCEUmm, PicoDrive и меню на базе 33B.2 и проверяет результаты по эталонным суммам.
