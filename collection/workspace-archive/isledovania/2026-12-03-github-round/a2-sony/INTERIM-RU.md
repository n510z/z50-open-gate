# A2 — Sony-экосистема и кросс-вендорная переносимость. Промежуточный отчёт
Дата: 2026-12-03. Статус: API-поиск завершён наполовину.

## УЖЕ СКАЧАНО У НАС (локально изучено)
- bionz-x-research (ветка ivica00): BIONZ X = **CXD90045**, a6400; QEMU+Unicorn, Mod Loader v2, MISCREG 0xF2915000, **нет проверки подписи ядра** в a6400/a6400A.
- cokeenet_zve10-qemu: ZV-E10 = CXD90045 "ASTRA", **ARMv7 soft-float, Linux**; BootROM UART→fastboot→eMMC r/w (реально спасён кирпич), watchdog, ld.so.preload, порт меню ZV-1M2.
- Jimmy6Smiles_--_Sony-Alpha-Research: **α1 II (ILCE-1M2) fw 4.00** = BIONZ XR; цепочка: MSC → сервисная аутентификация → **Jiritsu**-канал → fixed-slot library exec; персистентность через ld.so.preload; SD-расширения; нативное меню.
- RafalB82_sony-a6000-re (сервис-мануалы!): A6000 = **CXD90014 = 4×Cortex-A5, Linux + µITRON (+Android 2.3.7 userland)**; DFE CXD90027GF (владеет readout сенсора!); кодек "Beaune" CXD4236 (MIPS, eSOL) — только с ним 4K; **power MCU "Darwin" = MB9AF004BGL (Fujitsu FM3, Cortex-M3)** бутит SoC; **CRC32, БЕЗ подписей**; SWD-порт.
- sony-zve10-gpl-2.02: ядро **Linux 3.0.27**, платформы **mach-cxd90014 + mach-cxd900x0**; в mach-cxd900x0 файлы с копирайтом **«FUJITSU SEMICONDUCTOR LIMITED 2011-2012 / SOCIONEXT INC. 2015»**; CPU_V7, GIC, ARM_AMBA; рядом mach-ne1 (NaviEngine) и setup-naviengine → **платформенный код Sony = производная BSP Fujitsu/Socionext (Milbeaut-семейство!)**; есть CXD900X0_QEMU конфиг у самой Sony.

## НОВОЕ НАЙДЕНО (не скачано)
### Open gate сцена Sony
- Erlla/sony-a7m4-custom-firmware (325★): A7 IV fw 6.02, ПОЛНАЯ пересборка прошивки с переподписью, ставится штатным апдейтером с SD; фильтры/LUT/звуки; fastboot-инструменты; RP2040 boot-мост.
- leogenot/sony-a7m4-custom-firmware-open-gate (19★): форк Erlla + open gate 4K/5.7K 3:2 пунктом меню.
- Hearts-Ace/sony-a7r5-custom-firmware (116★): A7R V fw 4.00→4.76: FL2/FL3, waveform V2 через ASP2-мост, 3D LUT хот-свап, пересборка 4 компонентов/4 разделов, подписи+CRC+RO-FS проверены.
- jeromykovatana/opengate-studio (22★): FX3/a7S III/ZV-E1 = **IMX510 + CXD90057 BIONZ XR**; сенсор ЧИТАЕТ 3:2 строки, сток режет до 16:9; 3840×2560 **только 23.98/25/29.97p — 50p+ превышает readout-потолок и крашит**; RAM-only через /tmp/jiritsu/, батарея 10с = сток; нативные 3:2 MP4-заголовки + rtmd-гироскоп.
- matheusbgodoi/sony-a6700-open-suite (5★): a6700 fw 2.00, zero-flash; volatile Linux **MAP_PRIVATE COW** RAM или RAM сопроцессора; 3:2 + Gyroflow-телеметрия IBIS; упоминает экосистему: FireHydrant, Pilot, Powerful6700, Sony-Open-Gate-Lab, ArcaneLantern, Mehanna98; опасные инструменты: writer.elf, pilot_ap_flash.so, cpdelta.so.
- RebornTGW/Sony-Open-Gate-Lab (6★), soralis0912/sony-a7cii-open-gate-test (тот же автор, что MB8AC031-CFW у нас!), Seibeltron/fx3-open-gate-research (перманентный 3:2 на FX3 7.02 source-only), xanderlzy/fx30-open-gate-mac, eddysangalli/a7s-ii-OpenGate-Tests (неудача).
### FX30/FX3/сервис
- Lincan19540/fx30-firmware-research (11★): полный сервис-цепочка с кодом; t2r05/fx30-senser-map: карта Senser/Jiritsu команд + **appFw product-flag патчи**; chocotan/fx30-qemu + chocotan/a7m4-qemu; Rem021/sony-fx3-fx6-lab (QEMU).
### Прочее Sony
- knowXD/nex7-firmware-research: NEX-7 = **CXD4132**; PrintStructor/sony-cxd90014-swd-recovery (a7R II SWD); BI2QFA/a6300_updater_emu (CXD90014 апдейтер в QEMU); Lost-week-1025/CXD90057-CST (контейнер/шифрование BIONZ XR); 1219864497a-tech/A7R3A-Expanded-Menu-P5 (memory-injection, +7-е меню, RAM-only); Kagander/a6000-Mods (ISP Looks LogC3/S-Log2/Classic Chrome RAM-only); sony-a7r3-research/a7r3-creative-look-lut (CamCore 405-точечный 3D LUT); Itinerary200/a7m4-lut (cube→camera-look v2 JSON); 3376135811-prog/A7R3-BionzX-cRAW-Research (2.6K 12-bit cRAW исследование); stoutput/xperia-camera-mod (EXCAL→BIONZ XR pipeline в телефонах).
### Sigma (Milbeaut!)
- gueipul/sigma-fp-l-opengate-cinemod «TIPSYTIGER FPL CineMod»: fp L 3.02, open gate 1:1/4:3/6:5, 48/50p; jhihhe/Jhih-FilmLab (fpSup рецепты). wjhrdy/fpl-modkit и lachgil_sigma-fp-lab уже у нас.
### ma1co-экосистема (PMCA/OpenMemories) — база старого поколения
OpenMemories-Tweak/Platform/Docs, Sony-PMCA-RE, masterflai/pmca-re-reloaded (Rust), qn06142/zv-e10-re форк.

## КЛЮЧЕВЫЕ ВЫВОДЫ ПО SoC
- Sony Линукс-камеры: NEX-gen CXD90014 (4×A5, µITRON) → Gen4 CXD90045 (ARMv7 A7-class) → BIONZ XR CXD90057/9005x (a7 IV/FX3/ZV-E1/a1 II, Linux+Jiritsu). Старые NEX-7 = CXD4132.
- Тезис пользователя подтверждён на уровне кода: Sony mach-код содержит Fujitsu/Socionext копирайты; power MCU Fujitsu MB9AF; RTOS-мир у Sony = µITRON (как T-Kernel у Pentax).
- Для Z50/M-10V: Sony-механики SD-установки пересборкой (нужны ключи подписи — у Z50 своя схема SAPP), RAM-only инъекции через сервис-канал (у нас прямой Linux-бут — проще), таблицы readout-окон (DFE-аналог) и битрейт/GOP-таблицы в appFw — прямые аналоги наших патчей видеорежимов.

Далее: READMEs деталей (ILCE-7M4-RE, Mehanna98, FireHydrant-экосистема), Fujifilm ещё раз, финальный отчёт.
