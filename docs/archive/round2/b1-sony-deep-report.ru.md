# B1 — глубокий разбор репозиториев Sony/ArcaneLantern: переносимые техники для Z50

[English version](b1-sony-deep-report.md)

> Архивный документ. Первоисточник: [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b1-sony-deep\REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b1-sony-deep/REPORT-RU.md), 2026-12-03.

Обозначения (теги оригинала приведены к латинским): Метки: [STATIC] статика в файлах репо; [CALC] мой расчёт (в составных формах: [CALC+HYP] расчёт плюс гипотеза, [HYP+CALC] гипотеза плюс расчёт, [CALC check] проверка арифметики расчётом, [CALC-hypothesis] расчётное предположение); [EXT] заявление авторов стороннего проекта (не проверено мной); [OUR-CAM] факт нашего проекта, проверенный нами на нашем железе (камера/образ); [OUR-BRIEF] факт из нашего брифа; [HYP] гипотеза.

Агент B1, раунд 2026-12-03 «LUT + open gate». Клоны: `<tmp>/z50-r2/dl/` (16 репо, shallow; исполняемый код из них не запускался; python — только `python -I -B` над JSON). Пути файлов ниже даны как `<репо>/<путь>` внутри `<tmp>/z50-r2/dl/`. Метки: [STATIC] статика в файлах репо, [CALC] мой расчёт, [EXT] заявление авторов (не проверено мной), [HYP] гипотеза.

---

## Q1. Битрейт и GOP: как поднимают 100M→300M, GOP I/P-only, All-Intra, cardspeed

### Что у них

**300M дизайн** (`ArcaneLantern_a7iv-open-gate-test/windows/tools/modding/designs/ogfile57r300m1_v4.json`, 310 патчей: 296 av-cam.bin + 14 libmpr.so):

- Битрейт хранится парой (shift, value) — 8 байт, ставка = `value << (shift+6)` бит/с:
```json
{"kind": "A2-rate", "file_off": "0x3b5478",
 "old": "0000000068201700", "new": "02000000a2e11100",
 "note": "profile key 101702: bit rate +0xac: 97.0 -> 300.0 million (shift and value 0, 1515624 -> 2, 1171874; the figures of Sony's own 5760x3240 profiles)"}
{"kind": "A2-rate", "file_off": "0x3b5480", "old": "07000000ae2f0000", "new": "0900000086280000",
 "note": "highest bit rate +0xb4: 100.0 -> 339.9 million ..."}
```
  Проверка арифметики [CALC]: 1171874·2^(2+6)=300 000 064 ≈300.0 млн; 10374·2^(9+6)=339 865 344 ≈339.9 млн; 1515624·2^6=97 000 000. Числа не «выдуманы» — скопированы из родных профилей Sony 5760×3240.
- Уровень кодека поднимают согласованно: `"A2-level": old "96" new "b7", "note": "level 150 -> 183 (Level 6.1: the level of Sony's own 300 Mbps 5760x3240 profiles)"` (HEVC); AVC `"33"->"3d"` (51→61).
- GOP «только I/P»: не GOP-поле, а MParam:
```json
{"kind": "A4-mparam", "file_off": "0x3b5463", "old": "03", "new": "01",
 "note": "profile key 101702: MParam 0x97: 3 -> 1 (EncConfig +0x18: I and P pictures only, no picture reordering; NParam/NdParam stay 24/24)"}
```
  плюс `A4-pred` PredMode +0x85: 3→1 «(sent at channel creation)». Т.е. N остаётся 24, убираются B-кадры и reordering. leogenot README: «5.7K uses I and P pictures only, so there are no duplicated (held) frames» + «HEVC recording's edit list starts at frame 0» (L3-elst: `csel w0,w1,w0,ls` → `mov w0,#0`, libmpr 0x11f4e0).
- Состоят из таблиц: `A0-unit` (unit-type таблица энкодера, ряд 3 → блоки 4K-класса: CD 14.2 MB, LD 100.8 MB, multi 50.8 MB, ES 138.7 MB), `A1-desc` (58 дескрипторов: поля +0x38/+0x3c = 0,1→2,6 «as every two-core descriptor»), `A2-profile` (116), `A2-rate` (33), `A2-level` (29), `A3-clip` (clip-format ряд), `L1-comb` (g_videoParamComb ряд: `000f7008`→`8016000f` = 3840×2160→5760×3840), `L4-mp4size` (9 мест, `mov w6,#0x870`→`#0xa00`, 2160→3840 в tkhd/stsd/PROF).
- **«too much blocking» при 100M** [EXT]: `ArcaneLantern_a7iv-open-gate-test/README.md` (Issues): «5.7K is now set to 300mbps, **100mbps caused too much blocking**. This is for X-AVC HS 24p NTSC currently. Image is now much cleaner.»
- **All-Intra (S-I)**: `designs/ogfilesi57_v1.json` — отдельный шаг ПОВЕРХ основного: 4 дескриптора (индексы 113/114/116/117, ключи 105205/105206/105208/209) + 16 профилей; меняется растр дескриптора +0x7e и профиля +0x04; в S-I профилях есть свои ряды планировщика:
```json
{"note": "profile key 105205: +0x4c: 5760 -> 8640 (1.5 x the width, as every S-I profile); rows for the first core +0x56: 1072 -> 1920 (half the picture in whole macroblock rows; the eight bytes between are written as they are)"}
```
  Бюджет Intra — из `ArcaneLantern_fx2-open-gate-test/PORT_NOTES.md`: «unit type 4 holds the intra need (CD 44.3 MB at 4K, **99.5 MB of 100.8 MB at 5.7K**)» и «S-I: unit type 4 ... row 2's order would not [hold the codec's need]».
- **cardspeed_apply**: `ArcaneLantern_fx30-open-gate-test/windows/tools/modding/designs/cardspeed_off_fx30_v1.json` + `PORT_NOTES.md` (раздел 2026-11-27): решение в `libmpr.so` `RateCheck::GetMediaTransferRateInh` (0x103c88); типы проверок, измеренные запуском функции в Unicorn:
  type1 ≥80 Мбит/с (Class10/U1), type2 >120 (V30), type3 >400+exFAT (V60), type4 >600 (V90), type5 >1350 (VPG200), type6 >2700. Патч = 2 NOP: `0x103dc8`/`0x103e68` `str w0,[x19]` (`600200b9`→`1f2003d5`). Важно для нас: **скорость карты берётся из класса карты**: «UHS U1 → 80, U3 → 240; video speed class V30 → 240, V60 → 480, V90 → 720, **the last two only on a UHS-II bus**». Тот же патч найден и эмулирован на 12 других телах (media_rate_summary.json). Т.е. on-UHS-I потолок отчёта = 240 Мбит/с (U3), даже если карта физически быстрее.
- **Бюджет карты/энкодера** (методика): `ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/og_beyond57k/README.md`: «Record 4:2:0 above about 25 MP. **The encoder's 4:2:2 10-bit reference frames would need about 100.7 MB at 6144 × 4096. Its frame-buffer block holds 100.8 MB.** 4:2:2 was not tried at these sizes» — сравнивают потребность W×H×байт×N_ref с размером блока менеджера памяти; порог выбирают «последний нативный вендорский» (300M = цифры профилей Sony 5760×3240; 339.9M = их hard cap).

### Что у нас и интеграция

Наша таблица `0x106459CC` (30×0x1C: {H<<16|W, freq, длит., 0, GOP N<<16|M, max, avg}) — плоская, без shift/value и без отдельного level-байта [OUR-BRIEF]. Перенос 1:1: (а) поля max/avg — аналоги +0xac/+0xb4; (б) GOP N<<16|M — наш аналог NParam: попробовать M→1 (или поле, отвечающее за B-кадры) при max ≥180; (в) не выдумывать числа: 200/168 уже доказаны у нас [OUR-CAM], следующий шаг 240/200 (потолок U3-отчёта; карты у нас UHS-I, реальный предел ~90–95 МБ/с ≈ 720–760 Мбит/с, но официально-гарантированных 240) [CALC+HYP]. Пороговый расчёт для open gate 3840×2560: 38400 MB/кадр × 24p ≈ 0.92 млн MB/с < наш предел кодера 1.28–1.31 млн [CALC] — запас ~1.4×, как у Sony 6528×4288 при 300M. Пример сайта — `out/z50-opengate-30p.json`.

---

## Q2. Переключатель кодека HEVC (mov w0,#2 → #7)

### Что у них (точный дифф и метод)

`ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/hevc25p.md` [STATIC] — полная документация:
```text
The app's wrapper `infra_wrapper_mpr::detail::mpr_SetMovieRecParam` (appFw.so 0x390f268) builds
the `mpr::movieRecParam` for each recording. Its file-format switch picks the VideoParamComb
(VPC) from [in+0x24] ...
| File format | 4:2:0 | 4:2:2 10-bit |
| XAVC HS 4K  |   5   | 7 |
| XAVC S 4K   |   0   | 2, mov w0,#2 at 0x390fa3c |
| XAVC S HD   |   1   | 3 |
VPC 2 is AVC ... VPC 7 is the same with HEVC ... libmpr decodes the codec, chroma, bit depth
and GOP from the VPC.
- rdD/rdE change 0x390fa3c: mov w0,#2 -> mov w0,#7
- s25D/s25E change the same value in convert2MovieMainParams (0x390890c). Only
  mpr_GetMovieRecStatus and mpr_GetMovieRemain call that function.
  Alone, this step leaves the file AVC, and the REC button needed several presses to stop.
```
Дизайн: `ArcaneLantern_a7iv-open-gate-test/.../designs/hevc25_v1.json`: `"old": "40008052", "new": "e0008052"` (ARM64 MOVZ imm: 2→7) в двух местах: vpc-record 0x361df24 (a7iv-адрес) и vpc-status 0x36183f4. Проверка на камере [EXT]: C056..C059 — HEVC Rext 5760×3840 ~301 Mb/s level 6.1, контейнер hvc1/XAVC.
**Мёртвый конец, ключевой для нас** [EXT]: «**What did not work:** setting only the codec byte of libmpr's `g_videoParamComb` row 2 (0x2cdc88) made only the encoder HEVC. The camera recorded 3 seconds, showed a red screen and restarted» (hevc25p.md:70; повторено в og_beyond57k/README «Other findings»). Т.е. править надо селектор наверху (app-обёртка), где VPC выбирается константой, а не байт в таблице libmpr.
ZV-E1 вариант (перенаправление в libmpr, без правки appFw): `ArcaneLantern_zve1-open-gate-test/contrib/zv-e1/README.md`: «`0xe1bc0` SetMovieRecParam: VPC 0 (AVC 4:2:0 8) with quality 12 (100M) and frame rate 2 (25p) becomes VPC 5; `0xf18bc` HEVC rate check: class 2 (no table row) becomes 3; `0x207aa4` hvcC level: height 2560 treated like 2160» + эммуляция до камеры: «252 parameter combinations, fps 0..23, hvcC level 0x96, apply/re-apply/put back bit-exact». jeromykovatana (`designs/pal25_hevc_fx3_702.json`) делают то же cave-хуками: `hook-param` = перезапись `bl memcpy` на стаб: «VPC 0 + 100M + 25p → VPC 5 HEVC 4:2:0 10-bit», struct_offsets: vpc +0x170, quality +0x174, fps +0x178.

### Перенос на Z50

У нас hvc1/hev1 строк в образе 0 [OUR-CAM]. Шансы: (а) метод поиска — найти обёртку установки параметров записи аналога mpr_SetMovieRecParam: искать функцию, читающую наш запрос записи (индекс из 0x103542DC / таблица 0x106459CC) и записывающую дескриптор кодеру 0x24070000; внутри — свитч «формат→код» [HYP]. (б) VPC-таблица у Sony несёт codec+chroma+depth+GOP вместе — у нас роль VPC может играть строка 0x106459CC + код в дескрипторе. (в) Наличие HEVC-прошивки кодера в образе — необходимое условие; у Sony кодек-фirmware общий файл [EXT]. Если у EXPEED 6 H.264-only (что сходится с отсутствием строк), **переключателя нет — шансы близки к нулю**; проверка за 1 день: дизасмить инициализацию 0x24070000 и искать альтернативные коды codec_id в таблице дескрипторов (аналог unit-type/A1-desc) [HYP].

---

## Q3. Экран/мониторинг: показывать проявленную картинку при плоском файле; де-сквиз

### Что у них

- **Геометрия экрана (S16-класс)**: `ArcaneLantern_fx2-open-gate-test/.../designs/lcd32dsq_fx2_v1.json` (18 слов, 33 guard'а): fit-слово `0x1f9eec`: `03000000`→`00000000` (letterbox→fill), три таблицы рамок `0xf796d4/0xf7974c/0xf797c4`: `(0,38,640,404)`→`(0,0,640,480)`; десквиз — дроби: «code 5 (2.0x): d 8→3, n 3→1 (1/3: 3:1)», «code 1 (1.3x): 45/104→20/39». Панель определяется байтом типа: «rear panel-type byte is RAM 0x19d98cc (3 = 3:2)». Вся логика в fit-функции 0x1f9e98 и калькуляторе 0x1fa0c0/0x1fa328 — эмулирована (`emu_lcd_fx2.py`, 30 кейсов: «live view on 720×480 becomes (0,0,720,480)»).
- **Меню де-сквиза (Q6-техника)**: `dsqmenu_fx2_v1.json` — 9 вариантов, fit-слово и константы отношений правятся в условной форме (lines A/B: `words_per_candidate` по 9 состояний), рамочные записи T0–T2 (entry 8) и SS..ST2 (stills). Блок на выбор пишет preview-строки «through Sony's own DMA, then asks for a new layout».
- **Видео monitor-LUT (показ проявленного при записи лога)**: `snowfoxyz_sony-a7m4-pplut-research` — негативный, но информативный результат [STATIC]: A7M4 содержит `VDF monitor-LUT code`, `set_pplut_link`, `model::sequence_set_lut_data`, `mpr::SetLutData`, селектор-11 PPLUT-renderer, но «A7M4 lacks the UI/model members `m_monitor_lut_on_msg`, `m_user_lut_binary_data_msg`, `m_lut_embedded_msg` present on A7C2/FX2» и «message table `0x4154–0x4159` has NULL handlers». Историческая проба: «one-byte menu-catalogue probe made PPLUT rows visible but grey/unusable. A single product/menu gate is not sufficient» — то есть включение пункта меню без провайдера-цепочки ничего не даёт.
- **Panel facts**: `RebornTGW_Sony-Open-Gate-Lab/RESEARCH.md`: «Rear LCD type 3 = 3:2 ... EVF type 2 = 4:3» — панельная таблица экранного шага прямо сообщает физику; «panel height word moves 0x0194 (404) → 0x01E0 (480)».

### Перенос на Z50

Наш план «LUT контроллера ЖК 0x2014a000 (33 точки)» соответствует их VDF monitor-LUT. Порядок работ из их практики: (1) сначала найти **потребителя** таблицы (у снежных фейл произошёл именно из-за «no static consumer/dispatcher xref»); если таблица читается DMA/регистром дисплея — правка безопасна, если она пересчитывается каждым кадром из PC (аналог 0x1a39188 LIM28/CAMNR, которые «the calculation reads the byte each time»), надо патчить источник, а не таблицу. (2) Гамма-дисплей: 33 точки малы для log→display в 10 бит [HYP], но наш формат (кривые 205 узлов в G-блоке) уже даёт «проявление» — для «экран обычный/файл в лог» нужен отдельный экран-путь: у Sony статус-путь (convert2MovieMainParams) отделён от записывающего — аналог у нас: JDS DISP/OSD-слой [HYP]. Пример плана — `out/z50-lcd-viewlut-plan.json`. Де-сквиз: у нас нет Sony-подобного калькулятора дробей; если появится анааморфный LUT, сначала найти fit-функцию экрана (константы панели) в Unicorn-стенде [HYP].

---

## Q4. Нейтрализация базового профиля («образ с нуля»)

### Что у них

- **Формат образа** (`Erlla_sony-a7m4-custom-firmware/methods/08-custom-lut/FORMAT.md` + `Itinerary200_a7m4-lut/docs/A7M4格式.md`) [STATIC]:
```text
format "camera-look" version 2, engine_abi 131072, mode "photo"
parameters.photo: coefficients.values[3][8] int16; matrices.values[3][16][6] int16;
                  gamma.records[7][572] uint8
parameters.live : 同形状, gamma.records[1][572] (context 6)
parameters.grid : {"mode":"custom","encoding":"a7m4-grid405-native-s7-v1",
                   "photo":[3][5][9][9], "live":[3][5][9][9]}  значения −64..63
defaults: contrast, highlights, shadows, fade, saturation, sharpness,
          sharpness_range, clarity  (8 целых) + слот силы (strength)
payload_sha256: sha256(b"CAMLOOK2\0" + canonical JSON(...))
```
  То есть: **кривая + матрица + 16 гhue-блоков + опциональная 405-точечная знаковая остаточная 3D-сетка**, photo/live ветки отдельно. Не 3D-LUT «в лоб».
- **Где применяется**: `Itinerary200_a7m4-lut/README.md`: «相机把这张网格烘焙成 129³ 的表，再用三线性插值出画面» — сетка печётся в таблицу 129³, потребление трилинейной интерполяцией; и главное ограничение, честно документированное: «机内创意外观只作用在**照片 / 普通显示链路**。视频模式的 PP 值不在这套机制里，因此它与 S-Log3 的高动态范围不兼容 —— 想要风格化就用普通模式直出，想要 log 就别套风格» [EXT]. У Erlla глубже: CP-конвейер (`IMPLEMENTATION.md`, таблица CP VA): «0x222D34 / 0x222FFE 主颜色处理进入/退出», «0x22533A/225524、0x6A4F28/6A4C24 Gamma、系数和矩阵消费者», «0x22325C / 0x3D2010 原生网格上传与消费边界» — т.е. свои значения встают в **нативный цветовой объект CP** с refcount-жизненным циклом (63 банка, atomic state `1 + 2*refs`, CAS по 64-бит generation).
- **«С нуля», а не поверх**: подход Erlla — образ и есть нативный механизм Creative Look (его параметры и заменяются), поэтому «базовый профиль» не нейтрализуют, а **подгоняют сетку-остаток под нативную базу**: Itinerary200: «只拟合 405 网格（photo/live 同步），原生参数不动» и JSON格式说明: «网格是相对相机原生响应的残差，不是绝对颜色；同一组网格配不同原生参数就是不同颜色». Итог: у них то же ограничение, что у нас с «Монохром» PC, но они его обходят, становясь самим профилем; для видео-log пути решения у них нет (документировано снежными: PPLUT не подключен).
- **Тренировка** (`docs/custom-lut-training/AGENT_TRAINING.md`, README раздел III): цель — .cube/рецепт → ARW большой цветовой карты → 16-bit TIFF → дифференцируемая подгонка 405 параметров на замороженной модели «bake+sample» (mae8 0.00) [EXT].

### Перенос на Z50

Прямая параллель: наш NKC2 (3 кривые + матрица 3×3) ≈ `parameters.photo` без grid. Интеграция: (1) добавить в NKC2 поле «grid» — 405 s7 (Y5×Cb9×Cr9) и научить LUTLAB заливать его в новый ISP-блок — у нас «аппаратного 3D-LUT в тракте нет» [OUR-CAM], значит сетку придётся считать софтом хука 0x100e271e/0x100e279a (пакетная таблица 129³ не влезет в хук за кадр — либо прореживание до 9³, либо предвычисленная компенсирующая кривая) [HYP]; (2) «Монохром»-проблема: у Erlla источник проблемы решён заменой самих параметров PC-объекта (их hooks на CP color object); у нас аналог — нейтрализовать 4 нереверснутые таблицы 0x20382400/0x203842c0/0x203844c8/0x20384a74 и регистры 0x20380018/0x203800fc при активном NKC2 (патч их «единичных» значений, т.е. образ становится активным PC) — это ровно их приём «не поверх, а вместо» [HYP].

---

## Q5. Внутрикамерный 3D LUT Sony (референс дизайна)

`sony-a7r3-research/a7r3-creative-look-lut` [STATIC]:
- **Решётка**: 5×9×9 = 405 точек, 1620 байт. Оси: Y (5): `0, 64, 128, 192, 256`; Cb/Cr (по 9): `−128…+128` шаг 32.
- **Разрядность**: слово 32-bit LE: `((high & 0x7F) << 16) | ((mid & 0x7F) << 8) | (low & 0x7F)`, каждый канал знаковый 7-бит (−64..+63). Это **дельта-сетка поверх нативного отклика** + «чёрные/белые концевые точки защищены» (endpoint protection: y=0 отрицательные приращения → 0, y=4 положительные → 0).
- **Как складывается с кривыми/матрицей**: FL2/FL3 в ARW донора = `0x780f` (276-байт нелинейная матрица оттенков) + `0x7805` (кривая тонов) + таблица `0x74c0` (114 тегов); на цели встречаются с нативными CC1-коэффициентами (3×8) и 16 гue-блоками (3×16×6), сетка — «残差» (residual) поверх (см. Q4). Пайплайн цели: `LutBuildOrCopy @ 0x63ac7d8a → 0x63ac7934` (5×9×9, signed 7-bit) → таблица перестановок `0x63e5e16e` → 8 SRAM-банков (1620 B) → `CamCoreLutUpdate @ 0x63bcf92c`.
- **8-Bank parity interleaving** (для однотактной трилинейной интерполяции куба 2×2×2): `bank(y,cb,cr) = ((y&1)<<2)|((cb&1)<<1)|(cr&1)`; смещения банков `0, 0x12c, 0x21c, 0x30c, 0x3cc, 0x494, 0x534, 0x5d4, 0x654`.
- **Референc для «Hasselblad-цвета >8 бит, упакованного в 8»**: соньковская схема — вычисления в нативных int16/uint16-параметрах (коэффициенты, кривые 572-байтовые записи, gamma_native_129 со значениями 0..131071 — 17-битные узлы!) и только сетка-остаток в 7 бит; камера печёт 129³ и интерполирует. Наш аналог: хранить LUT в 16-бит домене (как наш линейный 15-битный домен тон-таблиц) и упаковать в 8 только на выходе NV12 [HYP]. 405-точечная дельта-сетка — правильный формат обмена (компактно, знаково, с endpoint protection), если когда-нибудь найдём аппаратный 3D-LUT или сделаем софтверный хук.

---

## Q6. Добавление пунктов меню в RAM

### Что у них

**RAM-вариант (наш случай)** — `ArcaneLantern_fx2-open-gate-test/.../designs/dsqmenu_fx2_v1.json` [STATIC]. Структура:
- лист: `{"number": 1057, "descriptor": "0x59e1960", "menu_id": 1045}`; поля дескриптора: `+0x18/+0x1c` press/release события, `+0x24` экран, `+0x54` **row count** («written last»), `+0x58` указатель массива строк, `+0x78/+0x80/+0x88` getter/setter/commit, availability;
- строки по `row_bytes: 184` (0xB8), у строки значение/сеттинг на `+0x60`: «option 1551 +0x60: value 23 -> 8, setting 0x63f -> 0x7ef»;
- **донорские строки скрытого листа**: берут 6 строк невидимого «Angle» leaf (1551..1556) и перелицовывают («re-labelled: value 0..8, setting 0x7ef, group 1045 in the start-up option map»);
- option→group дерево: `{"container": "0x7cb77b0", "key": 1556, "old": 418, "new": 1045}` (по алиасу);
- события одолжены у скрытого листа: «the events: Viewfinder Magnifi.'s pair, a leaf that is hidden on the FX2»;
- кастомная клавиша: «slot 5 of the Display Option group (data index 0x421)» + счётчик группы (последним);
- вся логика — отдельный загруженный **блок 6120 байт** (magic `0x50515344` «DQSP», header с offset-ами entries avail/get/set/commit/cond, data-page со staged/gets/commits), указатели листа переносятся в блок: `{"old_target": "0x1ee31dc", "new": {"block": 168}, "role": "getter"}`.
Порядок применения (apply_order): «first segment: custom-key item and its count (last) → tree values → block → pointers → data segment: rows, label slots, leaf events, key screen, then the count +0x54 (last)». Тексты — «runtime text records, made through libObj» (12 label slots).
**Флеш-вариант (Erlla)** [STATIC]: `IMPLEMENTATION.md`: регистрация в кастом-кей листе: «Цвет/тон组 0x03F44A14（组 21）| 在 0x03F44A1C 将数量从 6 改为 7。第七行起点 0x03F450C8，行长 0x11C。首个小端 u32 写菜单编号 1589»; таблица «меню分组表 и事件反查表»: копия 0x31A8 байт с добавлением `(1589, 21)` и `(0x021600FD, 1589)`, плюс обновление двух конструкторов `0x0173212C`/`0x01732170` (адрес+длина таблиц). leogenot пошли проще — взяли чужую страницу целиком: «The Open Gate page is the custom firmware's Custom Shutter Sound page, taken over: renamed, moved ... with one setting whose callbacks go into the module».

### Перенос на Z50

У нас строки меню добавлялись в S136 [OUR-CAM]. Их приём расширения row count состоит из трёх обязательных частей, которых у нас, вероятно, не хватает: (1) счётчик строк листа правится **последним** (чтобы меню не прочитало недописанный массив); (2) каждую новую строку надо занести в start-up option→group map (у нас аналог — таблица событий/групп, ищется по алиасу существующей строки); (3) getter/setter/commit указать на свои мини-функции (у нас NKA-хелпер или RAM-блок с Thumb-кодом — прям аналог их 6120-байтного «DQSP»-блока с fixed ABI и data-page). Донорские строки: если в Z50-меню есть скрытые строки (у нас их «нет» [OUR-CAM]) — переиспользовать; иначе расширять массив с копией в своей RAM-области и заменой указателя +0x58-аналога. Псевдошаг: «после выделения блока: заполнить N строк (текст-id, value, setting-id, события) → перенацелить 4 указателя →tree → count=old+K последним байтом» [HYP].

---

## Q7. Инфраструктура: designs/*.json, emu_*, port_addr.py

### Что у них

- **Схема сайта патча** (два стиля) [STATIC]: ArcaneLantern: `{design, build, title, sites|patches:[{ram_address|file_off/va, old, new, note, kind, code}], guards:[{ram_address, hex, note}], summary:{sites,bytes,...}, while_applied:[...]}`. Пример guard'ов (`lim28off_v1.json`): `{"ram_address": "0x843b8a", "hex": "49f28006c0f2a316", "note": "movw r6,#0x9080; movt r6,#0x1a3 ..."}` — guard = соседний код/данные с точным hex. jeromykovatana: `{schema_version, ordered_apply, cave_range, entry, struct_offsets, elf_segment_check, patches[{id,kind:cave|hook-*}], guards}` — знаковый порядок применений и проверка ELF-сегмента.
- **emulation-стенды** [STATIC]: `helper_fx2/emu_fx2.py` — Unicorn ARM64, грузит собранный хелпер (или читающий дампер), модель камеры = хук `sen_dma_transfer`: «only a transfer of one whole page, direction 0, into the allocated buffer is accepted» + адрес-диапазон CP `CP_RANGE=(0xC0000,0x9B00000)`; хуки `dmm_alloc/dmm_free` для менеджера памяти; «case»-набор: stock→READY, applied→TARGET, чужая прошивка→DIFFERS. `emu_fx2_write.py` (783 строки): apply/apply-again/putback байт-в-байт, foreign bytes, lost write undo, отказ при неверном guard'е («every one of the 2+33 guards wrong»). Отдельные стенды функций (упомянуты PORT_NOTES): `emu_rcinput_fx2.py` (ресайз-сетап 0x51fbc0 один), `emu_mp4_meta.py` (416 MP4-запросов), `emu_elst_site_v3.py` (336 кейсов), `emu_lcd_fx2.py` (30), `emu_fx30_cardspeed.py` (27).
- **Генерация хелперов из дизайна**: `helper_fx2/gen_fx2.py`: берёт `work/extracted/<build>/0700_part_image/dev` + `modding/designs/*.json` и пишет `fx2_expected.h/.json/.reference.json` для `fx2read.c`; константы камеры в одном месте (MATRIX, RECS, SIZE_TABLE, ID_PAGES: «four 4 KB pages of coprocessor CODE that no design touches ... each differs from every other kit's body» — идентификация тела по 4 кодовым страницам!). `readcheck.c` (3817 строк) — один C-файл, собираемый на 38 «levels» (1=чтение /proc/sys, 3=чтение CP по страницам, 13=4 слова DMM, 16/19=RAM-слов/av-cam, 29/30=код+данные, 37/38=меню-блок): пара «apply/putback» = чётный/нечётный level с обменом old/new.
- **port_addr.py** [EXT]: в публичных репо НЕ опубликован; PORT_NOTES: «FX2 0x15cd7e0 by build/port_addr.py (6 of 6 references)» — метод: поиск всех MOVW/MOVT-пар, образующих адрес, и «голосование» по числу согласующихся ссылок (после нахождения неверного 0x15cd7e0 против реального 0x15cdef8 — драматичный урок: голосование проиграло, спасло чтение указателя-геттера на камере).

### Что взять в наши Unicorn-стенды (Cortex-A7 Thumb-2)

Трудность переноса их ARM64-скриптов — низкая, потому что переносится **метод, а не код**: (1) модель камеры как «единственная валидная DMA-транзакция = чтение страницы» → у нас аналог — SAPP/USB peek; (2) case-наборы (stock/applied/foreign/refuse) и байт-в-байт putback — прямо к нашим RAM-правкам 0x106459CC; (3) генератор «expected» из JSON-дизайна + дампа стока; (4) идентификация тела по 4 нетронутым кодовым страницам; (5) Thumb-специфика для port_addr-аналога: у нас адреса грузятся парами `movw/movt` (Thumb `movw/movt` 32-бит) — голосование то же, но парить надо с учётом литеральных пулов `ldr rX, =const` (в Thumb-коде Nikon адрес чаще литерал, чем пара movw/movt) — это упрощение [HYP]. Оценка трудности: 2–3 дня на генератор + case-раннер поверх имеющегося Unicorn-стенда [CALC].

---

## Q8. Размеры буферов и краш-форензика

### Что у них (метод расчёта)

- **largest_rows_that_fit** [STATIC]: `ArcaneLantern_a7iv-open-gate-test/.../designs/dmmwb4688_v1.json`: `{unit_size: 33003520, stock_unit_size: 27864320, parent_key: "0x6fa", parent_size: 73400320, left_free_in_the_parent: 7393280, largest_rows_that_fit: 5213}` [CALC check]: 73 400 320/2 записи = 36 700 160; /7040 колонок = 5213.09 → 5213 строк. Т.е. capacity-расчёт = parent_size / N_units / stride.
- **Строки буфера vs окно сенсора** [STATIC]: `RebornTGW_Sony-Open-Gate-Lab/RESEARCH.md`: «raw buffer size = 0x016D5A00 = 23,943,680 bytes; row stride = 6016 bytes (= 5952 active + 64 padding, one cache line); buffer rows = 3980; the true 3:2 window needs 3968 rows → it fits (12 rows to spare)».
- **Что реально ограничивает размер** [STATIC]: og_beyond57k/README: «**Width: a multiple of 128... Height: a multiple of 64.** Every height that worked is one: 3840..4288. 4320 failed twice ... So **the failure follows the height, not the memory**» (6528×4320: юниты 35.5 MB, виснет на REC; 6144×4320: live view замер); при этом 3 юнита вывода key 0x5f2 (30,824,400 B каждый, регион key 0x39 ~106 954 752 B) расширялись до 35,258,368 и работали. Энкодерное ограничение — отдельное: 4:2:2 референсы > размера LD-блока (см. Q1).
- **Менеджер памяти, unit keys** [STATIC]: PORT_NOTES: raw write buffer id «chosen at run time by 0xbc557c ... into +0x3c0: 0x43e (key 0x57f, enlarged by L13) by default; 0x63d (key 0x704, 73.4 MB) under one condition; 0x608 (key 0x6a3, ...) when setting byte 0x18f62d8+0x7d is 1»; выходные буферы: тип 1: id 0x4c3 <3,317,761 B else 0x4c4 (13,271,040); тип 2: 0x69c else 0x2d9 (13,271,040) с логом «FW: error! rc_out[%d] image data size excerrd mem size»; «otherwise ... 13,271,041 bytes or more gives 0x43f». Комбинация enlarge: «steer 0x8c, grow 0x8d, parent key 0x6fa (4 × 73,400,320)», юнит-записи в RAM-копии DmmCfg (адреса 0x2483860/74/8c8/dc).
- **Краш-форензика** [STATIC]: kprint: «task CAM_VD_SEQUENCE, data abort at pc 0x507dae, lr 0x507da1, DFAR 0» → статический разбор: «0x507d28 ... asks 0xba2500(8,5,4), "still busy at sync 4", and counts frames in 0x190cfc0. At 11 it prints "FW: S-Ele Refresh ng force exception" (0x507e4c), clears the counters and **stores to address 0**» — то есть отказ синхронизации стадии после 11 кадров → намеренное исключение; образы сравнивали до/после: «The camera's stored record of 0x8c0 differs from the emulated one only in flag bytes (+0xe7, +0xef, ...), none of them a design byte»; snapshot: «/cp/tomco.txt saves a "snapshot debug image" ... snapshotdbg_addr=0x09A21E00, tag SOLID_SSHOT ... survives a restart without power loss».
- **Приём «диагностическая лестница»** [STATIC]: bisection по шагам с дампов на MOVIE между шагами: test2 = L13+L5 (работает) → test3 = +L16 (падает) → вывод «L16 is the first failing step» и далее модель рассинхрона: «the second scaler is handed 2,560 rows that never arrive, its stage is still busy after 11 frames» + таблица эмуляции состояний (stock/L5/L5+L16/H5+L16/L5+L16+F16) с первой размерностью «first scaler in the view / by the records / output».

### Применение к нашему пределу ширины 3840 [HYP+CALC]

Наш краш (>3840 в первые 0.5 c) — по их классификации похоже на «выходная строка финального скейлера» или на рассинхрон стадий: их эквивалент — «hand N rows that never arrive»/«size excerrd mem size». Конкретный план: (1) посчитать stride/строки нашего raw write buffer (аналог 6016+64: у нас ширина окна 3780 → stride кратен 64 [CALC-hypothesis]) и лимит строк; (2) на прямоугольнике width>3840 проверить выравнивание: у них ширина кратна 128 и высота кратна 64 — наш 3840 тоже 128×30; попытки 3856/3968 (кратно 128) вместо произвольной ширины; (3) найти в нашем образе аналог «rc_out[%d] image data size excerrd mem size»/«busy at sync»-строк kprint и счётчик 11-кадров; (4) искать таблицу выбора id по размеру (аналог 0x51cb38 loop 0x51cc58 с порогами 3,317,760/13,271,040): у нас порог может стоять на 3840-строку финального скейлера [HYP]; (5) лесенка: T1 = только ресайзеры (без IMP-обрезки), T2 = +буферы, T3 = +энкодер — с kprint-дампом после каждого.

---

## Q9. AGENTS.md — политика безопасности (как есть)

`ArcaneLantern_fx2-open-gate-test/AGENTS.md` [STATIC]. Триггер правил: «code that is installed on a camera's own storage and runs by itself when the camera powers on»; повод: 2026-11-28 — загрузчик без эммуляции устроил restart-loop, камера потеряна.
**Запретное (section 2, полный список категорий)**: форматирование/партишн-тулзы (`mkdosfs`, `uc_mkfs.elf`, `pformat.elf`, `edisx.elf`, `ud_fsys_format.elf`, `ud_lerase.elf`, `ud_wbi_drop.elf`, `ud_nor_pformat.elf`); raw-записи блоков (`/dev/nflasha*`, `/dev/pnflasha*`, `/dev/cnflasha*`, `/dev/mmcb*` на запись); «Firmware and loader writers» (`loader_writer.sh`, `nor_loader_writer.sh`, `ud_*_firmup.elf`, NOR-write path); boot-конфигурация (`/setting/mode/dmode`, `preload`, `tmode`, `/setting/kemco.txt`, `/setting/sen/smode`, `/setting/updater/*`, `up.sh`, `change_mode.sh`, `ud_send_lsi.elf`); Backup.bin/`Backup_write`/`NsBkSet.elf`/`bk.elf`; любой другой flash-файл (`/etc`, `/var`, `/setting`, `/cert`, `/lens`, `/log`, `/cp`, `/system`); перезапись своего hook/`ld.so.preload` (кроме удаления при снятии); mounts (remount rw, mount flash, mount карты rw); kernel/process (`insmod`, `rmmod`, `reboot`, `poweroff`, `kill`, sysrq, sysctl, `/dev/mem`, `/proc/udm/*`); запуск чего-либо с карты; сеть/USB (`sshd`, `dhcpd`, смена USB-режима, service-команды); второй хелпер/шелл с внешними аргументами («This is what caused the restart loop»).
**Обязательные защиты**: white-list действий (section 1: читать всё; писать свои файлы на RAM disk; писать память только SHA-256-pinned библиотеками с guards; 2 counter-файла; самоудаление). Правила A–E: (A) 2 холодные загрузки подряд без карты → самоудаление (переключатель питания ≠ cold boot — suspend); (B) 2 краша подряд (заметка до первого шага, снимается после минуты аптайма) → самоудаление и ничего не применять; (C) любой сбой счётчика трактуется как «два» («A wrong count must cost the user a reinstall, never a camera»); (D) один хелпер на загрузку по claim «создать файл, который ещё не существует» (не часы/uptime); (E) ничего не запускать до прочтения A/B. Счётчики — пустые файлы, не числа. Карта — данные: имя плана сверяется со встроенным списком, лимит размера, нераспознанное = «файл отсутствует». Перед установкой: полная эммуляция именно этих файлов, storm-тест (ровно один хелпер), broken-claim-тест → удаление, power-on-последовательности, trace-тест всех записей, «RAM-only first», явный go-ahead владельца. Раздел 6: «Do not relax a check... Say plainly what has been emulated, what has run on a camera, and what has not».

---

## Ранжирование: интегрировать первым делом

### Для эмулятора (наши Unicorn-стенды)
1. **Генератор expected из дизайна + дампа стока** (порт gen_fx2.py на наши адреса) и case-раннер stock/applied/refuse/putback для правок 0x106459CC — фундамент для всего остального.
2. **Эмуляция функции-потребителя таблицы режимов** (аналог emu_rcinput: один сетап-функция на образе, 10–30 кейсов) — для проверки open-gate строк до камеры и для охоты на предел ширины 3840.
3. **Аналог cardspeed-эммуляции**: найти наш GetMediaTransferRateInh-эквивалент и прогнать пороги (U3=240) в Unicorn — предсказать максимум битрейта без карты.
4. **port_addr-аналог** с Thumb-литералами (movw/movt + ldr =const голосование) — для поиска всех ссылок на таблицы.
5. **Идентификация сборки по 4 нетронутым кодовым страницам** — дёшево и спасает от «не той прошивки».

### Для прошивки (NKA/VTEST/RAM-правки на камере)
1. **VTEST: GOP M→1 (I/P-only) при 200/168** — прямой аналог A4-mparam, вероятно снимет «held frames» и поднимет воспринимаемое качество; затем 240/200 (U3-потолок).
2. **Отключение проверки скорости карты** (если найдём аналог RateCheck; искать по ингибитор-строкам записи) — риски ниже, чем кажется: у Sony патч = 2 NOP, и запись при нехватке скорости честно останавливается ошибкой записи.
3. **Лесенка диагностики ширины >3840** (Q8): stride-расчёт буфера + поиск «busy at sync»-логов + бисекция шагов — главный нерешённый вопрос трека open gate.
4. **LUT ЖК 0x2014a000**: дамп при двух PC + поиск потребителя (план в `out/z50-lcd-viewlut-plan.json`).
5. **Нейтрализация Монохром-PC** (вместо поверх): патч 4 таблиц + 2 регистров при активном NKC2.
6. Расширение строки меню (count последним + option→group map + свои getter/setter) — после 1–5.

### НЕ переносимо (или переносимо лишь частично)
- **HEVC-переключатель как таковой**: требует HEVC в кодере/образе; у нас его, вероятно, нет — применим только сам МЕТОД (искать селектор в обёртке, не в таблице кодека; двухместный патч record+status).
- **Формат битрейта shift+value Sony** и level_idc-байты — у нас плоские поля таблицы; переносится только «брать соседние вендорские числа».
- **Erlla-стек постоянной прошивки** (fastboot, перезапись appFw.so/cpapp-b.bin, подпись) — у нас другой механизм (EG-модули с карты); переносима идея «DmmCfg на этапе сборки» = наши правки в параметрах модуля.
- **CamCore 405-pt LUT hardware path** (a7r3) — у нас нет найденного аппаратного 3D-LUT; переносим только формат данных как дизайн.
- **dsqmenu целиком** (Sony-специфичные leaf/libObj/DMA-строки); переносима структура (count/pointers/block/tree).
- **S-I/XAVC-дескрипторы** — специфичны av-cam.bin Sony; аналог — строки нашей таблицы 0x106459CC.
- **PTP/USB-маршруты RebornTGW** (PC Remote PID 0x0E78) — у нас SAPP-загрузчик, их транспорта нет.

## Ключевые файлы (локальные клоны, <tmp>/z50-r2/dl/)
- `ArcaneLantern_fx2-open-gate-test/PORT_NOTES.md` — главный документ (буферы, краши, экран, 5.7K, меню, PAL)
- `ArcaneLantern_fx2-open-gate-test/AGENTS.md` — политика безопасности
- `ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/hevc25p.md` — HEVC-дифф
- `ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/og_beyond57k/README.md` — >5.7K размеры, width_model
- `ArcaneLantern_a7iv-open-gate-test/windows/tools/modding/designs/*.json` — 300M, S-I, hevc25, lim28off, dmmwb4688, lcdfill, lcdcycle, dsqmenu_v7
- `ArcaneLantern_fx2-open-gate-test/windows/tools/modding/designs/*.json` — fx2-порты + dsqmenu_fx2_v1 (структура листа/строк)
- `ArcaneLantern_fx30-open-gate-test/windows/tools/modding/designs/cardspeed_off_fx30_v1.json` + PORT_NOTES.md
- `ArcaneLantern_zve1-open-gate-test/contrib/zv-e1/README.md` — libmpr-маршрут HEVC, burst-таблица
- `Erlla_sony-a7m4-custom-firmware/methods/08-custom-lut/{FORMAT,IMPLEMENTATION,INTEGRATION}.md`
- `Itinerary200_a7m4-lut/{README.md,docs/A7M4格式.md,docs/JSON格式说明.md}`
- `sony-a7r3-research_a7r3-creative-look-lut/README.md`
- `snowfoxyz_sony-a7m4-pplut-research/docs/{STATIC-ANALYSIS-2026-11-22.md,2026-11-25/README.md}`
- `RebornTGW_Sony-Open-Gate-Lab/RESEARCH.md`
- `jeromykovatana_opengate-studio/designs/pal25_hevc_fx3_702.json`
- `leogenot_sony-a7m4-custom-firmware-open-gate/{README.md,methods/11-open-gate/README.en.md}`
- `leogenot_sony-a7iv-feature-research/docs/OPEN_GATE.md`

## Первоисточники

- `<workspace>` — рабочее пространство исследований [`Z:\proshivka`](../../../collection/README.ru.md) (в репозиторий не входит); `<tmp>` — временный каталог рабочей станции `C:\tmp`.
