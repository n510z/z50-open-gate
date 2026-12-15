#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generates docs/sources-mirror-index.md and docs/sources-mirror-index.ru.md
from the single data table below (one row per entry of mv10/sources, snapshot 2026-12-03).
Run:  python -I scripts/build_sources_index.py
"""
import io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, "..", "docs"))

# (mirror entry, topic tag, why RU, why EN)
# "*" at the end of a why means: description from name/scan context, repo contents were not dissected.
ROWS = [
("11ly322_nextz5-fw","fw-container","Контейнер EXPEED 6 (Z5 C1.50): XOR-маски T1/T2/T3 универсальны для Z5/Z6/Z7II/Z50/Z6II/Z8; голый модуль принимается по CRC16, дайджест обходится; патчи 900 с/24 ч, битрейт 135 Мбит [EXT-CAM]","EXPEED 6 container (Z5 C1.50): XOR masks T1/T2/T3 universal for Z5/Z6/Z7II/Z50/Z6II/Z8; bare module accepted by CRC16 alone, digest bypassed; 900 s/24 h and 135 Mbps patches [EXT-CAM]"),
("11ly322_z5-fw-research","fw-container","Предшественник nextz5-fw (старое имя того же автора)","Predecessor of nextz5-fw (the author's older repo name)"),
("1219864497a-tech_A7R3A-Expanded-Menu-P5","sony-custom","Memory-injection: +7-я категория меню на a7R IIIA без записи во флеш","Memory injection: a 7th menu category on the a7R IIIA without flash writes"),
("19h_ida-uniphier-ipp","sdk","IDA-загрузчик/разбор IPP Uniphier — справочник по ISP-блокам соседнего линьяжа","IDA loader/analysis of Uniphier IPP — an ISP-block reference from a neighboring lineage"),
("23202_goprofw","gopro","GoPro fw-лаборатория: ispterm (RTOS-шелл из Linux), AMP-чертежи «возможности диктует RTOS»","GoPro firmware lab: ispterm (an RTOS shell from Linux), AMP blueprints — 'the RTOS dictates capabilities'"),
("3376135811-prog_A7R3-BionzX-cRAW-Research","sony-re","аудит readout/пропускной способности, 2.6K 12-бит внутренний cRAW — параллель нашей задачи потолков","readout/bandwidth audit, 2.6K 12-bit internal cRAW — parallel to our ceiling problems"),
("A2Sumie_NijiN","nikon-re","BORYOZA-конвертеры Sony E→Nikon Z: релизы прошивок конвертеров, Android ConvMan","BORYOZA Sony E→Nikon Z converters: converter firmware releases, Android ConvMan"),
("A2Sumie_NijiN.WaveletRawDec","raw-video","clean-room многопоточный C++17 декодер wavelet-камерных форматов (класс N-RAW/HE)","clean-room multi-threaded C++17 decoder for wavelet camera formats (N-RAW/HE class)"),
("A2Sumie_NijiN.converters","nikon-re","релизы + Android ConvMan к NijiN","releases + the Android ConvMan companion of NijiN"),
("ADCDS_gopro-root","gopro","root на GoPro через сервисную команду","root on GoPro via a service command"),
("AchooLuv_NikonLink","tools-host","Android-пульт Z-камер: live view, тап-фокус, интервалометр","Android remote for Z cameras: live view, tap-to-focus, intervalometer"),
("Ackermancxy_z8-negative-auto","nikon-mod-e7","плагин Fenestra (.wlm): инверсия негатива, 3D LUT 33×33×33, менеджер LUT — образец SDK-возможностей модуля","a Fenestra plugin (.wlm): negative inversion, a 33×33×33 3D LUT, a LUT manager — a sample of module SDK capabilities"),
("AleLosco_OpenEXPEED-Nikon-D90-Firmware-Research","nikon-re","D90 (ранний EXPEED): пакеты, A/B-образы, Ghidra-скрипты D90Record8Wait*, ~55% — форматы общие с нашими","D90 (early EXPEED): packages, A/B images, Ghidra scripts D90Record8Wait*, ~55% done — formats shared with ours"),
("Anasshlaibi_nikon-zr-opengate-lab","og-nikon","доказанный 3:2-конверт ZR 6064×4040 по реальным .R3D; формат TICO-RAW слайсов; open-gate 6K как карточный .wlm Fenestra [EXT-CAM]","the ZR 3:2 readout envelope 6064×4040 proven from real .R3D files; TICO-RAW slice format; 6K open gate as a Fenestra card module (.wlm) [EXT-CAM]"),
("Aristyo2006_z50-HighBitrate","nikon-mod","попытка high-bitrate на Z50 (контекст ранних сканов)*","a Z50 high-bitrate attempt (early-scan context)*"),
("DavidBuchanan314_--_ILCE-7M4-RE","sony-re","BootROM serial boot, fastboot payload RP2040, AES-XTS eMMC без подписей — ключи опубликованы","BootROM serial boot, RP2040 fastboot payload, unsigned AES-XTS eMMC — keys published"),
("DavidBuchanan314_--_Sony-ILCE-7M4-Linux","sony-re","GPL-ядро BIONZ XR 4.9 arm64 (udif/mach-cxd900xx) — сравнение драйверной базы","the GPL BIONZ XR 4.9 arm64 kernel (udif/mach-cxd900xx) — driver-base comparison"),
("Djoulzy_PentaxK1mark2","pentax-ricoh","исследование прошивки Pentax K-1 II (SOFTUNE REALOS)","Pentax K-1 II firmware research (SOFTUNE REALOS)"),
("Erlla_--_sony-a7m4-custom-firmware","sony-custom","эталон кастом-прошивки: пересборка+переподпись, установка штатным апдейтером с SD; фильтры/звуки/LUT","the reference custom firmware: rebuild+re-sign, install via the stock updater from SD; filters/sounds/LUTs"),
("FenchylFeng_z7-qemu","qemu","форк z7-qemu, через который wonder-lantern-z7 строит QEMU-интеграцию","the z7-qemu fork that wonder-lantern-z7 builds its QEMU integration on"),
("Findefor_Z6ModKit","nikon-mod","офлайн-исследование Z6 II C1.70: video pipeline, service protocol, периферия, recovery evidence","offline Z6 II C1.70 research: video pipeline, service protocol, peripherals, recovery evidence"),
("Fly-beep-256_z62_qemu","qemu","эмулятор Z6 II (неполный клон)","a Z6 II emulator (incomplete clone)"),
("FreexFox_project-arcoiris","nikon-re","кастомная прошивка D300s v1.02 с ручным live view — образец патчей до-EXPEED эпохи","D300s v1.02 custom firmware with manual live view — a sample of pre-EXPEED-era patches"),
("GITHUB-HASSELBLAD-SJCAM-2026-11-22-RU.md","scan-doc","наш свод скана «hasselblad/sjcam» от 22.11 (исторический)","our 'hasselblad/sjcam' scan summary of 11-22 (historical)"),
("GITHUB-M10V-ARMV7-2026-11-22-RU.md","scan-doc","наш свод скана «milbeaut/armv7» от 22.11 (исторический)","our 'milbeaut/armv7' scan summary of 11-22 (historical)"),
("GITHUB-NIKON-2026-11-15-RU.md","scan-doc","первый свод скана «nikon» от 15.11 (копия также в docs/snapshot-2026-11/)","the first 'nikon' scan summary of 11-15 (also copied into docs/snapshot-2026-11/)"),
("GITHUB-NIKON-2026-11-20-RU.md","scan-doc","второй свод скана «nikon» от 20.11 (копия также в docs/snapshot-2026-11/)","the second 'nikon' scan summary of 11-20 (also copied into docs/snapshot-2026-11/)"),
("GoPro-Research","gopro","GP1 = SC2000A (тот же класс кремния): DTS, RTOS-задачи, утилиты","GP1 = SC2000A (our silicon class): DTS, RTOS tasks, utilities"),
("He0xD4C0_Nikon_Z5_2-firmware-research","nikon-mod","исследование прошивки Z5 II (неполный клон)*","Z5 II firmware research (incomplete clone)*"),
("Hearts-Ace_--_sony-a7r5-custom-firmware","sony-custom","порт кастом-прошивки Erlla на другой корпус (A7M4→A7RM5): методика портирования","porting Erlla's custom firmware to a different body (A7M4→A7RM5): the porting methodology"),
("Issue421_leica-m10-toolkit","leica","тулкит прошивки Leica M10*","Leica M10 firmware toolkit*"),
("Itinerary200_a7m4-lut","sony-lut","конвертер .cube → camera-look v2 JSON (формат LUT-банков A7 IV)",".cube → camera-look v2 JSON converter (the A7 IV LUT-bank format)"),
("JKWTCN_z7ii-extensions","nikon-mod","Z7II (наш EXPEED 6): 28+ функций — RAW12 ZRV + CinemaDNG, pixel shift 4/8/16/32 с IBIS-калибровкой, bird AF, FTP [EXT-CAM]","Z7II (our EXPEED 6): 28+ features — RAW12 ZRV + CinemaDNG, pixel shift 4/8/16/32 with IBIS calibration, bird AF, FTP [EXT-CAM]"),
("Jimmy6Smiles_--_Hasselblad-X2DII-400MP-Source","hasselblad","исходники/исследование X2DII 400MP*","X2DII 400MP source/research*"),
("Jimmy6Smiles_--_Hasselblad-X2DII-Extensions","hasselblad","расширения X2DII*","X2DII extensions*"),
("Jimmy6Smiles_--_Sony-Alpha-Research","sony-re","α1 II fw 4.00: цепочка нативного кода MSC→Jiritsu→ld.so.preload→SD","α1 II fw 4.00: a native-code chain MSC→Jiritsu→ld.so.preload→SD"),
("Kagander_a6000-Mods","sony-custom","онкамерный установщик модов-меню (a6000, родственный ARMv7-корпус)","an on-camera mods-menu installer (a6000, a related ARMv7 body)"),
("Konamill-bot_--_x2d-cim-notes","hasselblad","заметки CIM X2D (cam interface module)*","X2D CIM (camera interface module) notes*"),
("KonradIT_gopro-firmware-archive","gopro","архив прошивок GoPro","an archive of GoPro firmware"),
("LORDHanashiro_nikon-z7ii-research","nikon-mod","исследование Z7II*","Z7II research*"),
("Lincan19540_--_fx30-firmware-research","sony-re","полная service-цепочка FX30 с исполняемым кодом","the full FX30 service chain with executable code"),
("Lost-week-1025_CXD90057-CST","sony-re","контейнер/шифрование/целостность fw BIONZ XR + офлайн-верификатор","BIONZ XR firmware container/crypto/integrity + an offline verifier"),
("LuisVergara-kun_d3500-expeed4-research","nikon-re","RE-исследование D3500 (EXPEED 4): доки + evidence, без распространения прошивки","D3500 (EXPEED 4) reverse-engineering research: docs + evidence, no firmware distributed"),
("LuoStickmin_D750-QEMU","qemu","D750: QEMU-валидация boot-chain (M0), дамп LCD, битрейт 1080p 64/60","D750: a QEMU boot-chain validation prototype (M0), LCD dumps, 1080p 64/60 bitrate"),
("LuoStickmin_D780-QEMU","qemu","D780 = EXPEED 6: boot-chain прототип QEMU 11.1 (overlay machine)","D780 = EXPEED 6: a QEMU 11.1 boot-chain prototype (overlay machine)"),
("LuoStickmin_D850-QEMU","qemu","D850 (EXPEED 5): boot-chain валидация в QEMU","D850 (EXPEED 5): a QEMU boot-chain validation prototype"),
("LuoStickmin_E4_HQ_VID","nikon-re","EXPEED 4: multi-model патчер HQ-битрейта и подписей меню","EXPEED 4: a multi-model HQ-bitrate and menu-label patcher"),
("LuoStickmin_FAILED_RESEARCHING","nikon-re","честный «отрицательный» репо-журнал неудавшихся исследований","an honest 'negative-results' journal of failed research"),
("LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool","nikon-re","распаковка/анализ EXPEED 4/5 (D750, D810…), K8-ключи 5 моделей","EXPEED 4/5 unpacking/analysis (D750, D810…), K8 keys for 5 models"),
("LuoStickmin_nikon-d200-to-e3-evidence","nikon-re","evidence D200→E3 (эволюция EXPEED)*","D200→E3 evidence (EXPEED evolution)*"),
("LuoStickmin_nikon-l-data","fw-container","контейнер «L firmware» (Distortion Control Data): CRC16+XOR","the 'L firmware' container (Distortion Control Data): CRC16+XOR"),
("MJ-best_np3-lab","menu-lut","неофициальный Mac-приложение для Nikon Z Flexible Color (.NP3) с SD","an unofficial Mac app for Nikon Z Flexible Color (.NP3) recipes via SD"),
("Maiengelei_Nikon_Pixel_Merge","tools-host","host-side утилита pixel merge (тетеринг)*","a host-side pixel-merge utility (tethering)*"),
("Maiengelei_Nikon_USB_Export","tools-host","host-side экспорт по USB (тетеринг)*","a host-side USB export utility (tethering)*"),
("Meghnus_oly-truepic-harness","olympus","харнес TruePic (Olympus)*","an Olympus TruePic harness*"),
("Narrowcat_FReLIT-CMOS","live-access","D5100: 1.7-КБ RAM-инъекция по USB перехватывает шину сенсора → still 14 бит из Live View [EXT-CAM]","D5100: a 1.7-KB USB RAM injection intercepts the sensor bus → 14-bit still data from Live View [EXT-CAM]"),
("Nielk74_ricoh-gr3-doom","pentax-ricoh","DOOM на GR III — доказательство «можно ли вообще» для Milbeaut+Linux","DOOM on the GR III — a 'is it possible at all' proof for Milbeaut+Linux"),
("NikonUnlock","nikon-mod","summershrimp: разблокировка HDMI RAW на Z6/Z7/Z6II/Z7II — единственный проект по HDMI-тракту нашего чипа","summershrimp: HDMI RAW unlock for Z6/Z7/Z6II/Z7II — the only HDMI-pipeline project on our chip"),
("Ninals-GitHub_TRON","tkernel","зеркало TRON-материалов*","a TRON materials mirror*"),
("Origami-Forever_nikon-z50-3x3-grid","nikon-mod","data-only патч сетки ровно Z50 C2.60: счётчики 0x106627C2–0x1066280E + CRC; размер модуля = наш eg1630 [EXT-CAM]","a data-only grid patch for exactly the Z50 C2.60: counters 0x106627C2–0x1066280E + CRC; module size equals our eg1630 [EXT-CAM]"),
("PIPA12344_Fenestra-Z8-C311-source","nikon-mod-e7","публичные исходники порта Fenestra Z8 C3.11: SDK, модули, сборка","public sources of the Fenestra Z8 C3.11 port: SDK, modules, build tools"),
("PIPA12344_NikonFirmwarePatch-04.18","nikon-mod-e7","форк NikonFirmwarePatch до 04.23: Log3G10/RWG, S-Log3 + View Assist (железо 04.11), WAV с карты","a NikonFirmwarePatch fork up to 04.23: Log3G10/RWG, S-Log3 + View Assist (hardware-proven 11-04), WAV from card"),
("PIPA12344_z8-card-wav","nikon-mod-e7","карточный WAV-звук затвора на Z8 (сателлит)","card-loaded WAV shutter sound on the Z8 (satellite repo)"),
("PIPA12344_z8-full-pool-shutter-sound","nikon-mod-e7","«полный пул» звук затвора Z8 (сателлит)","the Z8 'full pool' shutter sound (satellite repo)"),
("PacoZhou1_--_Open-Hasselblad","hasselblad","открытое исследование Hasselblad*","open Hasselblad research*"),
("Penth4x_k10d-firmware-c","pentax-ricoh","прошивка K10D (старая Pentax платформа)*","K10D firmware (an older Pentax platform)*"),
("Pinksert_D200-firmware-analysis","nikon-re","анализ прошивки D200*","D200 firmware analysis*"),
("Pinksert_D300-emulator-analysis","nikon-re","функциональная эмуляция main-CPU D300 (Fujitsu FR, B-секция): дисплей…","function-level emulation of the D300 main CPU (Fujitsu FR, B-section)"),
("Pinksert_D300-firmware-analysis","nikon-re","анализ прошивки D300*","D300 firmware analysis*"),
("Pinksert_D90-firmware-analysis","nikon-re","анализ прошивки D90*","D90 firmware analysis*"),
("Plena258_Plena258-NIKON-Z6-BIN-restore","fw-container","[EXT-CAM] ремонт чужого мода Z6 диффом по «реестру»; найдена таблица сервисов экспозиции/Tv (109→119)","[EXT-CAM] repairing a broken third-party Z6 mod by registry diff; found the exposure/Tv service table (109→119)"),
("PrintStructor_--_sony-cxd90014-swd-recovery","sony-re","неразрушающий SWD debug/восстановление boot-loop на CXD90014","non-destructive SWD debug/boot-loop recovery on CXD90014"),
("PuzzleFF_nikon-z-region-unlock","nikon-mod","регион-разблокировка Z (контекст скана)*","a Z-series region unlock (scan context)*"),
("PuzzleFF_zfc-patchkit","nikon-mod","Zfc: camera-verified патчи, воспроизводимые от официального пакета (v2.0)","Zfc: camera-verified patches reproducible from the official package (v2.0)"),
("PuzzleFF_zfc-shutter-converter","nikon-mod-e7","браузерный WAV→8 кГц/16 бит PCM с записью на SD (к zfc-patchkit)","a browser WAV→8 kHz/16-bit PCM converter with SD write (for zfc-patchkit)"),
("RafalB82_sony-a6000-re","sony-re","«почему a6000 не умеет 4K»: DFE CXD90027 владеет readout, кодек CXD4236 отдельный","'why the a6000 cannot do 4K': the DFE CXD90027 owns readout, the CXD4236 codec is a separate chip"),
("RdWing_Fenestra","nikon-mod-e7","порт Fenestra (Z8/Z9/Zf/Z6III школа) от RdWing","RdWing's Fenestra port (the Z8/Z9/Zf/Z6III school)"),
("RdWing_nikon-lut-to-np3","menu-lut","конвертер LUT → NP3 (дубль YCX81)","a LUT→NP3 converter (a YCX81 duplicate)"),
("RdWing_z63patch","nikon-mod-e7","патчи Z6III (EXPEED 7): скрытые строки меню размера кадра","Z6III patches (EXPEED 7): hidden frame-size menu rows"),
("RebornTGW_--_Sony-Open-Gate-Lab","og-sony","статическая карта сенсор+энкодер таблиц 3840×2560 (a6700) + задокументированные тупики PTP","a static map of the a6700 sensor+encoder tables for 3840×2560 + documented PTP dead ends"),
("Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit","hasselblad","тулкит прошивки X1D-50c*","X1D-50c firmware toolkit*"),
("South-Bridge_z8-custom-shutter-sound","nikon-mod-e7","свой звук затвора Z8 (upstream, найден через PIPA12344)","custom Z8 shutter sound (an upstream found via PIPA12344)"),
("South-Bridge_z8-single-point-subject-detection","nikon-mod-e7","Z8: детекция субъекта в Single-point AF + приём «дыра в блоке настроек = persistent-хранилище»","Z8: subject detection in Single-point AF + the 'settings-block gap as persistent storage' trick"),
("Thresher1861_NikonAIControl","tools-host","Android-OTG пульт + monitor (тетеринг)*","an Android-OTG remote + monitor (tethering)*"),
("WeiCheng97_--_Hasselblad-X2d-series-5g-unlock","hasselblad","5G-разблокировка X2D*","an X2D-series 5G unlock*"),
("WonderLantern_Fenestra","nikon-mod-e7","Fenestra-семейство WonderLantern (Z8/Z9/Zf моды)","the WonderLantern Fenestra family (Z8/Z9/Zf mods)"),
("WonderLantern_WonderLantern-z6","nikon-mod","Z6: звук затвора, сетки (бинарники/оверлеи)","Z6: shutter sound, grids (binaries/overlays)"),
("WonderLantern_nikon-fw-key-tool","fw-container","расшифровка прошивок Z5…Z50/Zfc — наши XOR-ключи совпали с универсальными","firmware decryption for Z5…Z50/Zfc — our XOR keys match the universal ones"),
("WonderLantern_wonder-lantern-z30","nikon-mod","Z30 C1.20 (тот же чип): битрейт до 400М, slow-mo, маски, зебра, module-host — ближайший донор (★342)","Z30 C1.20 (our chip): bitrate to 400M, slow-mo, aspect masks, zebras, module-host — the closest donor (342★)"),
("WonderLantern_wonder-lantern-z7","nikon-mod","Z7 C3.80 сид-лоад: EG161080 в MAIN + Z7APP.BIN на карте + фолбэк — самая безопасная схема доставки","Z7 C3.80 seed-load: EG161080 in MAIN + Z7APP.BIN on card + stock fallback — the safest delivery scheme"),
("WonderLantern_z30-qemu","qemu","эмулятор Z30 (тот же EXPEED 6): RAW→ISP→экран; nikon-z30-gpu.h (SMAPH-F) используется нашим эмулятором","the Z30 emulator (our EXPEED 6): RAW→ISP→screen; nikon-z30-gpu.h (SMAPH-F) is reused by our emulator"),
("WonderLantern_z30-sapp","sapp","bare-metal SAPP.BIN для Z30 (наш чип): LCD из NOR BootLoader, Unicorn-тесты всего образа; код отозван, осталась методология","bare-metal SAPP.BIN for the Z30 (our chip): LCD from the NOR BootLoader, Unicorn tests of the whole image; code withdrawn, methodology remains"),
("WonderLantern_z5-sapp-rescue","sapp","[EXT-CAM] спасение кирпича Z5 через карточный SAPP*.BIN (без подписи); «3 кнопки ДО батареи»; SAPP_DATA_IO","[EXT-CAM] Z5 brick rescue via the card-path SAPP*.BIN (unsigned); '3 buttons BEFORE battery'; SAPP_DATA_IO"),
("WonderLantern_z63-qemu","qemu","новая машина Z6III: 57 патчей QEMU 10.2.4, MCU STM32F4, байонет-synth, TCG-плагины","the new Z6III machine: 57 QEMU 10.2.4 patches, an STM32F4 body MCU, lens synth, TCG plugins"),
("WonderLantern_z7-qemu","qemu","эмулятор Z7 C3.80","the Z7 C3.80 emulator"),
("WonderLantern_z8-qemu","qemu","эмулятор Z8","the Z8 emulator"),
("WonderLantern_z9-qemu","qemu","эмулятор Z9 (EXPEED 7 базовая машина)","the Z9 emulator (the base EXPEED 7 machine)"),
("WonderLantern_zr-qemu","qemu","ZR: запись 4K HEVC Main10 и 6K R3D NE внутри эмулятора; квалификация записи","ZR: 4K HEVC Main10 and 6K R3D NE recorded inside the emulator; recording qualification"),
("XCQi_Nikon-1-custom-firmware","nikon-re","Nikon 1 J5: MF-лупы, интервал 1 с, разблок пунктов — маленькая EXPEED-платформа","Nikon 1 J5: MF peaking, 1 s interval, item unlocks — a small EXPEED platform"),
("XinmiaoZhao_NikonFirmwarePatch","nikon-mod-e7","[EXT-CAM] Z8 C3.11 (★637): 3:2 open-gate N-RAW, de-squeeze, ProRes/H.265, N-Log, pre-capture, pixel shift","[EXT-CAM] Z8 C3.11 (637★): 3:2 open-gate N-RAW, desqueeze, ProRes/H.265, N-Log, pre-capture, pixel shift"),
("YCX81_fenestra-z8","nikon-mod-e7","эмуляция-only порт Fenestra Z8 C3.11 (CC BY-NC-SA)","an emulation-only Fenestra Z8 C3.11 port (CC BY-NC-SA)"),
("YCX81_lut-to-np3","menu-lut","офлайн .cube → Nikon Flexible Color (.NP3) конвертер","an offline .cube → Nikon Flexible Color (.NP3) converter"),
("YCX81_z8-qemu","qemu","эмулятор Z8 C3.11 с нативными меню и симулированным RAW live view","the Z8 C3.11 emulator with native menus and simulated RAW live view"),
("aa2246740_projectricoh","pentax-ricoh","проект Ricoh (контекст)*","a Ricoh project (context)*"),
("abaeyens_qemu-expeed","qemu","Z6II, двойной EXPEED 6; модель H.264-кодера на нашем адресе 0x24070000 — основа виртуального рекордера","Z6II with dual EXPEED 6; an H.264 encoder model at our address 0x24070000 — the basis of our virtual recorder"),
("adasngle_testmywatch","sdk","заголовки iAnywhere Blue SDK 2.1.1 (BT-стек, как в ARM926 камеры; Confidential — только константы)","iAnywhere Blue SDK 2.1.1 headers (the BT stack like the camera's ARM926; Confidential — constants only)"),
("ahonn_GRKit","pentax-ricoh","нативный код с SD на GR: live preview/оверлеи — образец рисования на экране без правки прошивки","native code from SD on the GR: live preview/overlays — a sample of on-screen drawing without firmware edits"),
("aiaadikari-glitch_coolpix-p600-re","coolpix","COOLPIX P600 (Zoran COACH): XOR T1^T2^T3 с бутстрапом из паддинга; посмертный разбор кирпича; RAW unlock","COOLPIX P600 (Zoran COACH): XOR T1^T2^T3 bootstrapped from image padding; a brick post-mortem; RAW unlock"),
("alexhude_LeicaHacks","leica","LeicaHacks — инструменты M-серий*","LeicaHacks — tools for the M series*"),
("alperkaganavci_nikon-raw-playback","raw-video","clean-room TICO RAW декодер N-RAW (.R3D/.NEV) для FFmpeg — формат Nikon raw-video в открытом виде","a clean-room TICO RAW decoder for N-RAW (.R3D/.NEV) for FFmpeg — the Nikon raw-video format in the open"),
("andreasmalataras_D700-Manual-focus-Trap","nikon-re","trap focus D700: суб-CPU Renesas H8SX, реверс логики спуска; «A=кнопки/B=меню» раскладка","D700 trap focus: a Renesas H8SX sub-CPU, reversed release logic; the 'A=buttons/B=menus' layout"),
("arcanelantern_a1ii-open-gate-test","og-sony","A1 II: урок «прямой подход не работает» + альтернативный метод 3x3","A1 II: the 'direct approach cannot work' lesson + the alternative 3x3 method"),
("arcanelantern_a6700-open-gate-test","og-sony","APS-C 6192×4128 ≈ наш сенсор: contrib-порт, правила окон (start row mod 4, PDAF-чётность)","APS-C 6192×4128 ≈ our sensor: a contrib port, window rules (start row mod 4, PDAF parity)"),
("arcanelantern_a7iii-open-gate-test","og-sony","старый BIONZ X: фронтенд-регистровая бисекция — методологически наш peek/poke-мир","old BIONZ X: frontend-register bisection — methodologically our peek/poke world"),
("arcanelantern_a7iv-open-gate-test","og-sony","базовый кит (★167): designs/*.json, 5.7K@300Мбит I/P-only, 6.9K сквиз, HEVC 2-инструкцией, nrsoff","the base kit (167★): designs/*.json, 5.7K@300Mbps I/P-only, 6.9K squeeze, 2-instruction HEVC, nrsoff"),
("arcanelantern_a7s-open-gate-test","og-sony","A7S I (2014): патч из 2 байт кода → 3:2 — эталон минимального пути","A7S I (2014): a 2-byte code patch → 3:2 — the reference minimal path"),
("arcanelantern_a7siii-open-gate-test","og-sony","лимит кратности 32 скейлер-юнита (4240→4224), 4224×2816 pixel-perfect","the scaler-unit multiple-of-32 limit (4240→4224), 4224×2816 pixel-perfect"),
("arcanelantern_fx2-open-gate-test","og-sony","самый полный пайплайн: PAL 3840×2560@25p + до 6528×4288, HEVC25, Де-сквиз меню, PORT_NOTES 46 КБ, AGENTS.md","the most complete pipeline: PAL 3840×2560@25p + up to 6528×4288, HEVC25, desqueeze menu, 46 KB PORT_NOTES, AGENTS.md"),
("arcanelantern_fx30-open-gate-test","og-sony","APS-C видео: 5.7K state, cardspeed_apply (отключение V90-гейта), урок v1→v2","APS-C video: the 5.7K state, cardspeed_apply (the V90 gate off), the v1→v2 lesson"),
("arcanelantern_zve1-open-gate-test","og-sony","hevc25, burst80 (разгон RAW-серии), 4224×2816 pixel-perfect","hevc25, burst80 (burst speedup), 4224×2816 pixel-perfect"),
("bionz-x-research","sony-re","a6400: QEMU+Unicorn платформа; Mod Loader v2 (вкладка «Mods»), LogC3, RAM-инъекция в im.elf","a6400: a QEMU+Unicorn platform; Mod Loader v2 (a 'Mods' tab), LogC3, RAM injection into im.elf"),
("blueicx_NikoZ8S","nikon-mod-e7","NikoZ8S (контекст скана)*","NikoZ8S (scan context)*"),
("caioluders_gr3x-lain-edition","pentax-ricoh","мод GR IIIx «lain edition»*","a GR IIIx 'lain edition' mod*"),
("charlatanshost_fp-codec-lab","sigma","кодек-лаборатория Sigma fp","a Sigma fp codec lab"),
("chen001-design_nikon-z50-downloads","nikon-mod","страница загрузок для Z50 (контекст)*","a Z50 downloads page (context)*"),
("cokeenet_zve10-qemu","sony-re","QEMU ZV-E10 со стоковой fw; спасён реальный кирпич однобайтовой правкой ld.so.preload","a ZV-E10 QEMU with stock fw; a real brick rescued by a one-byte ld.so.preload edit"),
("cqkking_ricoh-gr4-4k-mod","pentax-ricoh","4K-мод GR IV (родня наших потолков)","a GR IV 4K mod (a relative of our ceiling problems)"),
("cqkking_ricoh-gr4-ai-af-mod","pentax-ricoh","AI-AF мод GR IV*","a GR IV AI-AF mod*"),
("cqkking_ricoh-gr4-hlg-mod","pentax-ricoh","HLG-мод GR IV*","a GR IV HLG mod*"),
("cskx097986_nikon-d5300-firmware-patch","nikon-re","D5300: выбор сжатия NEF + «Bypass RAW corrections» (star-eater off, пол 600→372); docs/pipeline.md — разбор RAW-пайплайна","D5300: NEF compression choice + 'Bypass RAW corrections' (star-eater off, band 600→372); docs/pipeline.md dissects the RAW pipeline"),
("daqwankoenig_nikon-coolpix-research","coolpix","переименование/расширение p510-research: методология «цели-на-каждую-модель»","the renamed/expanded p510-research: a 'goals per model' methodology"),
("daqwankoenig_nikon-p510-research","coolpix","исследование COOLPIX P510 (предшественник coolpix-research)","COOLPIX P510 research (the predecessor of coolpix-research)"),
("derrickyau9_--_Hasselblad-X2DII-ADB-Enable","hasselblad","включение ADB на X2DII*","enabling ADB on the X2DII*"),
("duart38_--_Hazel-firmware","hasselblad","прошивка платформы «Hazel» (Hasselblad)*","the 'Hazel' platform firmware (Hasselblad)*"),
("dwc3-reference-fragments","ref-fragments","наши фрагменты документации DWC3 (USB) для справки","our DWC3 (USB) documentation fragments for reference"),
("ea_bosch_headunit_root","sdk","root головного устройства Bosch на Milbeaut — бытовой пример того же чипа","root of a Bosch head unit on Milbeaut — a consumer example of the same chip"),
("ephowe_nikon-z8-halfpress-raw-precapture","nikon-mod-e7","half-press RAW pre-capture на Z8 (контекст)*","half-press RAW pre-capture on the Z8 (context)*"),
("fishcu_oly_fw_analysis","olympus","анализ прошивки Olympus (контекст)*","Olympus firmware analysis (context)*"),
("flatpanda_om-emu","olympus","эмулятор OM-системы (контекст)*","an OM System emulator (context)*"),
("fujihack_fujihack","fuji","Fujifilm (★483): USB read/write/exec, заголовки RTOS API, POSIX/graphics-слои — техники RTOS-хуков","Fujifilm (483★): USB read/write/exec, RTOS API headers, POSIX/graphics layers — RTOS-hook techniques"),
("gasdevmco_leica-m8-firmware","leica","прошивка Leica M8*","Leica M8 firmware*"),
("gerard662_nikon-picture-control-matcher","menu-lut","сопоставление Picture Control (host-side)","a Picture Control matcher (host-side)"),
("gh-search-2026-11-20","scan-doc","наш сервисный дамп выдачи поиска от 20.11","our service dump of the 11-20 search results"),
("gopro_OpenGoPro","gopro","официальный Open GoPro (протокол, не прошивка)","the official Open GoPro (protocol, not firmware)"),
("gr3x-fw-hack","pentax-ricoh","fw-хак GR IIIx (Linux-сторона)","a GR IIIx firmware hack (the Linux side)"),
("gueipul_--_sigma-fp-l-opengate-cinemod","sigma","[EXT-CAM] open gate на Milbeaut-камере (Sigma fp L): 1:1/4:3/6:5 + 48/50p — ближайший по кремнию прецедент","[EXT-CAM] open gate on a Milbeaut camera (Sigma fp L): 1:1/4:3/6:5 + 48/50p — the closest-by-silicon precedent"),
("haotiandi1011-lgtm_1dlut-z30-filters","menu-lut","1D-LUT фильтры на Z30 (двусторонняя запись с ПК/камеры)","1D-LUT filters on the Z30 (dual-side write from PC/camera)"),
("huwanduf_P7000-SCN-Firmware","coolpix","SCN-прошивка COOLPIX P7000 (до-EXPEED эпоха)*","a COOLPIX P7000 SCN firmware (pre-EXPEED era)*"),
("hypoxic_GP2-linux-4.19.124","gopro","официальное GPL-ядро GP2 (4.19): драйверы Socionext — GPIO/CLKSTOP/EXIU раскладки ровно наших видов","the official GP2 GPL kernel (4.19): Socionext drivers — GPIO/CLKSTOP/EXIU layouts of exactly our kinds"),
("hypoxic_gopro-HERO7","gopro","HERO7 (GP1): DTB Linux-стороны без узлов дисплея (им владеет RTOS); список задач T-Kernel","HERO7 (GP1): the Linux-side DTB without display nodes (the RTOS owns them); the T-Kernel task list"),
("hypoxic_m16c-interface","gopro","UART-программатор M16C (сопроцессор GoPro)","an M16C UART programmer (the GoPro coprocessor)"),
("i-am-shodan_PHDK","pentax-ricoh","PHDK (Pentax dev kit?) (контекст)*","PHDK (Pentax dev kit?) (context)*"),
("i-am-shodan_PentaxFirmwareTool","pentax-ricoh","инструмент прошивок Pentax (контекст)*","a Pentax firmware tool (context)*"),
("iampaulc_open-camera-firmware","nikon-re","мульти-брендовый RE-тулкит (126 моделей): 23 Nikon DSLR nkpack CFW-FULL; per-model компаньоны не качаем","a multi-brand RE toolkit (126 models): 23 Nikon DSLR nkpack CFW-FULL; per-model companions are not cloned"),
("iant4093_TruongStream","tools-host","universal webcam утилита (тетеринг)","a universal webcam utility (tethering)"),
("icxnc1_nikon-z8-rust-builder","nikon-mod-e7","GUI-сборщик патчей Z8 на Rust с воспроизводимой верификацией","a Rust Z8 patch-builder GUI with reproducible verification"),
("idontknownihil_gr3-film-mods","pentax-ricoh","film-моды GR III*","GR III film mods*"),
("jeromykovatana_opengate-studio","og-sony","RAM-only open gate FX3/a7S III/ZV-E1: 3:2 MP4-заголовки + rtmd-гироскоп для Gyroflow","RAM-only open gate FX3/a7S III/ZV-E1: native 3:2 MP4 headers + the rtmd gyro track for Gyroflow"),
("jhihhe_Jhih-FilmLab","sigma","82 цвет-рецепта на Sigma fp (fpSup)","82 color recipes on the Sigma fp (fpSup)"),
("jpereiranet_nef-inject","tools-host","синтез Bayer-мозаики и инъекция RAW в NEF 14-bit — тестовые данные для нашего эмулятора","Bayer mosaic synthesis and RAW injection into 14-bit NEF — test data for our emulator"),
("jr4qpv_rtk_kernel","tkernel","T-Kernel 2.02 + T2EX на Raspberry Pi (Pi 2 = Cortex-A7) — живая плата той же школы","T-Kernel 2.02 + T2EX on the Raspberry Pi (Pi 2 = Cortex-A7) — a live board of the same school"),
("keowu_--_sjcam","misc","исследование прошивки SJCAM*","SJCAM firmware research*"),
("killsmm_m10v_multimedia_server","sdk","компаньон SDK SC2000: медиасервер Linux-стороны","a SC2000 SDK companion: the Linux-side media server"),
("killsmm_m10v_qt_host_controller","sdk","компаньон SDK SC2000: Qt-контроллер хоста","a SC2000 SDK companion: the Qt host controller"),
("knowXD_--_nex7-firmware-research","sony-re","RE-заметки NEX-7 (CXD4132) — генеалогия SoC Sony","NEX-7 (CXD4132) RE notes — Sony SoC genealogy"),
("koshiro_nikond750","nikon-re","исследование D750 (контекст)*","D750 research (context)*"),
("lachgil_sigma-fp-lab","sigma","лаборатория Sigma fp","a Sigma fp lab"),
("lemonadesaltbagel_GR4-DOOM","pentax-ricoh","DOOM на GR IV","DOOM on the GR IV"),
("lemonadesaltbagel_GR4-LUTSmith","pentax-ricoh","LUT-кузница GR IV","a GR IV LUT smith"),
("lemonadesaltbagel_GR4-MonoUnlock","pentax-ricoh","разблокировка Mono-профиля GR IV","a GR IV Mono-profile unlock"),
("lemonadesaltbagel_GR4-XPanUnlock","pentax-ricoh","XPanUnlock GR IV: смена окна считывания — родня open gate","GR IV XPanUnlock: a readout-window change — a relative of open gate"),
("leogenot_--_sony-a7m4-custom-firmware-open-gate","og-sony","open gate в пересобранной прошивке A7 IV: меню Open Gate, ~300 Мбит при «100M», I/P-only","open gate in a rebuilt A7 IV firmware: an Open Gate menu item, ~300 Mbps at '100M', I/P-only"),
("linux-mainline-analogs-8d7fe988","linux","14 файлов mainline как «словарь блоков»: exynos fimd, rockchip/imx PLL, ti clkctrl, dw-mipi-dsi…","14 mainline files as a 'block dictionary': exynos fimd, rockchip/imx PLL, ti clkctrl, dw-mipi-dsi…"),
("linux-mainline-milbeaut","linux","драйверы M10V из mainline: milbeaut-m10v.dtsi, clk/sdhci/hdmac/xdmac/usio/timer","M10V mainline drivers: milbeaut-m10v.dtsi, clk/sdhci/hdmac/xdmac/usio/timer"),
("lukaj99_ticoraw","raw-video","clean-room bit-exact Rust-декодер NEF HE/HE*","a clean-room bit-exact Rust decoder for HE/HE* NEF"),
("lukebaze_LeicaM8-mod","leica","мод Leica M8*","a Leica M8 mod*"),
("m10v_ca7_rtos","sdk","заводской SDK SC2000: SMP T-Kernel для CA7MPCore — наш справочник ядра (SYSCONF/T_CTSK/boot совпадают формат-в-формат)","the factory SC2000 SDK: SMP T-Kernel for CA7MPCore — our kernel reference (SYSCONF/T_CTSK/boot match format-for-format)"),
("m10v_mono","sdk","тот же SDK (linux-bsp/app; полный checkout в Windows невозможен из-за aux.c)","the same SDK (linux-bsp/app; a full Windows checkout is impossible due to aux.c)"),
("ma1co_OpenMemories-Docs","sony-re","каноническая база знаний Sony: таблица SoC (MB8AC102 = Milbeaut!), µITRON","the canonical Sony knowledge base: the SoC table (MB8AC102 = Milbeaut!), µITRON"),
("ma1co_Sony-PMCA-RE","sony-re","USB service-протокол Sony: backup-свойства, дампы, приложения — фундамент сцены","the Sony USB service protocol: backup properties, dumps, apps — the scene's foundation"),
("masterflai_pmca-re-reloaded","sony-re","активный Rust-форк PMCA-RE","an active Rust fork of PMCA-RE"),
("matheusbgodoi_--_sony-a6700-open-suite","og-sony","инженерный справочник BIONZ XR a6700: COW-RAM механики, 4-слойный read-only бэкап","an a6700 BIONZ XR engineering reference: COW-RAM mechanics, a 4-layer read-only backup"),
("matnetik_m11-firmware-notes","olympus","заметки прошивки M11 (контекст)*","M11 firmware notes (context)*"),
("missingno7_nevtoraw","raw-video","экстрактор кадров из Nikon NEV raw-видео","a frame extractor for Nikon NEV raw video"),
("mouseos_nikon-coolpix-b500-research","coolpix","B500: отладочная консоль `pc` (включает UVC!) и EnableTest.txt — заводские тест-режимы; лимиты=софт","B500: the `pc` debug console (enables UVC!) and EnableTest.txt — factory test modes; limits are software"),
("n3therlands_z7-qemu","qemu","Z7: QEMU overlay + браузерный контроллер + Bayer-сцена","Z7: a QEMU overlay + a browser controller + a Bayer scene"),
("new-Beginner_nikon-z62-qemu","qemu","эмулятор Z6 II (дубль имени)","a Z6 II emulator (duplicate naming)"),
("new-Beginner_z62-qemu","qemu","эмулятор Z6 II","a Z6 II emulator"),
("nightglasses_z7ii-qemu","qemu","эмулятор Z7II","a Z7II emulator"),
("nils-fl_RicohGR","pentax-ricoh","Ricoh GR (контекст)*","Ricoh GR (context)*"),
("nivag8899_olympus-em1m3-research","olympus","исследование OM-1 Mark III (контекст)*","OM-1 Mark III research (context)*"),
("noahengelking_nikon-d7500-firmware-notes","fw-container","D7500 (EXPEED 5): **те же 3 глобальные XOR-таблицы на 15 телах!**, дайджест SHA1(body‖K8), модуль в Unicorn","D7500 (EXPEED 5): **the same 3 global XOR tables across 15 bodies!**, the SHA1(body‖K8) digest, a module run in Unicorn"),
("novaglow577-arch_nikon-z9-0532","nikon-mod-e7","Z9 0532 (контекст скана)*","Z9 0532 (scan context)*"),
("nsud-dev_ghidra-mn103","tools-host","Ghidra-модуль MN103 — тулкит для разборки соседних платформ","a Ghidra MN103 processor module — tooling for dissecting neighboring platforms"),
("nsud-dev_olympus-firmware-notes","olympus","заметки прошивок Olympus (контекст)*","Olympus firmware notes (context)*"),
("ottokiksmaler_nx500_nx1_modding","misc","классика модов Samsung NX500/NX1 (DrDre-школа)","the classic Samsung NX500/NX1 modding reference"),
("overscanindustries_koma","misc","koma (контекст скана)*","koma (scan context)*"),
("papepopa_d7200fw","live-access","[EXT-CAM] D7200: HQ 64 Мбит/с, co64 >4 ГиБ, клипы 9 ч; **PTP-опкод 0x90D0 = RAM-peek 384 МиБ из живого стока**","[EXT-CAM] D7200: HQ 64 Mbps, co64 >4 GiB, 9-hour clips; **PTP opcode 0x90D0 = a 384 MiB RAM peek from the live stock camera**"),
("radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion","pentax-ricoh","разбор fw GR IV: память AMP, заводское меню, QEMU-подъём стокового ядра","GR IV firmware analysis: AMP memory, the factory menu, booting the stock kernel in QEMU"),
("ricoh-imaging_oss","pentax-ricoh","портал GPL Ricoh: ядра GR IIIx/GR IV/K-3 III (Stubby 1.00.1 + Linux 5.15 для GR IV — новее нашего m10v_mono)","the Ricoh GPL portal: GR IIIx/GR IV/K-3 III kernels (Stubby 1.00.1 + Linux 5.15 for GR IV — newer than our m10v_mono)"),
("rikardwallen_--_x1d-remote","hasselblad","пульт X1D*","an X1D remote*"),
("s3lemming_z9-firmware-patch","nikon-mod-e7","upstream патчей Z9 (найден через PIPA12344)","a Z9 patches upstream (found via PIPA12344)"),
("s3lemming_z9-qemu","qemu","эмулятор Z9 от s3lemming","the s3lemming Z9 emulator"),
("scanfsec_--_cim-diffs-public","hasselblad","публичные диффы CIM (X2D)*","public CIM diffs (X2D)*"),
("scanfsec_--_hasselblad-x-unleashed","hasselblad","Hasselblad X «unleashed»*","Hasselblad X 'unleashed'*"),
("sedirk_nikon-z-astro-firmware","nikon-mod","астро-прошивка Z-серии (Z6 Modified22): star-eater bypass, выдержки до 900 с — школа для EG1630","Z-series astro firmware (Z6 Modified22): star-eater bypass, shutter to 900 s — the school for our EG1630 work"),
("simeonpilgrim_nikon-firmware-tools","fw-container","классический декодер контейнера Nikon (DSLR-поколения)","the classic Nikon container decoder (DSLR generations)"),
("sony-zve10-gpl-2.02","sony-re","GPL-ядро ZV-E10 2.02 (Linux 3.0.27): mach-cxd900x0 с копирайтами FUJITSU/SOCIONEXT — доказательство родства","the ZV-E10 2.02 GPL kernel (Linux 3.0.27): mach-cxd900x0 with FUJITSU/SOCIONEXT copyrights — kinship proven"),
("soralis0912_--_sony-a7cii-open-gate-test","og-sony","WIP-кит A7C II (формат дизайна, офлайн-чекер)","a WIP A7C II kit (design format, offline checker)"),
("soralis0912_MB8AC031-CFW","sony-custom","кастом-fw на базе MB8AC031 — автор работает и по Nikon-линейке Milbeaut","custom firmware based on MB8AC031 — the author also works on the Nikon Milbeaut line"),
("sputier_raw-net","tools-host",".NET NEF-читалка (тетеринг-сателлит)","a .NET NEF reader (tethering satellite)"),
("stubby-1.60.1","sdk","загрузчик Socionext stubby для SC2000/GP1/M8M","the Socionext stubby bootloader for SC2000/GP1/M8M"),
("t2r05_fx30-senser-map","sony-re","карта Senser/Jiritsu команд FX30 + appFw product-flag патчи равной длины","the FX30 Senser/Jiritsu command map + equal-length appFw product-flag patches"),
("terraseraph_nikon-remote","tools-host","Windows USB-пульт с live view — что их PTP-конвейер умеет","a Windows USB remote with live view — what their PTP pipeline can do"),
("tkernel","tkernel","исходники T-Kernel (загрузка TRON Forum)","T-Kernel sources (the TRON Forum download)"),
("tokim25_nikon-z30-research","nikon-mod","Z30 (наш чип): отчёт о boot-loop — предупреждение о рисках","Z30 (our chip): a boot-loop report — a risk warning"),
("trolldbois_theta","pentax-ricoh","Ricoh Theta S: SOFTUNE REALOS/ARM — та же ОС, что в блоке ARM926 Z50","Ricoh Theta S: SOFTUNE REALOS/ARM — the same OS as in the Z50 ARM926 block"),
("tron-forum_mtk3_bsp","tkernel","T-Kernel 3.0 BSP (справочное ядро)","the T-Kernel 3.0 BSP (a reference kernel)"),
("tron-forum_mtk3_bsp2","tkernel","T-Kernel 3.0 BSP rev.2","the T-Kernel 3.0 BSP rev.2"),
("tron-forum_mtk3_ext_sec","tkernel","T-Kernel 3.0 Extension/Security спецификации","the T-Kernel 3.0 Extension/Security specifications"),
("tron-forum_mtk3bsp2_samples","tkernel","примеры T-Kernel 3.0 BSP2","T-Kernel 3.0 BSP2 samples"),
("tron-forum_mtkernel_3","tkernel","mtkernel 3 (µT-Kernel) исходники","mtkernel 3 (µT-Kernel) sources"),
("tron-forum_t2ex","tkernel","T2EX расширение исходники","T2EX extension sources"),
("tron-forum_tkernel_2","tkernel","T-Kernel 2.0 исходники (ближайшая открытая родня SMP T-Kernel 1.00.01 камеры)","T-Kernel 2.0 sources (the closest open relative of the camera's SMP T-Kernel 1.00.01)"),
("tylermcm_WonderLanternZ7","nikon-mod","старое имя tylermcm/nikon-z7-extensions","the old name of tylermcm/nikon-z7-extensions"),
("tylermcm_nikon-z7-extensions","nikon-mod","Z7: pixel shift 4/8/16 hardware-verified (IBIS ≤0.15 px), WAV-звук с карты, сетки","Z7: pixel shift 4/8/16 hardware-verified (IBIS ≤0.15 px), card WAV sound, grids"),
("uben001_fp-ELZone-FalseColor-toggle-legends","sigma","EL-Zone/False Color тогглы на Sigma fp","EL-Zone/False Color toggles on the Sigma fp"),
("waiw18_video-to-camera-mov","tools-host","конвертер «видео ПК → MOV, проигрываемый камерой» (Z5II проверено)","a 'PC video → camera-playable MOV' converter (verified on the Z5II)"),
("wjhrdy_fpl-modkit","sigma","modkit Sigma fp (Screen Flip и пр.)","a Sigma fp modkit (Screen Flip etc.)"),
("wonder-lantern-z30","nikon-mod","клон wonder-lantern-z30 под старым flat-именем","a clone of wonder-lantern-z30 under the old flat name"),
("wonder-lantern-z5","nikon-mod","клон wonder-lantern-z5 (Z5 C1.50: гистограмма, зебра, сетки, загрузчик модулей)","a clone of wonder-lantern-z5 (Z5 C1.50: histogram, zebras, grids, a module loader)"),
("wonder-lantern-z50-firmware","nikon-mod","ha1vk: **кастом-fw ровно Z50 C2.60** — звук затвора (+22 КБ хуки); единственный проект именно под Z50","ha1vk: **a custom firmware for exactly the Z50 C2.60** — shutter sound (+22 KB hooks); the only Z50-specific project"),
("xiaoqingfeng0526_z62-qemu-lab","qemu","лаборатория эмулятора Z6 II","a Z6 II emulator lab"),
("xioi_z6iifw_patch","nikon-mod","патч-фреймворк Z6 II","a Z6 II patch framework"),
("xtd1145_z6ii-fw-lab","nikon-mod","Z6 II fw lab: QEMU-скаффолд, веб-консоль, скрипты анализа (29 пакетов патчей)","Z6 II fw lab: a QEMU scaffold, a web console, analysis scripts (29 patch packages)"),
("xulfr_om-firmware-atlas","olympus","атлас прошивок OM (контекст)*","an OM firmware atlas (context)*"),
("xxxizum1kxxx_rev_k52s","misc","REV K52S (контекст скана)*","REV K52S (scan context)*"),
("xyl-g_Nikon-Pill","nikon-mod-e7","нативный GUI-сборщик патчей Z8 (SwiftUI + WinUI 3)","a native Z8 patch-builder GUI (SwiftUI + WinUI 3)"),
("youyli03_z5mod","nikon-mod","Z5 C1.50: загрузчик модулей с SD через MY MENU, замена звука затвора, RAM-лог","Z5 C1.50: an SD module loader via MY MENU, shutter sound replacement, RAM logging"),
("yunhyok_pentax-k3ii-firmware-analysis","pentax-ricoh","анализ прошивки K-3 II (контекст)*","K-3 II firmware analysis (context)*"),
("yunhyok_pentax-k3iii-firmware-analysis","pentax-ricoh","K-3 III: «verified Socionext UART source» — подтверждение UART Socionext","K-3 III: 'verified Socionext UART source' — Socionext UART confirmed"),
("yunhyok_pentax-q7-firmware-analysis","pentax-ricoh","анализ прошивки Q7 (контекст)*","Q7 firmware analysis (context)*"),
("z5-qemu","qemu","клон z5-qemu под плоским именем","a z5-qemu clone under the flat name"),
("z6-qemu-ref","qemu","референсный клон z6-qemu","a reference z6-qemu clone"),
("zhaoo_m10v","sdk","GR III (zhaoo/m10v): хуки-гайды с проверкой слов, трамплины, отладка — приёмы, перенесённые в наши сборщики","GR III (zhaoo/m10v): word-checked guide hooks, trampolines, debugging — techniques we transferred into our builders"),
("zve10-2026-11-22","sony-re","бандл ZV-E10-репо из скана 22.11 (тулкит dino2048, QEMU, языки и пр.)","the ZV-E10 repo bundle from the 11-22 scan (the dino2048 toolkit, QEMU, languages etc.)"),
("zynqmp-regs-trm-md-usb3-fragments","ref-fragments","наши фрагменты TRM Zynq UltraScale+ (USB3) для справки","our Zynq UltraScale+ TRM fragments (USB3) for reference"),
]

TAGS = [
("og-nikon","Open gate / видео-геометрия Nikon","Open gate / video geometry (Nikon)"),
("og-sony","Open gate (Sony)","Open gate (Sony)"),
("fw-container","Контейнер/криптография/пересборка прошивки","Firmware container / crypto / rebuild"),
("sapp","SAPP / спасение кирпича","SAPP / brick rescue"),
("qemu","Эмуляторы QEMU/Unicorn","Emulators (QEMU/Unicorn)"),
("raw-video","RAW-видео и raw-кодеки","RAW video and raw codecs"),
("live-access","Живой доступ (PTP/USB/инъекции)","Live access (PTP/USB/injections)"),
("nikon-mod","Nikon EXPEED 6 семейство (Z5/Z6/Z30/Zfc/Z50/Z6II/Z7II): моды","Nikon EXPEED 6 family (Z5/Z6/Z30/Zfc/Z50/Z6II/Z7II): mods"),
("nikon-mod-e7","Nikon EXPEED 7 (Z8/Z9/Zf/Z6III/ZR): доноры методологии","Nikon EXPEED 7 (Z8/Z9/Zf/Z6III/ZR): methodology donors"),
("nikon-re","Nikon RE (DSLR/старые платформы)","Nikon RE (DSLR/older platforms)"),
("coolpix","COOLPIX","COOLPIX"),
("sony-custom","Sony: кастом-прошивки с переподписью","Sony: custom firmware with re-signing"),
("sony-re","Sony: RE/рескью/эмуляция/база знаний","Sony: RE/rescue/emulation/knowledge base"),
("sony-lut","Sony: LUT/цвет","Sony: LUT/color"),
("sigma","Sigma fp (Milbeaut)","Sigma fp (Milbeaut)"),
("fuji","Fujifilm (RTOS)","Fujifilm (RTOS)"),
("pentax-ricoh","Pentax/Ricoh (Milbeaut/Linux/T-Kernel/REALOS)","Pentax/Ricoh (Milbeaut/Linux/T-Kernel/REALOS)"),
("gopro","GoPro GP1/GP2 (= SC2000 кремний)","GoPro GP1/GP2 (= SC2000 silicon)"),
("sdk","Socionext/Milbeaut SDK и загрузчики","Socionext/Milbeaut SDK and bootloaders"),
("tkernel","T-Kernel / TRON","T-Kernel / TRON"),
("linux","Linux mainline / справочные драйверы","Linux mainline / reference drivers"),
("menu-lut","Picture Control / NP3 / LUT-инструменты","Picture Control / NP3 / LUT tools"),
("tools-host","host-side утилиты (тетеринг, конвертеры)","host-side utilities (tethering, converters)"),
("hasselblad","Hasselblad","Hasselblad"),
("leica","Leica","Leica"),
("olympus","Olympus/OM System","Olympus/OM System"),
("misc","Смежные сцены","Adjacent scenes"),
("scan-doc","наш исторический скан-документ","our historical scan document"),
("ref-fragments","справочные фрагменты документации","reference documentation fragments"),
]

def build(lang):
    ru = lang == "ru"
    L = []
    if ru:
        L.append("# Указатель зеркала `mv10/sources` (247 позиций, срез 2026-12-03)")
        L.append("")
        L.append("[English version](sources-mirror-index.md)")
        L.append("")
        L.append("Единая таблица всех записей папки `Z:\\proshivka\\mv10\\sources`: ~240 git-клонов (`--depth 1`) + наши исторические скан-документы + справочные фрагменты. Теги — из [landscape-map.ru.md](landscape-map.ru.md).")
        L.append("")
        L.append("Метка достоверности в таблице: `[EXT-CAM]` — проверено авторами чужого проекта на железе (их слова).")
        L.append("")
        L.append("`*` = описание по имени/контексту скана; содержимое папки детально не разбиралось. Зеркало read-only; докачка — скриптами [github-round-2026-12-03/](github-round-2026-12-03/README.ru.md), методика — [methodology.ru.md](methodology.ru.md).")
        L.append("")
        L.append("## Легенда тегов")
        L.append("")
        L.append("| Тег | Тема |")
        L.append("|---|---|")
        for tag, tru, _ in TAGS:
            L.append(f"| `{tag}` | {tru} |")
        L.append("")
        L.append("## Таблица")
        L.append("")
        L.append("| Запись зеркала | Тег | Почему интересно |")
        L.append("|---|---|---|")
        for name, tag, tru, _ in ROWS:
            L.append(f"| `{name}` | `{tag}` | {tru} |")
        L.append("")
        L.append(f"*Всего: {len(ROWS)} записей. Генерируется скриптом [scripts/build_sources_index.py](../scripts/build_sources_index.py); после докачки зеркала — дополнить таблицу и перегенерировать.*")
    else:
        L.append("# The `mv10/sources` mirror index (247 entries, snapshot 2026-12-03)")
        L.append("")
        L.append("[Русская версия](sources-mirror-index.ru.md)")
        L.append("")
        L.append("A single table of every entry of the folder `Z:\\proshivka\\mv10\\sources`: ~240 git clones (`--depth 1`) + our historical scan documents + reference fragments. Topic tags follow [landscape-map.md](landscape-map.md).")
        L.append("")
        L.append("Evidence marker in the table: `[EXT-CAM]` — verified on hardware by the authors of the other project (their words).")
        L.append("")
        L.append("`*` = description derived from the name/scan context; the folder contents were not dissected in detail. The mirror is read-only; growth scripts live in [github-round-2026-12-03/](github-round-2026-12-03/README.md), methodology in [methodology.md](methodology.md).")
        L.append("")
        L.append("## Tag legend")
        L.append("")
        L.append("| Tag | Topic |")
        L.append("|---|---|")
        for tag, _, ten in TAGS:
            L.append(f"| `{tag}` | {ten} |")
        L.append("")
        L.append("## Table")
        L.append("")
        L.append("| Mirror entry | Tag | Why it is interesting |")
        L.append("|---|---|---|")
        for name, tag, _, ten in ROWS:
            L.append(f"| `{name}` | `{tag}` | {ten} |")
        L.append("")
        L.append(f"*Total: {len(ROWS)} entries. Generated by [scripts/build_sources_index.py](../scripts/build_sources_index.py); after growing the mirror, extend the table and re-run it.*")
    return "\n".join(L) + "\n"

def main():
    for lang, fname in (("ru", "sources-mirror-index.ru.md"), ("en", "sources-mirror-index.md")):
        path = os.path.join(DOCS, fname)
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(build(lang))
        print("WROTE", path)

if __name__ == "__main__":
    sys.exit(main())
