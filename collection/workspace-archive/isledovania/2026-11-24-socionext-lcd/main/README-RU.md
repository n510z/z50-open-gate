# main — работа координатора в раунде 24.11.2026 (ЖК под Linux, эмулятор-рекордер, правки отчётов)

Итоговые документы: [`Z:\proshivka\mv10\docs\47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md),
[`Z:\proshivka\mv10\docs\48-LCD-LINUX-ROOT-CAUSE-AND-TESTS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/48-LCD-LINUX-ROOT-CAUSE-AND-TESTS-RU.md), [`Z:\proshivka\mv10\docs\49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md).
Правки отчётов вносились сценариями [`patch_doc48_v2.py`](patch_doc48_v2.py), [`patch_doc48_v3.py`](patch_doc48_v3.py), [`patch_doc47_v2.py`](patch_doc47_v2.py),
[`patch_doc47_v3.py`](patch_doc47_v3.py) (копии до правок — `_doc4x-before-*.md`).

| Папка | Состояние | Что там |
|---|---|---|
| `lcd\` | **актуально (версия 3: разделяющая схема A3 + правки A5)** | генератор `make_replay14.py` и файлы команд для USB-консоли Linux Z50. **T** = стоп слоёв → очистка флагов → строб `0x04281030` → старт DCORE → `peek 0x20145214` (успех = не 0). **A** `t1-lcdclk-strobe.txt` (только T); **B** `b-island3-then-strobe.txt` (остров захвата 3 включить → T); **C** `c-restore-bank2-then-strobe.txt` (банк 2 обратно к 0xDD9B090F → T); **D** `d-clksel-then-strobe.txt` (CLKSEL как в стоке → T; последний шаг `0x0428100C` на камере не выполнялся никогда); `u0-state-before.txt`; `u1-powergroup3-on.txt` (остров 3 запросным путём стока); `t4-pwm-backlight.txt` (12 каналов таймера; счётчик 0x2C01110C); `t3-evf-xga.txt` (XGA-тайминг на выводах ЖК, не видоискатель); `q3-restart-only.txt`. Порядок и риски — docs/48 §4 |
| `lcd\_v1-superseded-24-11\`, `lcd\_v2-superseded-24-11\` | устарело | прежние версии команд; во второй лежит снятый `t2-wake-strobe-restart.txt` («пробуждение блока» — такты движка 0x20070000, к дисплею не относится) |
| `lcd\q1/q2, replay-13-spi8.txt` | не нужно | SPI ch8 (0x2C0A0800) — порт сенсора (`firewere\firmware\include\hw\hw_map.h:16`) |
| `lcd\replay-12-exstop.txt` | запасной | запросы CLKSEL + `0x04280074 ← 0xC8` перед полным replay-10 |
| `emu-video\` | проверено исполнением (v3) | [`emurec.py`](emu-video/emurec.py) — кадры → MP4 (PyAV/libx264): selftest, watch (по содержимому файла), seq, pipe; `--idle`, `--segment`, `--frag`; [`test_emurec.sh`](emu-video/test_emurec.sh) + `out\TEST-LOG-v3-RU.txt`. На настоящем QEMU проверено агентом A2a (`a2-emulator\out\emu\watch-lcd-default.mp4`: 613 кадров) |
| `clkstop\` | опровергнуто | гипотеза «остановлены такты дисплея» неверна (в снимке живого вида CLKSTOP2/3 = Linux); полезен только [`decode_clkstop.py`](clkstop/decode_clkstop.py) (имена полей по SDK) |
| `spi8\` | справка | таблица USIO-устройств прошивки, сканер ссылок |
| `_replay10_structure.txt` | справка | структура replay-10 |

Если первое чтение `0x04281030` даст не `09032c00` — не продолжать.
Эталон стока для ЖК — `линукс\usbtrace\runs\lcd-probe-20261123\stock-lcdsnap\LCDSNAP.TXT`, не `52-diff.txt`.
Ни один опыт на камере не выполнялся: камера к ПК не подключена.
