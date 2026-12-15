# Указатель зеркала `mv10/sources` (247 позиций, срез 2026-12-03)

[English version](sources-mirror-index.md)

Единая таблица всех записей папки `Z:\proshivka\mv10\sources`: ~240 git-клонов (`--depth 1`) + наши исторические скан-документы + справочные фрагменты. Теги — из [landscape-map.ru.md](landscape-map.ru.md).

Метка достоверности в таблице: `[EXT-CAM]` — проверено авторами чужого проекта на железе (их слова).

`*` = описание по имени/контексту скана; содержимое папки детально не разбиралось. Зеркало read-only; докачка — скриптами [github-round-2026-12-03/](github-round-2026-12-03/README.ru.md), методика — [methodology.ru.md](methodology.ru.md).

## Легенда тегов

| Тег | Тема |
|---|---|
| `og-nikon` | Open gate / видео-геометрия Nikon |
| `og-sony` | Open gate (Sony) |
| `fw-container` | Контейнер/криптография/пересборка прошивки |
| `sapp` | SAPP / спасение кирпича |
| `qemu` | Эмуляторы QEMU/Unicorn |
| `raw-video` | RAW-видео и raw-кодеки |
| `live-access` | Живой доступ (PTP/USB/инъекции) |
| `nikon-mod` | Nikon EXPEED 6 семейство (Z5/Z6/Z30/Zfc/Z50/Z6II/Z7II): моды |
| `nikon-mod-e7` | Nikon EXPEED 7 (Z8/Z9/Zf/Z6III/ZR): доноры методологии |
| `nikon-re` | Nikon RE (DSLR/старые платформы) |
| `coolpix` | COOLPIX |
| `sony-custom` | Sony: кастом-прошивки с переподписью |
| `sony-re` | Sony: RE/рескью/эмуляция/база знаний |
| `sony-lut` | Sony: LUT/цвет |
| `sigma` | Sigma fp (Milbeaut) |
| `fuji` | Fujifilm (RTOS) |
| `pentax-ricoh` | Pentax/Ricoh (Milbeaut/Linux/T-Kernel/REALOS) |
| `gopro` | GoPro GP1/GP2 (= SC2000 кремний) |
| `sdk` | Socionext/Milbeaut SDK и загрузчики |
| `tkernel` | T-Kernel / TRON |
| `linux` | Linux mainline / справочные драйверы |
| `menu-lut` | Picture Control / NP3 / LUT-инструменты |
| `tools-host` | host-side утилиты (тетеринг, конвертеры) |
| `hasselblad` | Hasselblad |
| `leica` | Leica |
| `olympus` | Olympus/OM System |
| `misc` | Смежные сцены |
| `scan-doc` | наш исторический скан-документ |
| `ref-fragments` | справочные фрагменты документации |

## Таблица

| Запись зеркала | Тег | Почему интересно |
|---|---|---|
| `11ly322_nextz5-fw` | `fw-container` | Контейнер EXPEED 6 (Z5 C1.50): XOR-маски T1/T2/T3 универсальны для Z5/Z6/Z7II/Z50/Z6II/Z8; голый модуль принимается по CRC16, дайджест обходится; патчи 900 с/24 ч, битрейт 135 Мбит [EXT-CAM] |
| `11ly322_z5-fw-research` | `fw-container` | Предшественник nextz5-fw (старое имя того же автора) |
| `1219864497a-tech_A7R3A-Expanded-Menu-P5` | `sony-custom` | Memory-injection: +7-я категория меню на a7R IIIA без записи во флеш |
| `19h_ida-uniphier-ipp` | `sdk` | IDA-загрузчик/разбор IPP Uniphier — справочник по ISP-блокам соседнего линьяжа |
| `23202_goprofw` | `gopro` | GoPro fw-лаборатория: ispterm (RTOS-шелл из Linux), AMP-чертежи «возможности диктует RTOS» |
| `3376135811-prog_A7R3-BionzX-cRAW-Research` | `sony-re` | аудит readout/пропускной способности, 2.6K 12-бит внутренний cRAW — параллель нашей задачи потолков |
| `A2Sumie_NijiN` | `nikon-re` | BORYOZA-конвертеры Sony E→Nikon Z: релизы прошивок конвертеров, Android ConvMan |
| `A2Sumie_NijiN.WaveletRawDec` | `raw-video` | clean-room многопоточный C++17 декодер wavelet-камерных форматов (класс N-RAW/HE) |
| `A2Sumie_NijiN.converters` | `nikon-re` | релизы + Android ConvMan к NijiN |
| `ADCDS_gopro-root` | `gopro` | root на GoPro через сервисную команду |
| `AchooLuv_NikonLink` | `tools-host` | Android-пульт Z-камер: live view, тап-фокус, интервалометр |
| `Ackermancxy_z8-negative-auto` | `nikon-mod-e7` | плагин Fenestra (.wlm): инверсия негатива, 3D LUT 33×33×33, менеджер LUT — образец SDK-возможностей модуля |
| `AleLosco_OpenEXPEED-Nikon-D90-Firmware-Research` | `nikon-re` | D90 (ранний EXPEED): пакеты, A/B-образы, Ghidra-скрипты D90Record8Wait*, ~55% — форматы общие с нашими |
| `Anasshlaibi_nikon-zr-opengate-lab` | `og-nikon` | доказанный 3:2-конверт ZR 6064×4040 по реальным .R3D; формат TICO-RAW слайсов; open-gate 6K как карточный .wlm Fenestra [EXT-CAM] |
| `Aristyo2006_z50-HighBitrate` | `nikon-mod` | попытка high-bitrate на Z50 (контекст ранних сканов)* |
| `DavidBuchanan314_--_ILCE-7M4-RE` | `sony-re` | BootROM serial boot, fastboot payload RP2040, AES-XTS eMMC без подписей — ключи опубликованы |
| `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` | `sony-re` | GPL-ядро BIONZ XR 4.9 arm64 (udif/mach-cxd900xx) — сравнение драйверной базы |
| `Djoulzy_PentaxK1mark2` | `pentax-ricoh` | исследование прошивки Pentax K-1 II (SOFTUNE REALOS) |
| `Erlla_--_sony-a7m4-custom-firmware` | `sony-custom` | эталон кастом-прошивки: пересборка+переподпись, установка штатным апдейтером с SD; фильтры/звуки/LUT |
| `FenchylFeng_z7-qemu` | `qemu` | форк z7-qemu, через который wonder-lantern-z7 строит QEMU-интеграцию |
| `Findefor_Z6ModKit` | `nikon-mod` | офлайн-исследование Z6 II C1.70: video pipeline, service protocol, периферия, recovery evidence |
| `Fly-beep-256_z62_qemu` | `qemu` | эмулятор Z6 II (неполный клон) |
| `FreexFox_project-arcoiris` | `nikon-re` | кастомная прошивка D300s v1.02 с ручным live view — образец патчей до-EXPEED эпохи |
| `GITHUB-HASSELBLAD-SJCAM-2026-11-22-RU.md` | `scan-doc` | наш свод скана «hasselblad/sjcam» от 22.11 (исторический) |
| `GITHUB-M10V-ARMV7-2026-11-22-RU.md` | `scan-doc` | наш свод скана «milbeaut/armv7» от 22.11 (исторический) |
| `GITHUB-NIKON-2026-11-15-RU.md` | `scan-doc` | первый свод скана «nikon» от 15.11 (копия также в docs/snapshot-2026-11/) |
| `GITHUB-NIKON-2026-11-20-RU.md` | `scan-doc` | второй свод скана «nikon» от 20.11 (копия также в docs/snapshot-2026-11/) |
| `GoPro-Research` | `gopro` | GP1 = SC2000A (тот же класс кремния): DTS, RTOS-задачи, утилиты |
| `He0xD4C0_Nikon_Z5_2-firmware-research` | `nikon-mod` | исследование прошивки Z5 II (неполный клон)* |
| `Hearts-Ace_--_sony-a7r5-custom-firmware` | `sony-custom` | порт кастом-прошивки Erlla на другой корпус (A7M4→A7RM5): методика портирования |
| `Issue421_leica-m10-toolkit` | `leica` | тулкит прошивки Leica M10* |
| `Itinerary200_a7m4-lut` | `sony-lut` | конвертер .cube → camera-look v2 JSON (формат LUT-банков A7 IV) |
| `JKWTCN_z7ii-extensions` | `nikon-mod` | Z7II (наш EXPEED 6): 28+ функций — RAW12 ZRV + CinemaDNG, pixel shift 4/8/16/32 с IBIS-калибровкой, bird AF, FTP [EXT-CAM] |
| `Jimmy6Smiles_--_Hasselblad-X2DII-400MP-Source` | `hasselblad` | исходники/исследование X2DII 400MP* |
| `Jimmy6Smiles_--_Hasselblad-X2DII-Extensions` | `hasselblad` | расширения X2DII* |
| `Jimmy6Smiles_--_Sony-Alpha-Research` | `sony-re` | α1 II fw 4.00: цепочка нативного кода MSC→Jiritsu→ld.so.preload→SD |
| `Kagander_a6000-Mods` | `sony-custom` | онкамерный установщик модов-меню (a6000, родственный ARMv7-корпус) |
| `Konamill-bot_--_x2d-cim-notes` | `hasselblad` | заметки CIM X2D (cam interface module)* |
| `KonradIT_gopro-firmware-archive` | `gopro` | архив прошивок GoPro |
| `LORDHanashiro_nikon-z7ii-research` | `nikon-mod` | исследование Z7II* |
| `Lincan19540_--_fx30-firmware-research` | `sony-re` | полная service-цепочка FX30 с исполняемым кодом |
| `Lost-week-1025_CXD90057-CST` | `sony-re` | контейнер/шифрование/целостность fw BIONZ XR + офлайн-верификатор |
| `LuisVergara-kun_d3500-expeed4-research` | `nikon-re` | RE-исследование D3500 (EXPEED 4): доки + evidence, без распространения прошивки |
| `LuoStickmin_D750-QEMU` | `qemu` | D750: QEMU-валидация boot-chain (M0), дамп LCD, битрейт 1080p 64/60 |
| `LuoStickmin_D780-QEMU` | `qemu` | D780 = EXPEED 6: boot-chain прототип QEMU 11.1 (overlay machine) |
| `LuoStickmin_D850-QEMU` | `qemu` | D850 (EXPEED 5): boot-chain валидация в QEMU |
| `LuoStickmin_E4_HQ_VID` | `nikon-re` | EXPEED 4: multi-model патчер HQ-битрейта и подписей меню |
| `LuoStickmin_FAILED_RESEARCHING` | `nikon-re` | честный «отрицательный» репо-журнал неудавшихся исследований |
| `LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` | `nikon-re` | распаковка/анализ EXPEED 4/5 (D750, D810…), K8-ключи 5 моделей |
| `LuoStickmin_nikon-d200-to-e3-evidence` | `nikon-re` | evidence D200→E3 (эволюция EXPEED)* |
| `LuoStickmin_nikon-l-data` | `fw-container` | контейнер «L firmware» (Distortion Control Data): CRC16+XOR |
| `MJ-best_np3-lab` | `menu-lut` | неофициальный Mac-приложение для Nikon Z Flexible Color (.NP3) с SD |
| `Maiengelei_Nikon_Pixel_Merge` | `tools-host` | host-side утилита pixel merge (тетеринг)* |
| `Maiengelei_Nikon_USB_Export` | `tools-host` | host-side экспорт по USB (тетеринг)* |
| `Meghnus_oly-truepic-harness` | `olympus` | харнес TruePic (Olympus)* |
| `Narrowcat_FReLIT-CMOS` | `live-access` | D5100: 1.7-КБ RAM-инъекция по USB перехватывает шину сенсора → still 14 бит из Live View [EXT-CAM] |
| `Nielk74_ricoh-gr3-doom` | `pentax-ricoh` | DOOM на GR III — доказательство «можно ли вообще» для Milbeaut+Linux |
| `NikonUnlock` | `nikon-mod` | summershrimp: разблокировка HDMI RAW на Z6/Z7/Z6II/Z7II — единственный проект по HDMI-тракту нашего чипа |
| `Ninals-GitHub_TRON` | `tkernel` | зеркало TRON-материалов* |
| `Origami-Forever_nikon-z50-3x3-grid` | `nikon-mod` | data-only патч сетки ровно Z50 C2.60: счётчики 0x106627C2–0x1066280E + CRC; размер модуля = наш eg1630 [EXT-CAM] |
| `PIPA12344_Fenestra-Z8-C311-source` | `nikon-mod-e7` | публичные исходники порта Fenestra Z8 C3.11: SDK, модули, сборка |
| `PIPA12344_NikonFirmwarePatch-04.18` | `nikon-mod-e7` | форк NikonFirmwarePatch до 04.23: Log3G10/RWG, S-Log3 + View Assist (железо 04.11), WAV с карты |
| `PIPA12344_z8-card-wav` | `nikon-mod-e7` | карточный WAV-звук затвора на Z8 (сателлит) |
| `PIPA12344_z8-full-pool-shutter-sound` | `nikon-mod-e7` | «полный пул» звук затвора Z8 (сателлит) |
| `PacoZhou1_--_Open-Hasselblad` | `hasselblad` | открытое исследование Hasselblad* |
| `Penth4x_k10d-firmware-c` | `pentax-ricoh` | прошивка K10D (старая Pentax платформа)* |
| `Pinksert_D200-firmware-analysis` | `nikon-re` | анализ прошивки D200* |
| `Pinksert_D300-emulator-analysis` | `nikon-re` | функциональная эмуляция main-CPU D300 (Fujitsu FR, B-секция): дисплей… |
| `Pinksert_D300-firmware-analysis` | `nikon-re` | анализ прошивки D300* |
| `Pinksert_D90-firmware-analysis` | `nikon-re` | анализ прошивки D90* |
| `Plena258_Plena258-NIKON-Z6-BIN-restore` | `fw-container` | [EXT-CAM] ремонт чужого мода Z6 диффом по «реестру»; найдена таблица сервисов экспозиции/Tv (109→119) |
| `PrintStructor_--_sony-cxd90014-swd-recovery` | `sony-re` | неразрушающий SWD debug/восстановление boot-loop на CXD90014 |
| `PuzzleFF_nikon-z-region-unlock` | `nikon-mod` | регион-разблокировка Z (контекст скана)* |
| `PuzzleFF_zfc-patchkit` | `nikon-mod` | Zfc: camera-verified патчи, воспроизводимые от официального пакета (v2.0) |
| `PuzzleFF_zfc-shutter-converter` | `nikon-mod-e7` | браузерный WAV→8 кГц/16 бит PCM с записью на SD (к zfc-patchkit) |
| `RafalB82_sony-a6000-re` | `sony-re` | «почему a6000 не умеет 4K»: DFE CXD90027 владеет readout, кодек CXD4236 отдельный |
| `RdWing_Fenestra` | `nikon-mod-e7` | порт Fenestra (Z8/Z9/Zf/Z6III школа) от RdWing |
| `RdWing_nikon-lut-to-np3` | `menu-lut` | конвертер LUT → NP3 (дубль YCX81) |
| `RdWing_z63patch` | `nikon-mod-e7` | патчи Z6III (EXPEED 7): скрытые строки меню размера кадра |
| `RebornTGW_--_Sony-Open-Gate-Lab` | `og-sony` | статическая карта сенсор+энкодер таблиц 3840×2560 (a6700) + задокументированные тупики PTP |
| `Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit` | `hasselblad` | тулкит прошивки X1D-50c* |
| `South-Bridge_z8-custom-shutter-sound` | `nikon-mod-e7` | свой звук затвора Z8 (upstream, найден через PIPA12344) |
| `South-Bridge_z8-single-point-subject-detection` | `nikon-mod-e7` | Z8: детекция субъекта в Single-point AF + приём «дыра в блоке настроек = persistent-хранилище» |
| `Thresher1861_NikonAIControl` | `tools-host` | Android-OTG пульт + monitor (тетеринг)* |
| `WeiCheng97_--_Hasselblad-X2d-series-5g-unlock` | `hasselblad` | 5G-разблокировка X2D* |
| `WonderLantern_Fenestra` | `nikon-mod-e7` | Fenestra-семейство WonderLantern (Z8/Z9/Zf моды) |
| `WonderLantern_WonderLantern-z6` | `nikon-mod` | Z6: звук затвора, сетки (бинарники/оверлеи) |
| `WonderLantern_nikon-fw-key-tool` | `fw-container` | расшифровка прошивок Z5…Z50/Zfc — наши XOR-ключи совпали с универсальными |
| `WonderLantern_wonder-lantern-z30` | `nikon-mod` | Z30 C1.20 (тот же чип): битрейт до 400М, slow-mo, маски, зебра, module-host — ближайший донор (★342) |
| `WonderLantern_wonder-lantern-z7` | `nikon-mod` | Z7 C3.80 сид-лоад: EG161080 в MAIN + Z7APP.BIN на карте + фолбэк — самая безопасная схема доставки |
| `WonderLantern_z30-qemu` | `qemu` | эмулятор Z30 (тот же EXPEED 6): RAW→ISP→экран; nikon-z30-gpu.h (SMAPH-F) используется нашим эмулятором |
| `WonderLantern_z30-sapp` | `sapp` | bare-metal SAPP.BIN для Z30 (наш чип): LCD из NOR BootLoader, Unicorn-тесты всего образа; код отозван, осталась методология |
| `WonderLantern_z5-sapp-rescue` | `sapp` | [EXT-CAM] спасение кирпича Z5 через карточный SAPP*.BIN (без подписи); «3 кнопки ДО батареи»; SAPP_DATA_IO |
| `WonderLantern_z63-qemu` | `qemu` | новая машина Z6III: 57 патчей QEMU 10.2.4, MCU STM32F4, байонет-synth, TCG-плагины |
| `WonderLantern_z7-qemu` | `qemu` | эмулятор Z7 C3.80 |
| `WonderLantern_z8-qemu` | `qemu` | эмулятор Z8 |
| `WonderLantern_z9-qemu` | `qemu` | эмулятор Z9 (EXPEED 7 базовая машина) |
| `WonderLantern_zr-qemu` | `qemu` | ZR: запись 4K HEVC Main10 и 6K R3D NE внутри эмулятора; квалификация записи |
| `XCQi_Nikon-1-custom-firmware` | `nikon-re` | Nikon 1 J5: MF-лупы, интервал 1 с, разблок пунктов — маленькая EXPEED-платформа |
| `XinmiaoZhao_NikonFirmwarePatch` | `nikon-mod-e7` | [EXT-CAM] Z8 C3.11 (★637): 3:2 open-gate N-RAW, de-squeeze, ProRes/H.265, N-Log, pre-capture, pixel shift |
| `YCX81_fenestra-z8` | `nikon-mod-e7` | эмуляция-only порт Fenestra Z8 C3.11 (CC BY-NC-SA) |
| `YCX81_lut-to-np3` | `menu-lut` | офлайн .cube → Nikon Flexible Color (.NP3) конвертер |
| `YCX81_z8-qemu` | `qemu` | эмулятор Z8 C3.11 с нативными меню и симулированным RAW live view |
| `aa2246740_projectricoh` | `pentax-ricoh` | проект Ricoh (контекст)* |
| `abaeyens_qemu-expeed` | `qemu` | Z6II, двойной EXPEED 6; модель H.264-кодера на нашем адресе 0x24070000 — основа виртуального рекордера |
| `adasngle_testmywatch` | `sdk` | заголовки iAnywhere Blue SDK 2.1.1 (BT-стек, как в ARM926 камеры; Confidential — только константы) |
| `ahonn_GRKit` | `pentax-ricoh` | нативный код с SD на GR: live preview/оверлеи — образец рисования на экране без правки прошивки |
| `aiaadikari-glitch_coolpix-p600-re` | `coolpix` | COOLPIX P600 (Zoran COACH): XOR T1^T2^T3 с бутстрапом из паддинга; посмертный разбор кирпича; RAW unlock |
| `alexhude_LeicaHacks` | `leica` | LeicaHacks — инструменты M-серий* |
| `alperkaganavci_nikon-raw-playback` | `raw-video` | clean-room TICO RAW декодер N-RAW (.R3D/.NEV) для FFmpeg — формат Nikon raw-video в открытом виде |
| `andreasmalataras_D700-Manual-focus-Trap` | `nikon-re` | trap focus D700: суб-CPU Renesas H8SX, реверс логики спуска; «A=кнопки/B=меню» раскладка |
| `arcanelantern_a1ii-open-gate-test` | `og-sony` | A1 II: урок «прямой подход не работает» + альтернативный метод 3x3 |
| `arcanelantern_a6700-open-gate-test` | `og-sony` | APS-C 6192×4128 ≈ наш сенсор: contrib-порт, правила окон (start row mod 4, PDAF-чётность) |
| `arcanelantern_a7iii-open-gate-test` | `og-sony` | старый BIONZ X: фронтенд-регистровая бисекция — методологически наш peek/poke-мир |
| `arcanelantern_a7iv-open-gate-test` | `og-sony` | базовый кит (★167): designs/*.json, 5.7K@300Мбит I/P-only, 6.9K сквиз, HEVC 2-инструкцией, nrsoff |
| `arcanelantern_a7s-open-gate-test` | `og-sony` | A7S I (2014): патч из 2 байт кода → 3:2 — эталон минимального пути |
| `arcanelantern_a7siii-open-gate-test` | `og-sony` | лимит кратности 32 скейлер-юнита (4240→4224), 4224×2816 pixel-perfect |
| `arcanelantern_fx2-open-gate-test` | `og-sony` | самый полный пайплайн: PAL 3840×2560@25p + до 6528×4288, HEVC25, Де-сквиз меню, PORT_NOTES 46 КБ, AGENTS.md |
| `arcanelantern_fx30-open-gate-test` | `og-sony` | APS-C видео: 5.7K state, cardspeed_apply (отключение V90-гейта), урок v1→v2 |
| `arcanelantern_zve1-open-gate-test` | `og-sony` | hevc25, burst80 (разгон RAW-серии), 4224×2816 pixel-perfect |
| `bionz-x-research` | `sony-re` | a6400: QEMU+Unicorn платформа; Mod Loader v2 (вкладка «Mods»), LogC3, RAM-инъекция в im.elf |
| `blueicx_NikoZ8S` | `nikon-mod-e7` | NikoZ8S (контекст скана)* |
| `caioluders_gr3x-lain-edition` | `pentax-ricoh` | мод GR IIIx «lain edition»* |
| `charlatanshost_fp-codec-lab` | `sigma` | кодек-лаборатория Sigma fp |
| `chen001-design_nikon-z50-downloads` | `nikon-mod` | страница загрузок для Z50 (контекст)* |
| `cokeenet_zve10-qemu` | `sony-re` | QEMU ZV-E10 со стоковой fw; спасён реальный кирпич однобайтовой правкой ld.so.preload |
| `cqkking_ricoh-gr4-4k-mod` | `pentax-ricoh` | 4K-мод GR IV (родня наших потолков) |
| `cqkking_ricoh-gr4-ai-af-mod` | `pentax-ricoh` | AI-AF мод GR IV* |
| `cqkking_ricoh-gr4-hlg-mod` | `pentax-ricoh` | HLG-мод GR IV* |
| `cskx097986_nikon-d5300-firmware-patch` | `nikon-re` | D5300: выбор сжатия NEF + «Bypass RAW corrections» (star-eater off, пол 600→372); [docs/pipeline.md](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/pipeline.md) — разбор RAW-пайплайна |
| `daqwankoenig_nikon-coolpix-research` | `coolpix` | переименование/расширение p510-research: методология «цели-на-каждую-модель» |
| `daqwankoenig_nikon-p510-research` | `coolpix` | исследование COOLPIX P510 (предшественник coolpix-research) |
| `derrickyau9_--_Hasselblad-X2DII-ADB-Enable` | `hasselblad` | включение ADB на X2DII* |
| `duart38_--_Hazel-firmware` | `hasselblad` | прошивка платформы «Hazel» (Hasselblad)* |
| `dwc3-reference-fragments` | `ref-fragments` | наши фрагменты документации DWC3 (USB) для справки |
| `ea_bosch_headunit_root` | `sdk` | root головного устройства Bosch на Milbeaut — бытовой пример того же чипа |
| `ephowe_nikon-z8-halfpress-raw-precapture` | `nikon-mod-e7` | half-press RAW pre-capture на Z8 (контекст)* |
| `fishcu_oly_fw_analysis` | `olympus` | анализ прошивки Olympus (контекст)* |
| `flatpanda_om-emu` | `olympus` | эмулятор OM-системы (контекст)* |
| `fujihack_fujihack` | `fuji` | Fujifilm (★483): USB read/write/exec, заголовки RTOS API, POSIX/graphics-слои — техники RTOS-хуков |
| `gasdevmco_leica-m8-firmware` | `leica` | прошивка Leica M8* |
| `gerard662_nikon-picture-control-matcher` | `menu-lut` | сопоставление Picture Control (host-side) |
| `gh-search-2026-11-20` | `scan-doc` | наш сервисный дамп выдачи поиска от 20.11 |
| `gopro_OpenGoPro` | `gopro` | официальный Open GoPro (протокол, не прошивка) |
| `gr3x-fw-hack` | `pentax-ricoh` | fw-хак GR IIIx (Linux-сторона) |
| `gueipul_--_sigma-fp-l-opengate-cinemod` | `sigma` | [EXT-CAM] open gate на Milbeaut-камере (Sigma fp L): 1:1/4:3/6:5 + 48/50p — ближайший по кремнию прецедент |
| `haotiandi1011-lgtm_1dlut-z30-filters` | `menu-lut` | 1D-LUT фильтры на Z30 (двусторонняя запись с ПК/камеры) |
| `huwanduf_P7000-SCN-Firmware` | `coolpix` | SCN-прошивка COOLPIX P7000 (до-EXPEED эпоха)* |
| `hypoxic_GP2-linux-4.19.124` | `gopro` | официальное GPL-ядро GP2 (4.19): драйверы Socionext — GPIO/CLKSTOP/EXIU раскладки ровно наших видов |
| `hypoxic_gopro-HERO7` | `gopro` | HERO7 (GP1): DTB Linux-стороны без узлов дисплея (им владеет RTOS); список задач T-Kernel |
| `hypoxic_m16c-interface` | `gopro` | UART-программатор M16C (сопроцессор GoPro) |
| `i-am-shodan_PHDK` | `pentax-ricoh` | PHDK (Pentax dev kit?) (контекст)* |
| `i-am-shodan_PentaxFirmwareTool` | `pentax-ricoh` | инструмент прошивок Pentax (контекст)* |
| `iampaulc_open-camera-firmware` | `nikon-re` | мульти-брендовый RE-тулкит (126 моделей): 23 Nikon DSLR nkpack CFW-FULL; per-model компаньоны не качаем |
| `iant4093_TruongStream` | `tools-host` | universal webcam утилита (тетеринг) |
| `icxnc1_nikon-z8-rust-builder` | `nikon-mod-e7` | GUI-сборщик патчей Z8 на Rust с воспроизводимой верификацией |
| `idontknownihil_gr3-film-mods` | `pentax-ricoh` | film-моды GR III* |
| `jeromykovatana_opengate-studio` | `og-sony` | RAM-only open gate FX3/a7S III/ZV-E1: 3:2 MP4-заголовки + rtmd-гироскоп для Gyroflow |
| `jhihhe_Jhih-FilmLab` | `sigma` | 82 цвет-рецепта на Sigma fp (fpSup) |
| `jpereiranet_nef-inject` | `tools-host` | синтез Bayer-мозаики и инъекция RAW в NEF 14-bit — тестовые данные для нашего эмулятора |
| `jr4qpv_rtk_kernel` | `tkernel` | T-Kernel 2.02 + T2EX на Raspberry Pi (Pi 2 = Cortex-A7) — живая плата той же школы |
| `keowu_--_sjcam` | `misc` | исследование прошивки SJCAM* |
| `killsmm_m10v_multimedia_server` | `sdk` | компаньон SDK SC2000: медиасервер Linux-стороны |
| `killsmm_m10v_qt_host_controller` | `sdk` | компаньон SDK SC2000: Qt-контроллер хоста |
| `knowXD_--_nex7-firmware-research` | `sony-re` | RE-заметки NEX-7 (CXD4132) — генеалогия SoC Sony |
| `koshiro_nikond750` | `nikon-re` | исследование D750 (контекст)* |
| `lachgil_sigma-fp-lab` | `sigma` | лаборатория Sigma fp |
| `lemonadesaltbagel_GR4-DOOM` | `pentax-ricoh` | DOOM на GR IV |
| `lemonadesaltbagel_GR4-LUTSmith` | `pentax-ricoh` | LUT-кузница GR IV |
| `lemonadesaltbagel_GR4-MonoUnlock` | `pentax-ricoh` | разблокировка Mono-профиля GR IV |
| `lemonadesaltbagel_GR4-XPanUnlock` | `pentax-ricoh` | XPanUnlock GR IV: смена окна считывания — родня open gate |
| `leogenot_--_sony-a7m4-custom-firmware-open-gate` | `og-sony` | open gate в пересобранной прошивке A7 IV: меню Open Gate, ~300 Мбит при «100M», I/P-only |
| `linux-mainline-analogs-8d7fe988` | `linux` | 14 файлов mainline как «словарь блоков»: exynos fimd, rockchip/imx PLL, ti clkctrl, dw-mipi-dsi… |
| `linux-mainline-milbeaut` | `linux` | драйверы M10V из mainline: milbeaut-m10v.dtsi, clk/sdhci/hdmac/xdmac/usio/timer |
| `lukaj99_ticoraw` | `raw-video` | clean-room bit-exact Rust-декодер NEF HE/HE* |
| `lukebaze_LeicaM8-mod` | `leica` | мод Leica M8* |
| `m10v_ca7_rtos` | `sdk` | заводской SDK SC2000: SMP T-Kernel для CA7MPCore — наш справочник ядра (SYSCONF/T_CTSK/boot совпадают формат-в-формат) |
| `m10v_mono` | `sdk` | тот же SDK (linux-bsp/app; полный checkout в Windows невозможен из-за aux.c) |
| `ma1co_OpenMemories-Docs` | `sony-re` | каноническая база знаний Sony: таблица SoC (MB8AC102 = Milbeaut!), µITRON |
| `ma1co_Sony-PMCA-RE` | `sony-re` | USB service-протокол Sony: backup-свойства, дампы, приложения — фундамент сцены |
| `masterflai_pmca-re-reloaded` | `sony-re` | активный Rust-форк PMCA-RE |
| `matheusbgodoi_--_sony-a6700-open-suite` | `og-sony` | инженерный справочник BIONZ XR a6700: COW-RAM механики, 4-слойный read-only бэкап |
| `matnetik_m11-firmware-notes` | `olympus` | заметки прошивки M11 (контекст)* |
| `missingno7_nevtoraw` | `raw-video` | экстрактор кадров из Nikon NEV raw-видео |
| `mouseos_nikon-coolpix-b500-research` | `coolpix` | B500: отладочная консоль `pc` (включает UVC!) и EnableTest.txt — заводские тест-режимы; лимиты=софт |
| `n3therlands_z7-qemu` | `qemu` | Z7: QEMU overlay + браузерный контроллер + Bayer-сцена |
| `new-Beginner_nikon-z62-qemu` | `qemu` | эмулятор Z6 II (дубль имени) |
| `new-Beginner_z62-qemu` | `qemu` | эмулятор Z6 II |
| `nightglasses_z7ii-qemu` | `qemu` | эмулятор Z7II |
| `nils-fl_RicohGR` | `pentax-ricoh` | Ricoh GR (контекст)* |
| `nivag8899_olympus-em1m3-research` | `olympus` | исследование OM-1 Mark III (контекст)* |
| `noahengelking_nikon-d7500-firmware-notes` | `fw-container` | D7500 (EXPEED 5): **те же 3 глобальные XOR-таблицы на 15 телах!**, дайджест SHA1(body‖K8), модуль в Unicorn |
| `novaglow577-arch_nikon-z9-0532` | `nikon-mod-e7` | Z9 0532 (контекст скана)* |
| `nsud-dev_ghidra-mn103` | `tools-host` | Ghidra-модуль MN103 — тулкит для разборки соседних платформ |
| `nsud-dev_olympus-firmware-notes` | `olympus` | заметки прошивок Olympus (контекст)* |
| `ottokiksmaler_nx500_nx1_modding` | `misc` | классика модов Samsung NX500/NX1 (DrDre-школа) |
| `overscanindustries_koma` | `misc` | koma (контекст скана)* |
| `papepopa_d7200fw` | `live-access` | [EXT-CAM] D7200: HQ 64 Мбит/с, co64 >4 ГиБ, клипы 9 ч; **PTP-опкод 0x90D0 = RAM-peek 384 МиБ из живого стока** |
| `radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion` | `pentax-ricoh` | разбор fw GR IV: память AMP, заводское меню, QEMU-подъём стокового ядра |
| `ricoh-imaging_oss` | `pentax-ricoh` | портал GPL Ricoh: ядра GR IIIx/GR IV/K-3 III (Stubby 1.00.1 + Linux 5.15 для GR IV — новее нашего m10v_mono) |
| `rikardwallen_--_x1d-remote` | `hasselblad` | пульт X1D* |
| `s3lemming_z9-firmware-patch` | `nikon-mod-e7` | upstream патчей Z9 (найден через PIPA12344) |
| `s3lemming_z9-qemu` | `qemu` | эмулятор Z9 от s3lemming |
| `scanfsec_--_cim-diffs-public` | `hasselblad` | публичные диффы CIM (X2D)* |
| `scanfsec_--_hasselblad-x-unleashed` | `hasselblad` | Hasselblad X «unleashed»* |
| `sedirk_nikon-z-astro-firmware` | `nikon-mod` | астро-прошивка Z-серии (Z6 Modified22): star-eater bypass, выдержки до 900 с — школа для EG1630 |
| `simeonpilgrim_nikon-firmware-tools` | `fw-container` | классический декодер контейнера Nikon (DSLR-поколения) |
| `sony-zve10-gpl-2.02` | `sony-re` | GPL-ядро ZV-E10 2.02 (Linux 3.0.27): mach-cxd900x0 с копирайтами FUJITSU/SOCIONEXT — доказательство родства |
| `soralis0912_--_sony-a7cii-open-gate-test` | `og-sony` | WIP-кит A7C II (формат дизайна, офлайн-чекер) |
| `soralis0912_MB8AC031-CFW` | `sony-custom` | кастом-fw на базе MB8AC031 — автор работает и по Nikon-линейке Milbeaut |
| `sputier_raw-net` | `tools-host` | .NET NEF-читалка (тетеринг-сателлит) |
| `stubby-1.60.1` | `sdk` | загрузчик Socionext stubby для SC2000/GP1/M8M |
| `t2r05_fx30-senser-map` | `sony-re` | карта Senser/Jiritsu команд FX30 + appFw product-flag патчи равной длины |
| `terraseraph_nikon-remote` | `tools-host` | Windows USB-пульт с live view — что их PTP-конвейер умеет |
| `tkernel` | `tkernel` | исходники T-Kernel (загрузка TRON Forum) |
| `tokim25_nikon-z30-research` | `nikon-mod` | Z30 (наш чип): отчёт о boot-loop — предупреждение о рисках |
| `trolldbois_theta` | `pentax-ricoh` | Ricoh Theta S: SOFTUNE REALOS/ARM — та же ОС, что в блоке ARM926 Z50 |
| `tron-forum_mtk3_bsp` | `tkernel` | T-Kernel 3.0 BSP (справочное ядро) |
| `tron-forum_mtk3_bsp2` | `tkernel` | T-Kernel 3.0 BSP rev.2 |
| `tron-forum_mtk3_ext_sec` | `tkernel` | T-Kernel 3.0 Extension/Security спецификации |
| `tron-forum_mtk3bsp2_samples` | `tkernel` | примеры T-Kernel 3.0 BSP2 |
| `tron-forum_mtkernel_3` | `tkernel` | mtkernel 3 (µT-Kernel) исходники |
| `tron-forum_t2ex` | `tkernel` | T2EX расширение исходники |
| `tron-forum_tkernel_2` | `tkernel` | T-Kernel 2.0 исходники (ближайшая открытая родня SMP T-Kernel 1.00.01 камеры) |
| `tylermcm_WonderLanternZ7` | `nikon-mod` | старое имя tylermcm/nikon-z7-extensions |
| `tylermcm_nikon-z7-extensions` | `nikon-mod` | Z7: pixel shift 4/8/16 hardware-verified (IBIS ≤0.15 px), WAV-звук с карты, сетки |
| `uben001_fp-ELZone-FalseColor-toggle-legends` | `sigma` | EL-Zone/False Color тогглы на Sigma fp |
| `waiw18_video-to-camera-mov` | `tools-host` | конвертер «видео ПК → MOV, проигрываемый камерой» (Z5II проверено) |
| `wjhrdy_fpl-modkit` | `sigma` | modkit Sigma fp (Screen Flip и пр.) |
| `wonder-lantern-z30` | `nikon-mod` | клон wonder-lantern-z30 под старым flat-именем |
| `wonder-lantern-z5` | `nikon-mod` | клон wonder-lantern-z5 (Z5 C1.50: гистограмма, зебра, сетки, загрузчик модулей) |
| `wonder-lantern-z50-firmware` | `nikon-mod` | ha1vk: **кастом-fw ровно Z50 C2.60** — звук затвора (+22 КБ хуки); единственный проект именно под Z50 |
| `xiaoqingfeng0526_z62-qemu-lab` | `qemu` | лаборатория эмулятора Z6 II |
| `xioi_z6iifw_patch` | `nikon-mod` | патч-фреймворк Z6 II |
| `xtd1145_z6ii-fw-lab` | `nikon-mod` | Z6 II fw lab: QEMU-скаффолд, веб-консоль, скрипты анализа (29 пакетов патчей) |
| `xulfr_om-firmware-atlas` | `olympus` | атлас прошивок OM (контекст)* |
| `xxxizum1kxxx_rev_k52s` | `misc` | REV K52S (контекст скана)* |
| `xyl-g_Nikon-Pill` | `nikon-mod-e7` | нативный GUI-сборщик патчей Z8 (SwiftUI + WinUI 3) |
| `youyli03_z5mod` | `nikon-mod` | Z5 C1.50: загрузчик модулей с SD через MY MENU, замена звука затвора, RAM-лог |
| `yunhyok_pentax-k3ii-firmware-analysis` | `pentax-ricoh` | анализ прошивки K-3 II (контекст)* |
| `yunhyok_pentax-k3iii-firmware-analysis` | `pentax-ricoh` | K-3 III: «verified Socionext UART source» — подтверждение UART Socionext |
| `yunhyok_pentax-q7-firmware-analysis` | `pentax-ricoh` | анализ прошивки Q7 (контекст)* |
| `z5-qemu` | `qemu` | клон z5-qemu под плоским именем |
| `z6-qemu-ref` | `qemu` | референсный клон z6-qemu |
| `zhaoo_m10v` | `sdk` | GR III (zhaoo/m10v): хуки-гайды с проверкой слов, трамплины, отладка — приёмы, перенесённые в наши сборщики |
| `zve10-2026-11-22` | `sony-re` | бандл ZV-E10-репо из скана 22.11 (тулкит dino2048, QEMU, языки и пр.) |
| `zynqmp-regs-trm-md-usb3-fragments` | `ref-fragments` | наши фрагменты TRM Zynq UltraScale+ (USB3) для справки |

*Всего: 247 записей. Генерируется скриптом [scripts/build_sources_index.py](../scripts/build_sources_index.py); после докачки зеркала — дополнить таблицу и перегенерировать.*
