# ФИНАЛЬНЫЙ ОТЧЁТ A1: экосистема Socionext/Milbeaut — GitHub, веб, даташиты, GPL (для Nikon Z50 / EXPEED 6 / M10V)

Дата: 2026-11-24…25. Агент A1. Файл — финальный отчёт; хронология работы в [INTERIM-RU.md](INTERIM-RU.md). Промежуточная история и все «шаги» — в [`INTERIM-RU.md`](INTERIM-RU.md) (не удалялся).
Артефакты: `a1-github\` (web — 25 статей, api — JSON всех поисков, datasheets — 36 PDF, extracts — заголовки драйверов, notes, scripts), [`mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (было ~121 папка на старте — стало **191**), `a6-docs\lists\` (CDX и gap-отчёт; сами PDF — в `a1-github\datasheets\` по указанию координатора).

**Правила соблюдены**: ничего не удалено и не изменено вне `a1-github\`, `a6-docs\lists\` и новых папок [`mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md); `RdWing/z8-qemu` (= `WonderLantern_z8-qemu`) не клонировался; железо не трогалось; все тяжёлые операции — через `%USERPROFILE%\AppData\Local\Temp` (Z: медленный: git-чекаут ~1–2 файла/с, robocopy /MT:16 ~40 файлов/с).

---

## 1. Итоговая таблица находок (оценки — по содержимому; «новое» = не было в наших сводках до 24.11)

Категории: **Д**=дисплей/LCD, **AMP**=Linux+RTOS, **М**=медиа/кодек/open gate, **Э**=эмулятор, **RE**=инструменты/методы, **Мод**=моды прошивок, **ДС**=даташиты, **справ.** = справочно (USB решён, docs/45).

### 1.1 Уже имевшееся у нас, но с новой трактовкой (главные находки раунда)

| Источник (локальный путь) | Тип | Что нового | Польза для Z50 |
|---|---|---|---|
| `mv10\sources\m10v_mono\linux-bsp\linux-4.4.15` (Pentax K-3 III Mono GPL; копии заголовков — `a1-github\extracts\`) | GPL/AMP/Д | `drivers\video\fbdev\mlb_ipcu_fb.c` (3439 строк) = **Linux-fb поверх IPCU к T-Kernel RTOS** (регистры дисплея пишет RTOS); `socionext\{disp8m-fb,disp8m-dpi,fdb,f_hdmi_tx14}.c` — прямое программирование M-8M; `include\video\disp8m-fb.h` — полный список регистров MAIN/OUT/OSD0/OSD1; DT `sc2000.dtsi` (узлы `socionext,sni-gr`, dcore 0x28905000/0x28901000, gr 0x28906000/0x28907000) и `mb86s27.dtsi` (`socionext,jdsdisp2b` @0x200F0000 APB + 0x24000000 AHB, клоки lcdclk_gated/hifclk_gated/dispax/dispah/dispap, IRQ 76/77); `fs\ipcufs.c`-семейство | **Д 5, AMP 5**. Итог — [`a1-github\LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md): карта регистров 0x20140000–0x2014BFFF для Z50 (MAIN=0x20144000, OUT=0x20145000, OSD0=0x20146000, OSD1=0x20147000), порядок включения, диагностика (`FDOEN` принудительный цвет, `INTF/AXISTS` ошибки), IPCU-протокол «t_ipcu_command» |
| `mv10\sources\hypoxic_GP2-linux-4.19.124` | GPL/AMP | `fs\ipcufs.c` + `CONFIG_IPCU_FS=y` — SD-карта, которой владеет RTOS, видна Linux как файловая система; `Documentation\driver-api\clk-m10v.rst` ссылается на **SC2006A_LSI_Specification.pdf** (в сети отсутствует) | AMP 5 (готовый драйвер для Z50-Linux) |
| `a1-github\web\hypoxic_gp{1,2,3}_*.md` (архивы блогов) | веб/AMP | GP1: M0-супервизор (0x3FFE0000), boot.par/sdram.par, «ядро 3 настраивает общую память и выпускает остальные»; GP2: два UART (Linux+RTOS), JTAG, подписанные бут-цепочки, «супервизор сбрасывает GP2 без heartbeat»; GP3: **VeriSilicon VIPLite NPU + новый HEVC-энкодер + 8K**, ISP-конвейер SRO→B2B→B2R→HDR→LTM→R2Y→CNR, тонкие power-domain'ы | AMP 5, М 4 (понимание того, как вендор делит RTOS/Linux и медиа-конвейер) |
| `mv10\sources\GoPro-Research` | RE |_upd._ новых пушей нет (HEAD 42ac787 2026-10-15 актуален) | — |

### 1.2 Новые репозитории (скачаны в `mv10\sources\`, всего +70 папок)

**Nikon EXPEED 6 (наш класс чипа)**

| Репо → папка | Тип | Содержимое (проверено) | Польза |
|---|---|---|---|
| WonderLantern/z7-qemu → `WonderLantern_z7-qemu` | Э/Д | QEMU 10.2.4, Z7 C 3.80 (MAIN 33 052 088 Б @0x10020000), 2×A15, **функциональный конвейер Bayer→ISP→GPU(SMAPH-F/OpenVG)→LCD**, `nikon-z7-lab.c` — **модель области 0x20140000 с ролями и масками регистров** (+ секция 8 карты) | **Д 5, Э 5** |
| tylermcm/WonderLanternZ7 → `tylermcm_WonderLanternZ7` | Мод/Д | 60+ MD-отчётов: маски видимости виджетов (0x1064D610, 9 масок × 61), страницы DISP (property 0x2F15-18), дескриптор поверхности (LCD 720×480 / EVF 1280×960, адрес +0x24), **штатный PNG-рендер 0x10431738**, splash-патчи | **Д 5**, Мод 4 |
| WonderLantern/WonderLantern-z6 → `WonderLantern_WonderLantern-z6` | Мод | Z6 C 3.80: 3 фичи (звук затвора, удлинённый Bulb, свои сетки + кадрирование с маскированием) | Д 4, Мод 4 |
| youyli03/z5mod → `youyli03_z5mod` | Мод | Z5 C 1.50, **проверено на железе**: SD-модульный SDK (`Z5APP.BIN`, magic Z5MD), хост-хук в строке MY MENU id 0x410 (литерал 0x492224), **ABI svc#6 `ip=0x80<svc><argc>00`**, хук затвора 0xC18E648C+8 (коды 0x0303000x), правила для колбэков/задач | **Мод 5, RE 5** (ближайший к Z50 проверенный карточный SDK) |
| xioi/z6iifw_patch → `xioi_z6iifw_patch`; PuzzleFF/zfc-patchkit → `PuzzleFF_zfc-patchkit`; PuzzleFF/nikon-z-region-unlock; nightglasses/z7ii-qemu → `nightglasses_z7ii-qemu`; new-Beginner/nikon-z62-qemu; Fly-beep-256/z62_qemu | Мод/Э | Z6II/Zfc/Z7II/Z62: Z7II-эмулятор — 5 доменов (MAS/SLA=2×A7, EX=M4), `docs\refmap\REFS.tsv` 600 КБ «адрес кода↔роль↔устройство», `docs\devices\*` (80+ устройств) | Мод 3–4, Э 4 |
| missingno7/nevtoraw → `missingno7_nevtoraw` | М | NEV (N-RAW) → Bayer DNG, стеки, SR 2× | М 4 (для Z50 — N-RAW нет; DNG-писатель) |
| Pinksert/D{200,300,90}-firmware-analysis, LuisVergara-kun/d3500…, koshiro/nikond750, daqwankoenig/nikon-p510-research, huwanduf/P7000-SCN-Firmware | RE | FR-эпоха Nikon, D3500 EXPEED 4, D750 (BCM43362 WiFi) | RE 3 (карта форматов) |
| simeonpilgrim/nikon-firmware-tools → `simeonpilgrim_nikon-firmware-tools` | RE | классика (★308), полный shallow 184 МБ | RE 4 (сверка с нашим тулчейном) |

**Nikon EXPEED 7** (справ. + методы): He0xD4C0/Nikon_Z5_2-firmware-research (`He0xD4C0_Nikon_Z5_2-firmware-research`; Z5II 1.20: контейнеры двух поколений, initramfs, **OSS-манифест Linux/BusyBox**, `FirmwareChkLib.c`, LaMainApp IPC; 5741 файлов, sparse — research/audit/labs/notes/refs/tools/samples), ephowe/z8-halfpress (QEMU-валидированный NEF pre-capture), s3lemming/z9-qemu (GPL-продолжение), novaglow577-arch/nikon-z9-0532 (`firmware_z9.c` 1433 строк — **кольцо предзаписи + штатный NEF-писатель + DCF API + JPEG-движок**, ~60 адресов Z9 5.32), A2Sumie/NijiN, icxnc1/nikon-z8-rust-builder, blueicx/NikoZ8S, RdWing/nikon-lut-to-np3.

**RdWing/Fenestra (форк, 3 ветки)** → `mv10\sources\RdWing_Fenestra` (это НЕ z8-qemu; z8-qemu не клонировал по указанию):
* ветка `z63-c201-port` (Z6III C2.01): `src\native_display.c` — привязка к родному GUI/OpenVG-сервису Nikon (детали — INTERIM «Шаг F2»); `include\fenestra_native_display.h` — профиль ~60 ролей GUI;
* ветка `codex/zf-c301-link81` (Zf C3.01): `host\zf_c301_display_profile.py` — **таблица «Z9↔Zf» из ~48 GUI-функций с SHA-256 окон; OpenVG-библиотека байт-в-байт совпадает между камерами**; `zf_c301_linux_profile.py` — **штатный Linux-транспорт RTOS↔Linux** (receive/allocate/release/enqueue/notify @0x40CAxxxx); `zf_c301_rtos_profile.py` — debug-helpers создания задач;
* ветка `wip/z63-video-modules-fork-20261110` — видеомодули (31 коммит).
* Польза: **Д 5, AMP 5, RE 5** — метод «пар камер с хэшами окон» переносится на пары «Z6II↔Z50»/«Z30↔Z50».

**GoPro (GP1 = SC2000A = M10V — тот же кремний)**

| Репо → папка | Тип | Содержимое | Польза |
|---|---|---|---|
| hypoxic/gopro-HERO7 → `hypoxic_gopro-HERO7` | RE/GPL-арт. | DTB HERO6/7 (GP1), kernel config, dmesg, `c test mode`, memmap, «mcu gpio defines», busybox | AMP 4, RE 4 (в DTB нет lcd/panel — дисплеем GP1 владеет RTOS) |
| ADCDS/gopro-root → `ADCDS_gopro-root` | RE | **root HERO8-13/MAX2** через `SC`-команду gpNet: `system("/tmp/fuse_d/scheduled_capture.sh&")`; TLV Socionext (CAT_CGI_BP_CMD); **`/tmp/fuse_d` = ipcufs** | RE 5, AMP 4 (справ.: USB-класс задач) |
| 23202/goprofw → `23202_goprofw` | RE | разбор DATA.bin новых GoPro: 6 разделов (`MILBEAUT`), p2 RTOS AES (энтропия 8.0), p5 DTB `socionext,milbeaut-tpk-evb`; **`ispterm`/`gpRTOSConsole`** — консоль RTOS-шелла `a:\>` через `/dev/ttyGS0` или `shared_commem/term-io`; **таблицы возможностей выдаёт RTOS, а не Linux** | **AMP 5, RE 5** |
| KonradIT/gopro-firmware-archive | архив | ссылки на прошивки HERO6-13/MAX | 2 |
| gopro/OpenGoPro → `gopro_OpenGoPro` (sparse: protobuf+tools) | SDK | официальный BLE/HTTP API — Linux-части камеры там нет | 1–2 (подтверждение: демоны описаны, исходников камеры нет) |
| hypoxic/m16c-interface → `hypoxic_m16c-interface` | RE-инстр. | программатор Renesas M16C (UART-boot), дамп флеша, timing-атака на ID (на VER.4.04 не работает) | RE 3 (метод для EX MCU) |

**Leica (MAESTRO = Milbeaut)**: matnetik/m11-firmware-notes (**M11: .FW-контейнер и hash chain, rebuild tools** — RE 4, М 3); Issue421/leica-m10-toolkit; gasdevmco/leica-m8-firmware (14-bit RAW/DNG — Мод 3); lukebaze/LeicaM8-mod; alexhude/LeicaHacks (RE 3). Пресс-релизы Leica↔Socionext 2016/2018 скачаны (см. даташиты).

**Pentax/Ricoh**: yunhyok/pentax-k3iii-firmware-analysis (`yunhyok_pentax-k3iii-firmware-analysis`; 374 файла analysis/HTML — SHELLCMD 957 записей по 64 Б «имя, 0xADDR», Stubby-анализ в Unicorn, UI-дерево Canvas/StringView, **`source\usio.c` = побайтовое совпадение функции ядра с mainline `milbeaut_usio.c`** — RE 5, AMP 4); yunhyok/pentax-k3ii…, pentax-q7…; Penth4x/k10d-firmware-c; xxxizum1kxxx/rev_k52s; i-am-shodan/PentaxFirmwareTool + PHDK (sparse, без тулчейна); radium-wang/ricoh-gr4-firmware-analysis-and-feature-expansion (**GR IV 1.11: DTB `milbeaut,sc2000a` в прошивке, Linux 5.15.190 zImage, память Linux 160 МиБ из 2 ГиБ, QEMU-подъём стокового ядра, заводское меню (DEVELOP.MOD 10 байт + MENU), Version-страница (ADJ.+Playback), TTL-скрипты, `lcmd`↔sysmgrd popen — мост SD→Linux доказан наполовину** — AMP 5, RE 5); ahonn/GRKit → `ahonn_GRKit` (sparse 521 файл: **пакет с SD кладёт код в RAM и вешает хуки на живой RTOS; установщик работает в Linux через `/dev/mem`; холст 720×480 ARGB; ~133 FW_* адреса GR III** — Д 5, AMP 5, Мод 5); Nielk74/ricoh-gr3-doom (**нативный DOOM в RTOS: canvas live-view `root+0xEC`, обёртка draw 0x53391B14, диспетчер кнопок 0x532231E8 (фазы press/release), таймеры 0x5322B468, исполняемая куча 0x536AF31C, Zig-тулчейн** — Д 5, RE 5); caioluders/gr3x-lain-edition; lemonadesaltbagel/GR4-DOOM, GR4-XPanUnlock (**пятый форматный кадр 65:24: `mov r0,#4→#5` + live-view затемнение — М 4**), GR4-LUTSmith, GR4-MonoUnlock; cqkking/ricoh-gr4-hlg-mod (**HLG-фото, проверено на железе; `analysis\shellcmd_symbols.csv` = 650 символов RTOS GR IV** — М 4, RE 4); nils-fl/RicohGR; idontknownihil/gr3-film-mods; overscanindustries/koma; aa2246740/projectricoh.

**Sigma fp** (на fpSup): wjhrdy/fpl-modkit (Screen Flip source — Д 3); charlatanshost/fp-codec-lab (**LJ92 lossless работает; HEVC: «муксинга в прошивке нет вообще»** — М 4); uben001/fp-ELZone…; lachgil/sigma-fp-lab.

**Panasonic/Olympus (UniPhier/MN103 — методология)**: flatpanda/om-emu (**эмулятор MN10300 в JS: OSD-engine, VSC-композитор, uITRON гостя** — Э 4, метод); Meghnus/oly-truepic-harness; nsud-dev/olympus-firmware-notes; xulfr/om-firmware-atlas; fishcu/oly_fw_analysis; nivag8899/olympus-em1m3-research; nsud-dev/ghidra-mn103 (**Ghidra-модуль процессора MN103/AM33 с декомпилятором** — RE 4); 19h/ida-uniphier-ipp.

**Ricoh GPL-портал** (новое): страница `ricoh-imaging.co.jp/english/products/oss/` — **65 архивов**: GR IV/IV-Mono, GR III/IIIx, G900SE, **K-3 III/Mono (1.00…2.20)**. Скачаны `GRIV_121.tar.gz` (237,9 МБ) и `GRIII_221.tar.gz` (195,9 МБ) → `mv10\sources\ricoh-imaging_oss\_tarballs\`; развёрнуто выборочно: **`stubby-1.00.1`** (исходники загрузчика: `RS_MILBCM0-ES3.bin`, `config-sc2000-{rtos,rtos-2core,linux}.h` — 2-ядерный AMP-конфиг, `src\crypto\` rsa/sha, DDR-init MT41K512M8RH-125, trampoline 0x4C000100), ядро **Linux 5.15.182** GR IV (`milbeaut_ricoh_EG1_HM_defconfig`, `sc2000-ricoh.dtsi`, `fs\ipcufs.c`, полный набор Milbeaut-драйверов) и `linux-kernel-1.21.2` GR III (с `mlb_ipcu_fb.c`/`disp8m-*`) — в `ricoh-imaging_oss\{GRIV_121,GRIII_221}\`. Польза: **AMP 5, RE 5** — это свежее (24.11.2026) полное GPL-окружение нашего кремния.

### 1.3 Веб-архив (`a1-github\web\`, 25 файлов + 10 README)

Три блога hypoxic (GP1/GP2/GP3 — см. 1.1) + hero13/max2 teardown + индекс блога; Kurnal EXPEED 7 die shot (+ JPG 4,6 МБ в `web\img\`; у Kurnal из камер только EXPEED 7 и Canon DIGIC — **die shot EXPEED 6 нет**); Grokipedia Milbeaut (M-4=MB91683, M-6=MB91696AM, M-7=MB86S22AA 55 нм DDC, M-8M=MB86S27, MBG967, SC2000); Wikipedia ×5; Fujitsu 2007 MB91680A-T (Sigma TRUE); Leica PR 2014 + Leica↔Socionext 2016; Panasonic↔Leica L²; Socionext EU customized-image-processors; Emmy-73; TechInsights GP2 DFR (анонс); kronometric Sigma TRUE; dcrainmaker GP3; deployant M11; **Ricoh OSS** (все 65 ссылок — `web\ricoh_oss_links.txt`).

## 2. Даташиты — `a1-github\datasheets\` (36 PDF ≈ 47 МБ, `txt\` 34 файла, отчёт [`DATASHEETS-RU.md`](datasheets/DATASHEETS-RU.md))

* Скачано 32 + заменa KAGA + обложка буклета. Главное: **MB86S27 (M-8M) = 2× Cortex-A5 400 МГц «(Socionext RTOS/Linux)», H.264 4K30 до 6 потоков, 1,3 Вт, subLVDS 12 линий**; **M6M2 = MB91696B**; **M7M = MB86S22A**; SC2002/M11S 2020; SC2M50; MB86M30/M31 + референс M300; пресс-релизы GP1/360°/NAB-2018/**Photokina-2018 Leica↔Socionext**/e8; Leica 2016. KAGA Milbeaut-IP factsheet: **9-е поколение, «используется в high-end DSLR премиум-производителей», 300 Мпикс/с (55 нм), MIPI 4/2/1×1,5 Гбит/с, 512 КиБ SRAM**.
* **Не получить**: `MB86M24_M25_M26_{datasheet,Product_Specifications,Low-delay}.pdf` — скачаны целиком, но **зашифрованы AES-128 (пароль правообладателя, пустой не подходит; не подбирался)**; `Socionext_Milbeaut_Final_12-01-15_web.pdf` — **снимок в Wayback сам обрезан ровно на 1 МиБ** (CDX-длина неверна), PDF невосстановим, извлечена обложка; «SC2006A LSI Specification» — только ссылка в `clk-m10v.rst`, файла в сети нет.
* Полный CDX-список 202 PDF socionextus.com — `a6-docs\lists\cdx-socionextus-pdf.txt` + [`gap-report-wayback.md`](../a6-docs/lists/gap-report-wayback.md).

## 3. RE-инструменты и методы (сверка с docs/37)

| Метод | Где найден | Для Z50 | Пробовали (37) |
|---|---|---|---|
| **Linux-fb через IPCU к RTOS** | `m10v_mono\…\mlb_ipcu_fb.c` | да: схема AMP «дисплеем владеет T-Kernel» | нет — [НОВОЕ] |
| **`ipcufs` — карта/файлы RTOS для Linux** | GP2 4.19 (`fs\ipcufs.c`), GR IV 5.15, gopro-root (`/tmp/fuse_d`) | да: rootfs/карта в AMP | нет — [НОВОЕ] |
| **`/dev/mem`-установщик из Linux пишет код в RTOS** | GRKit `runtime\installer.c` | да: «Linux запущен из приложения на стоке» | нет — [НОВОЕ] |
| **SD-скрипт → `lcmd` → Linux shell** | GRKit LOADER.TTL (работает), radium-wang (не докажет) | да: искать аналог у Nikon (NKA) | частично (cmd65 Hasselblad) |
| **Консоль RTOS-шелла из Linux** (`ispterm`, `a:\>`) | 23202/goprofw | да: если в Nikon-прошивке есть аналог — готовый отладчик | нет — [НОВОЕ] |
| QEMU-прогон стокового ядра (mem=…@0x…) | radium-wang GR4 1 GiB | да: для нашего zImage | частично (Unicorn) |
| Исполнение оригинального кода загрузчика/функций по случаям | yunhyok (Stubby, usio, M0-UART в Unicorn) | да | да (Unicorn-харнессы) |
| **Пары камер + SHA-256 окон функций** (Z9↔Zf) | RdWing_Fenestra zf_c301_display_profile | да: Z6II↔Z50, Z30↔Z50 | нет — [НОВОЕ] (аналог VT из 37) |
| Побайтовая сверка с mainline-драйвером | yunhyok `source\usio.c` | да: `milbeaut_usio`, clk-milbeaut и др. | частично |
| SHELLCMD-таблица как источник символов | cqkking hlg-mod (650), yunhyok (957) | да: скан EG 2.60 | предложено в 37 (не сделано) |
| Zig как ARM-компилятор из pip | gr3-doom | да: сборка Thumb-вставок | нет — [НОВОЕ] |
| `fr30-elf` GCC/binutils 2.43.1/14.2 (FR-ядра) | MB8AC031-CFW `docs\toolchain.md` | справ. (FR-эпоха Nikon: D90/D300) | нет |
| Эмуляция чужого ядра (MN10300) + документ-спецификации | om-emu | метод | да (Unicorn/QEMU) |
| Ghidra-модуль процессора | nsud-dev/ghidra-mn103 | метод | нет |
| UART-boot дамп MCU (+timing-атака) | hypoxic_m16c-interface | метод для EX MCU | частично |

## 4. ТОП-10 находок для Z50 (путь + что + как применить)

1. **[`a1-github\LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md)** (источник — `m10v_mono\linux-bsp\…\{disp8m-fb.c, disp8m-fb.h, mlb_ipcu_fb.c}`, z7-qemu): карта регистров 0x20140000–0x2014BFFF + порядок включения + **два разделительных опыта** (`FDOEN/FODATA` аппаратный цвет на шину панели; чтение `OUT_INTF/AXISTS`) + блок 0x2014C0A0/0x2014D100/0x2014D200 (включение выхода — кандидат причины «только подсветка»). *(а) дисплей.*
2. **`mv10\sources\ricoh-imaging_oss\`** — свежее GPL-окружение SC2000A: `stubby-1.00.1` + Linux 5.15.182 GR IV (defconfig `milbeaut_ricoh_EG1_HM`, DTS `sc2000-ricoh.dtsi`, ipcufs) — эталон для нашего Linux-порта и загрузчика. *(б) AMP/Linux.*
3. **`mv10\sources\23202_goprofw\docs\`** — контейнер новых GoPro, `ispterm`/term-io (`shared_commem`) и принцип «возможности диктует RTOS, а не Linux-конфиг» — прямой чертёж AMP-разделения и отладочного канала. *(б) AMP.*
4. **`mv10\sources\ahonn_GRKit\`** — «карточный» рантайм на живом RTOS: установщик в Linux через `/dev/mem`, paint-цепочка prepare→paint→paint_after, холст 720×480 ARGB, таблицы ~133 FW_* адресов GR III/IV — образец для NKA-приложений и оверлея. *(а) дисплей + (б) AMP.*
5. **`mv10\sources\Nielk74_ricoh-gr3-doom\tools\camera.c`** — обёртки draw-функции UI-корня, диспетчера кнопок (фазы press/release), таймеров, исполняемой кучи + Zig-сборка — конкретные точки для «кнопки+экран» в EG 2.60. *(а) дисплей, (б) AMP.*
6. **`mv10\sources\WonderLantern_z7-qemu\qemu\`** — модель GPU SMAPH-F/OpenVG (`nikon-z7-gpu.h`), ISP, RAW-DMA и дисплея — донор для `nikon-z50-display.c`. *(д) эмулятор + (а) дисплей.*
7. **`mv10\sources\radium-wang_ricoh-gr4-…\docs\`** — карта памяти AMP GR IV (Linux 160 МиБ, RTOS-пулы, `snrtos` shared), заводское меню (DEVELOP.MOD+MENU), QEMU-подъём стокового ядра с `mem=…@…`, K-3 III-версия `yunhyok` (SHELLCMD/Stubby/usio). *(б) AMP + RE.*
8. **`mv10\sources\RdWing_Fenestra`** (3 ветки) — профиль ~60 GUI-ролей + OpenVG-слой, «OpenVG байт-в-байт между камерами», Linux-транспорт RTOS↔Linux EXPEED 7; метод «пар с хэшами окон» для Z6II↔Z50. *(а) дисплей + RE.*
9. **`mv10\sources\youyli03_z5mod\docs\`** — проверенный на железе ABI svc#6 (`ip=0x80<svc><argc>00`), хук затвора, правила колбэков — переносимая база карточного SDK. *(б) AMP/моды.*
10. **`a1-github\datasheets\`** — MB86S27/M6M2/M7M/SC2002/SC2M50 + KAGA-IP: поколенческая линейка Milbeaut и потолки («9-е поколение IP; в DSLR премиум-брендов»; M-8M = 4K30/H.264/1,3 Вт — профиль нашего EXPEED 6). *(ДС.)*

Справочно (USB): ADCDS_gopro-root (ipcufs, TLV-команды), He0xD4C0 (Z5II OSS/FirmwareChkLib) — канал решён в docs/45.

## 5. Скачанное и не-скачанное

* **Скачано**: 70 новых папок в [`mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (полный список с размерами — INTERIM «Шаг B», clone-log.txt, sparse-log.txt; итог 191 папка); 36 PDF в `a1-github\datasheets\`; 2 GPL-тарболла Ricoh (433,8 МБ) + выборочная распаковка (389 файлов: stubby×2, ядра×2, списки); 25 веб-статей; 10 README.
* **Не смог скачать / 404**: GRIIIx_141 и K3mkIII_220 по `/resources/…` (на странице ведут на `/japan/…` — при необходимости докачать с japan-пути); 3 зашифрованных MB86M24/25/26; буклет Milbeaut_Final (обрезан в Wayback); gopro.com GP3-press и panasonic history (403 — тексты есть в других сохранённых статьях); dpreview ×3 (403; факты из них уже отражены в нашем docx-документе).
* **Осознанно не клонировано** (мусор/дубли/размер): GoPro-хост-утилиты (~30 репо), LUT/film-приложения GR/Pentax (~25), эмуляторы-дубли Z8, `thrains0220-byte/ep5-fw-reverse` (1,29 ГБ — только README), `twang2218/pentax-firmware` (145 МБ бинарников), `crciuperca/Ricoh-GR-IIIX-HDR` (174 МБ), `maxxponyata-sys/tasrecovery` (Qualcomm), zhaoo/gremote, RdWing/nev2nef (форк без своих изменений).

## 6. Лакуны (честно)

1. **Регистрового даташита SC2000/SC2000A/M-10V, EXPEED 6, «SC2006A» в сети нет** — только NDA; вся спецификация остаётся в открытом коде (наша карта регистров — лучшее, что есть).
2. **FCC internal photos Leica MAESTRO** — прямую страницу fccid.io найти не удалось (только обсуждение M11-V на Reddit).
3. **`WebFetch` для 403-страниц** (gopro.com, panasonic.com, dpreview) не применён — контент замещён другими источниками.
4. **`in:readme milbeaut`** дал только 8 репо (2 новых скачаны); «SC2006» в поиске — код курсов NTU.
5. Die shot EXPEED 6/GP1/MAESTRO — отсутствует (Kurnal: только EXPEED 7; TechInsights GP2 — анонс DFR).
6. `wip/z63-video-modules` Fenestra просмотрен только по дереву файлов (видео-модули EXPEED 7 — при необходимости отдельный разбор).
7. GR IV Disassembly (TechanaLye/EE Times) — статья найдена по ссылке в radium-wang docs, сама не архивировалась.

## 7. Файлы этого раунда (всё в `Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a1-github\`)

[`INTERIM-RU.md`](INTERIM-RU.md) (полная хронология, 91 КБ) · [`LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md) (32 КБ) · [`datasheets\DATASHEETS-RU.md`](datasheets/DATASHEETS-RU.md) + 36 PDF + txt · `web\`×25 + `ricoh_oss_links.txt` · `api\` (JSON 77 поисков + search-log.txt) · `notes\` (clone-log, sparse-log, regmap-*, snip-*, ricoh-oss-log) · `extracts\` (9 заголовков) · `scripts\` (gh.py, fetch.py, clone_run.sh, sparse_job.sh, datasheets_fetch*.py/sh, ricoh_oss_pack.sh, make_regmap*.py, readme_peek.py, peek_md.py, html2txt_local.py, baseline.py, known-repos.txt). Новое в [`mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md): 70 папок + `ricoh-imaging_oss\`.
