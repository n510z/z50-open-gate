# B1 (Sony deep) — промежуточный отчёт

Раунд: 2026-12-03 round2 «LUT + open gate». Агент B1. Задача: разбор репозиториев Sony/ArcaneLantern, переносимые техники с примерами кода.

## Статус
- [x] Папки: Z:\...\b1-sony-deep\{src,out}, клоны в C:/tmp/z50-r2/dl/ (16 репо, shallow)
- [x] Q1 битрейт/GOP: ogfile57r300m1_v4 (300M: shift+value, value<<shift*64 бит/с; level_idc; MParam=1 I/P-only), cardspeed_off_fx30_v1 (RateCheck::GetMediaTransferRateInh, пороги 80/120/400/600/1350/2700, U3=240, V60/V90 только UHS-II), og_beyond57k (бюджет LD 100.7 из 100.8 MB, 4:2:0 выше 25MP), S-I дизайны (дескрипторы 105205.., +0x4c=1.5W, ядро 1072→1920)
- [x] Q2 HEVC: hevc25p.md — mpr_SetMovieRecParam appFw 0x390f268, VPC из [in+0x24], 0x390fa3c mov w0,#2→#7 + convert2MovieMainParams 0x390890c; мёртвый конец: правка только байта кодека g_videoParamComb (libmpr 0x2cdc88) → красный экран, рестарт через 3 с; zve1: libmpr 0xe1bc0 VPC 0→5 + rate-check 0xf18bc + hvcC 0x207aa4; jeromykovatana: cave-хуки BL→стабы (FX3), struct +0x170 VPC / +0x174 quality / +0x178 fps
- [x] Q3 экран: lcdfill_v2/lcd32dsq_fx2_v1 (fit-слово 3→0, таблицы рамок (0,38,640,404)→(0,0,640,480), десквиз d/n-дроби), dsqmenu_fx2_v1 (меню 9 вариантов, fit 0x1f9eec, ratio 0x1fa328/константы 0x1fa35c.., frame tables 0xf796d4/74c/c4), snowfoxyz: VDF monitor-LUT, m_monitor_lut_on_msg, set_pplut_link, sequence_set_lut_data (A7M4 не подключено — негативный результат)
- [x] Q4 образ: Erlla camera-look v2 JSON (coefficients 3×8, matrices 3×16×6, gamma 7×572B, grid 405 s7 photo/live отдельно, defaults 8, payload_sha256 CAMLOOK2); Itinerary200: сетка печётся в 129³ + трилинейная; ограничение документировано: только фото/нормальная цепочка, видео PP не задевается (S-Log3 несовместим); снежные: у A7M4 PPLUT не подключен (NULL-хендлеры 0x4154–0x4159)
- [x] Q5 3D LUT: a7r3 CamCore 5×9×9=405 точек, 1620 B, слова s7×3, Y:0/64/128/192/256, Cb/Cr ±128 шаг 32, 8 банков parity-interleave bank=((y%2)<<2)|((cb%2)<<1)|(cr%2), LutBuildOrCopy 0x63ac7d8a, CamCoreLutUpdate 0x63bcf92c
- [x] Q6 меню: dsqmenu_fx2_v1 (лист 1057: строки 0xB8B, счётчик +0x54, указатели +0x58/+0x78/+0x80/+0x88, события +0x18/+0x1c от скрытого листа, option→group дерево 0x7cb77b0, custom-key таблица, блок 6120 B «DQSP»); Erlla custom key: группа 21 счётчик 6→7 (0x03F44A1C), меню id 1589, таблицы 0x03EBB658/0x03EBE800 + конструкторы 0x0173212C/0x01732170
- [x] Q7 инфраструктура: designs JSON схема (sites/guards/summary/while_applied), emu_fx2.py (sen_dma_transfer-модель, dmm_alloc/free), emu_fx2_write (apply/putback/refusals), readcheck.c уровни 1..38, gen_fx2.py (генерация из дизайна + извлечённых файлов), port_addr.py — НЕ опубликован (упомянут в PORT_NOTES: MOVW/MOVT-голосование «6 of 6 references»)
- [x] Q8 буферы: dmmwb4688_v1 largest_rows_that_fit=5213 (parent/2/stride), a6700 RESEARCH: rows=23943680/6016=3980 vs окно 3968, og_beyond57k: ширина кратно 128, высота кратно 64, 4320 падает по высоте (не по памяти), правка 3 юнитов key 0x5f2; краш-форензика: kprint CAM_VD_SEQUENCE data abort pc/DFAR, «S-Ele Refresh ng force exception» 11 кадров, snapshot SOLID_SSHOT
- [x] Q9 AGENTS.md: полный запретный список (форматирование, raw-блочные записи, загрузчики, boot-конфиг, Backup.bin, монтирование, insmod/reboot, сеть) + правила A–E (2 холодных загрузки без карты / 2 краша → самоудаление, пустые файлы-счётчики, один хелпер по claim), обязательная эммуляция + storm/trace-тесты

## Дальше
- [REPORT-RU.md](REPORT-RU.md) (9 вопросов: у них → у нас → интеграция), ранжирование, непереносимое.
