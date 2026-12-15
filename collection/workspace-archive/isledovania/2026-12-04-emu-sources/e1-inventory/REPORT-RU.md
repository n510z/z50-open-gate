# REPORT-RU — агент E1 «инвентаризация» (2026-12-04)

Задание: сплошной учёт 247 папок [`Z:\proshivka\mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) по признаку «есть ли эмулятор или данные для
тракта сенсор → ISP → кодер → MOV эмулятора Z50». Метод и результаты — в [`INVENTORY-RU.md`](INVENTORY-RU.md), построчные данные —
[`inventory.csv`](inventory.csv), сырьё — `lists\` (git ls-files / ls каждой папки).

Ключевое (кратко):
1. Эмуляторов с QEMU-машинами камер — 30+ (36 с гибридами). Полный функциональный тракт «Bayer → ISP-функционал
   → Wave5-кодер → файл на exFAT» доказан только у `WonderLantern_zr-qemu` (ZR C1.11: 2×30 с 4K HEVC Main10 и
   6K R3D; кодер — хостовой x264/x265, «функциональный», не регистровый). Z8/Z9 — тот же набор устройств.
2. Регистровые модели EXPEED 6 (класс SoC Z50) есть только у `abaeyens_qemu-expeed`: `expeed6_h264.c` (17.6K),
   `iip_model.c` (30K, ISP), `mipu_model.c` (19.5K, видеокодек), `sensor_model.c`, `fe_model.c`, `jpeg_model.c`,
   `expeed6_disp.c`. По README видеозапись «partially, file has empty frames» — оболочка есть, потока нет.
3. Z6II-комплект моделей с реальным DMA и ISP-статистикой — `new-Beginner_z62-qemu` (CaptureWork), но нативное
   кодирование/запись — уровень D (не выполнено), видео — софт-H.264 640×424.
4. Целостного нативного тракта в прошивке нет ни в одной папке; «MOV-спецификация Nikon» практически описана в
   `waiw18_video-to-camera-mov` (ISO-BMFF подмножество, GOP, выравнивание полей — 实测).
5. Для E2a (abaeyens)/E2b (Nikon-QEMU)/E3 (Sony/GoPro/Pentax/Milbeaut) — приоритеты в §3–§5 [INVENTORY-RU.md](INVENTORY-RU.md).
6. Состояние: полный чекаут 225, только дерево 6 (`scanfsec_--_hasselblad-x-unleashed`, `keowu_--_sjcam`,
   `PacoZhou1_--_Open-Hasselblad`, `gopro_OpenGoPro`, `i-am-shodan_PHDK`, `scanfsec_--_cim-diffs-public`),
   пустой git 1 (`Thresher1861_NikonAIControl`), не-git 11, файлы .md 4.

Файлы: [`inventory.csv`](inventory.csv) (247×10), [`INVENTORY-RU.md`](INVENTORY-RU.md), `lists\` (249 списков), `table.tsv`, `analysis.json`,
`readmes.txt`, `model-dirs.txt`, `checkout-state.txt` (локально в `C:\tmp\z50-r3\work\e1-inventory\`,
копия результатов — в этой папке).
