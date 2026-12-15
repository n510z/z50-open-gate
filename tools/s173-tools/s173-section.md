
## S173 — покадровые ISP-прерывания (Z50_PPC_FRAME_MODEL) и замер камеры (2026-12-12)

- Источник: [docs/EMULATOR-COVERAGE-2026-12-11-RU.md](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/EMULATOR-COVERAGE-2026-12-11-RU.md), п.1; камера S92 (цикл банка 0: 0x21, 0x08, 0x10, 0x40 за кадр); qemu-expeed expeed6_sif.c (Z6II).
- prepare_z50.py: opt-in `Z50_PPC_FRAME_MODEL=1` (4 фронта банка 0 за кадр, шаг period/4), `Z50_PPC_FRAME_BANK7=1` (bank7 бит0), `Z50_PPC_FRAME_SDES=1` (0x20065508|=3 → IRQ92, только при 0x20065504&0xc000). Все строки hypothesis=1. Бэкап prepare_z50.py.bak-s173, diff s173-tools/display-s173.diff. QEMU 37f548a4…; run_tests 837, без новых падений (4F/4E как до).
- Камера (USB, S70R, видео-LV, reports/usb-captures/20261211-225535-139367): lv_lock 0xc182c8dc = 0; разрешения банков = эмулятор; реестр SDES тот же (IRQ92/93 → 0x10109303); SDES блок 1 работает: 0x20065504 = 0xc000, 0x2006550c = 0xf3, 0x20065428 = 0x00ffffff; блок 0 и IRQ89–91 не используются. GIC 0x2c001xxx через S70R не читается (убран из профиля lv-state).
- Результат эмулятора: IRQ94 впервые идёт каждый кадр (ISR 0x10116b3e и декодер 0x101165e0 ≥200 за 20 с), но StartLV остаётся на шаге 0x12, lv_lock → 1 на ~22–26 с, режим 0xc18c05fb = 2 (фото-LV), event_flags[1] = 0. IRQ92 не срабатывает: прошивка в эмуляторе пишет в 0x20065504 режим 0 (на камере 0xc000).
- Вывод: покадровых ISP-прерываний недостаточно. Эмулятор идёт по фото-LV ветке (SDES mode 0); на камере в видео — 0xc000. Следующий шаг: кто пишет 0x20065504 (pc/lr) и что выбирает 0 против 0x8000/0xc000 (селектор фото/видео 0x158e, шаг 0x12 EXMCU ch10).
- Неизменная остановка во всех прогонах: Z50_LAB_UNMODELED чтение 0x2aa20000 (USB DWC3), pc 0x103697d2.
- Файлы: open+lut/s173-tools/.
