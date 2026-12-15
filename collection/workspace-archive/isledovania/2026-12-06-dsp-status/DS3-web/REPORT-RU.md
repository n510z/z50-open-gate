# DS3. Веб-исследование: DSP в процессорах Milbeaut (M10V/SC2000 и соседи)

Дата: 2026-12-06. Метод: только WebSearch/WebFetch (PDF-файлы Socionext/CEVA сервер отдаёт как `application/pdf` — WebFetch их не читает; grep.app (429) и searchcode.com (404) недоступны; ceva-dsp.com — SSL handshake failure). Контекст: Nikon Z50 = EXPEED 6 = Socionext Milbeaut M-10V / SC2000A, 2×Cortex-A7 @400 МГц без NEON/FPU; в таблице прерываний прошивки есть DSP_0/1/2 и TL4_0/1.

Статусы: **[из документа]** первичный источник; **[статья]** техстатья/реверс; **[оценка]** экстраполяция на наш проект; **[неподтверждено]** источник не найден.

---

## Сводка (ответы на вопросы 1–7)

1. Прямых слов «DSP» в тексте пресс-релиза SC2000 и в gethypoxic-GP1 нет, но в таблице eMMC-разделов GP1 (= SC2000A, наше поколение) есть раздел **`ceva_flcor_main`** и два раздела «assuming dsp» — т.е. в чипе есть CEVA-DSP и его прошивка. **[из документа]**
2. Socionext официально лицензировала «CEVA Imaging and Vision DSP» для Milbeaut **22.10.2015**, первый чип — **MB86S27**; поколение CEVA-XM6 анонсировано 10.2016; в GP2 (m20v/SC2006) — **CEVA-XM6** [статья]; точное ядро CEVA в SC2000A публично не названо. **[неподтверждено]**
3. Инструментарий — CEVA-Toolbox (+CDNN для нейросетей), распространяется **только лицензиатам** («A licensed version of the Ceva SDK must be installed»); цен и публичной документации ISA нет; open-source-альтернатив нет. **[из документа]**
4. Роль DSP в продуктах публично не раскрывается: GoPro пишет лишь «Integrated CEVA-XM6 DSP Core» + раздел DSP Code; Nikon про EXPEED 6 — только «image-processing engine», ни DSP, ни CNN. **[неподтверждено]**
5. В mainline Linux **нет** ни драйвера CEVA-DSP, ни remoteproc-биндинга для CEVA; вне GoPro-GPL-дерева (`drivers/snidsp`) публикации аналогичного драйвера для m10v/SC2000A не найдены (поисковики код GitHub не индексируют, grep.app/searchcode недоступны). **[неподтверждено]**
6. **TL4** = семейство CEVA **TeakLite-4** (32-битные маломощные DSP для audio/voice, 4 варианта ядра, 100+ кодеков); TL4_0/TL4_1 в нашей прошивке — правдоподобно два инстанса TeakLite-4. **[оценка]**
7. Практически: без CEVA-Toolbox свой код в DSP не собрать; DSP остаётся «чёрным ящиком с готовой прошивкой», реальный offload для нас — GEVG/кодек/дисплей/дma. Известных RE-проектов, запускавших свой код на Milbeaut-DSP, не найдено. **[оценка]**

---

## 1. Есть ли DSP в поколении M10V / SC2000(SC2000A)?

- Пресс-релиз Socionext «Socionext Introduces New Milbeaut Image Processor» (2017, HTML): слова DSP/CEVA/CNN/AI/vision **не встречаются вообще**; только «an eighth-generation version of Socionext's Milbeaut Image Processors» и «Samples and SDKs are available today». **[из документа]** — https://www.eu.socionext.com/nextnews/socionext-introduces-new-milbeaut%C2%AE-image-processor.html
- Полный бриф **SC2000 «SNA-Info» PDF** WebFetch не читает (`application/pdf`). По сниппету поиска он содержит упоминание DSP (CEVA) для computer vision, но дословную цитату получить не удалось. **[неподтверждено]** — https://socionextus.com/wp-content/uploads/2017/07/SC2000__SNA-Info_high-res-.pdf (то же для https://www.eu.socionext.com/assets/files/pr2017055-socionext-m10v.pdf)
- **Ключевая улика из GP1** (= SC2000A, то же поколение, что наш чип): в таблице разделов eMMC GoPro HERO6–9 перечислены: раздел 15 «**ceva_flcor_main**» с load address 0xaa412200 и разделы 12–13 «Unknown data, assuming dsp». Автор (hypoxic) прямо нигде DSP-блок не описывает — имена разделов говорят сами за себя: CEVA-прошивка присутствует в чипе нашего поколения. **[статья]** — https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study
- Прецедент внутри семейства: первый Milbeaut с CEVA DSP — **MB86S27** (2015): «The first Milbeaut image processor integrating the CEVA DSP is the MB86S27 which was announced today and will shortly be in volume production». **[из документа]** — https://www.prnewswire.com/news-releases/socionext-licenses-and-deploys-ceva-imaging-and-vision-dsp-for-milbeaut-image-processors-300164183.html
- Схема согласовывается с нашей таблицей прерываний: DSP_0/1/2 (большой imaging-DSP) + TL4_0/1 (см. п.6). **[оценка]**
- Что означает «flcor» в `ceva_flcor_main` — публично не расшифровано; правдоподобная гипотеза — «flicker correction» (подавление мерцания 100/120 Гц — классическая ISP-задача, которую у Milbeaut отдали DSP). **[оценка, гипотеза]**

## 2. CEVA и Socionext: какие ядра и когда

- **22.10.2015**, PR Newswire: «Socionext Licenses and Deploys CEVA Imaging and Vision DSP for Milbeaut™ Image Processors»; «...has licensed and deployed the [CEVA imaging and vision] DSP to power its latest-generation Milbeaut™ image processing LSI chips»; цели: surveillance, digital SLR, drones, action cameras; «...extreme processing requirements of the most sophisticated computational photography and computer vision applications such as video analytics, augmented reality and advanced driver assistance systems (ADAS)». Конкретное ядро (XM4/XM6) в релизе **не названо** — только ссылка на семейство CEVA-XM. **[из документа]** — URL выше.
- **CEVA-XM6** анонсирован **октябрь 2016**: пятое поколение imaging/vision DSP, 512-битные VPU, до «8x higher performance» на нейросетях и «3x» на обычном imaging vs XM4; софт — OpenCL/C++, библиотеки CV и **CDNN** (CEVA Deep Neural Network). **[статья]** — https://www.bdti.com/InsideDSP/2016/10/11/CEVA и https://www.khronos.org/news/permalink/ceva-launches-xm6-fifth-generation-machine-learning-image-and-vision-dsp-so ; обзор The Linley Group: https://www.ceva-ip.com/wp-content/uploads/MPR-CEVA-XM6-Accelerates-Neural-Nets-1.pdf
- **SC2006 / GoPro GP2 (m20v, 2020)**: в списке спецификаций GP2 — «**Integrated CEVA-XM6 DSP Core**». **[статья]** — https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
- **SC2000A / GP1 (2017)**: публичного указания, какое именно ядро CEVA внутри, нет. По времени разработки (лицензия 2015, до XM6) правдоподобнее поколение **XM4**; но раздел с именем «ceva_…» подтверждает лишь «CEVA imaging/vision DSP», не модель. **[оценка]** / модель ядра — **[неподтверждено]**
- CEVA-BX (гибрид DSP/контроллер, 2018) — отдельное семейство; упоминаний о Socionext/Milbeaut в его анонсе нет. **[из документа]** — https://www.ceva-ip.com/press/ceva-announces-ceva-bx-a-new-all-purpose-hybrid-dsp-controller-architecture-for-digital-signal-processing-and-digital-signal-control-in-iot-devices

## 3. Инструментарий CEVA (что нужно, чтобы писать код под XM6-класс)

- **CEVA-Toolbox** — официальный фреймворк: компилятор, ассемблер, отладчик, профилировщик, симулятор, IDE. Продукт-ноут: https://www.ceva-ip.com/wp-content/uploads/07_11_20_ToolBox_Product_Note_EN-V2.pdf (PDF, прямое чтение недоступно; состав по сниппету — **[неподтверждено]** дословно).
- **CEVA-Toolbox Studio** (VS Code extension, издатель Ceva): «Ceva Toolbox-Studio is a Visual Studio Code extension that provides a comprehensive development environment for Ceva's processors», CMake-based build, генерация linker script/toolchain, «Integrated debugger for C/C++ applications»; в Requirements прямо: «**A licensed version of the Ceva SDK must be installed**». Сам extension бесплатен, но бесполезен без SDK лицензиата. **[из документа]** — https://marketplace.visualstudio.com/items?itemName=ceva.ceva-toolbox-studio
- **CDNN** — компилятор/рантайм нейросетей CEVA для XM6/NeuPro (порт обученных сетей на DSP). **[статья]** — BDTI/Khronos ссылки выше.
- **Лицензии/цены**: публичных цен нет; модель — upfront-лицензия + роялти за чип; Toolbox/CDNN/SLAM-SDK лицензируются только вместе с IP-лицензией на ядро CEVA. **[статья]** — BDTI https://www.bdti.com/InsideDSP/2012/04/24/CEVA (пример роялти per chip), резюме поиска. Публичной документации набора инструкций XM4/XM6 и карты памяти **нет** — только licensees. **[неподтверждено]** (= не найдено открытых документов; запросы в п. «Что не найдено»).
- **Open-source альтернатив под ISA CEVA нет** (никто не написал backend gcc/llvm для CEVA-ISA; симуляторов нет). Для сравнения: у соседних «закрытых» DSP (Hexagon) существует открытый симулятор/дизассемблер от сообщества — для CEVA аналога не найдено. **[оценка]**

## 4. Что DSP делает в продуктах на Milbeaut

- **GoPro GP2**: единственная публичная формулировка — «Integrated CEVA-XM6 DSP Core» в спеке SoC и раздел eMMC «DSP Code» с раскладкой «DSP Code», «IMEM(u16): 0x12C00->5000», «DMEM0:0x18C00->58000», «DMEM1:0x20C00->5C000»; подпись раздела DSP — «No» (не подписан ECDSA, в отличие от bootstrap/EL3). **[статья]** — https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
- Привязка DSP GP2 к конкретным функциям (CNN для стабилизации / horizon lock / scene detection) в публичных источниках **не найдена** — GoPro это не документирует. **[неподтверждено]**
- **Nikon EXPEED 6**: Nikon описывает его как «image-processing engine» (Z6II/Z7II — «Dual EXPEED 6 Image-Processing Engines»); Wikipedia: «EXPEED is a multi-processor System on a Chip (SoC)»; сообщество: «ASIC SoC made by Socionext Inc. to Nikon specifications». Упоминаний DSP/CNN/нейросетей в маркетинге Nikon **нет**. **[из документа]** — https://www.nikon-asia.com/articles/nikon-z-7ii-z-6ii-dual-expeed-6-image-processing-engines-double-creative-power ; https://en.wikipedia.org/wiki/Expeed ; https://wiki.nikonians.org/EXPEED
- Вывод: роль DSP-ядер у обоих вендоров скрыта внутри «image processing»; наружу торчат только имена CEVA-разделов в прошивке и IRQ-имена. **[оценка]**

## 5. Публичный Linux-код вокруг DSP

- Известное нам: GPL-дерево GoPro GP2 содержит `drivers/snidsp` («SNI XM6/CNN device driver», IPCU, `xm6_peri` @ 0x1D000000) — это из локальных источников сессии; в веб-поиске повторно не индексируется. **[неподтверждено в вебе]**
- Других публикаций `sni_dsp_drv` / `snidsp` / `sni-dsp` / `xm6_peri` для 32-битного m10v/SC2000A **не найдено**: WebSearch по github не индексирует код; grep.app — HTTP 429; searchcode.com API — HTTP 404; sbexr.rabexc.org — 404 на прямой URL поиска. **[неподтверждено]** (запросы перечислены в конце).
- **Mainline Linux**: в `drivers/remoteproc/Makefile` (torvalds/linux) драйверов CEVA нет; в LKML серий «CEVA DSP remoteproc» не обнаружено; CEVA-ядра обслуживаются вендорскими SDK вне upstream. Есть примеры другого рода: TI K3 C66x/C71x remoteproc, ADI SC5xx remoteproc — как шаблоны «DSP + remoteproc» они пригодны, но не CEVA-специфичны. **[из документа]** — https://github.com/torvalds/linux/blob/master/drivers/remoteproc/Makefile ; https://docs.kernel.org/staging/remoteproc.html ; https://lkml.org/lkml/2020/6/12/769 ; https://wiki.analog.com/resources/tools-software/linuxdsp/docs/linux-kernel-and-drivers/remoteproc/remoteproc
- Для нашего m10v: mainline-поддержка Milbeaut ограничена базовой периферией (см. отчёт W1, тема 2.1 — не повторяется), DSP-драйверов от Socionext в mainline нет. **[оценка на основе W1]**
- Практический шаблон, если DSP_0..2 окажутся доступны как устройство: тот же путь, что для GEVG — uio/mmap + ручной IPCU-протокол по образцу `snidsp` из GoPro-дерева (как документа протокола, так и проверки «наш» ли это DSP). **[оценка]**

## 6. Что такое «TL4» в таблице прерываний

- У CEVA есть семейство **CEVA-TeakLite-4 (TL4)**: «the most powerful low-power 32-bit DSP architecture framework for advanced audio and voice applications» (пресс-релиз 2012), четыре варианта ядра, «more than 100 audio and voice codecs» для TeakLite-семейства; лицензиат — например Spreadtrum (audio/voice DSP в smartphone SoC). **[из документа]** — https://www.prnewswire.com/news-releases/ceva-introduces-ceva-teaklite-4----the-most-powerful-low-power-32-bit-dsp-architecture-framework-for-advanced-audio-and-voice-applications-147555005.html ; https://www.ceva-ip.com/wp-content/uploads/CEVA-TeakLite-4-DSP-Family.pdf ; https://www.eenewseurope.com/en/spreadtrum-licenses-ceva-teaklite-4-audio-voice-dsp-for-next-generation-smartphone-soc
- Прямой связи «TL4 в Milbeaut = TeakLite-4» в публичных источниках нет, но совпадение имени с брендом CEVA + задача (в камере всегда есть аудио/voice-DSP) делают идентификацию правдоподобной: TL4_0/TL4_1 = два инстанса TeakLite-4 (аудио/голосовые задачи: record, wind-noise, кодеки). **[оценка]**
- Если TL4 — это аудио-DSP, то «DSP_0/1/2» логично отнести к imaging/vision DSP (CEVA-XM класс), согласуясь с `ceva_flcor_main` в GP1. **[оценка]**

## 7. Практическая оценка для Z50 (2×A7 @400 МГц, без NEON)

- **Что теоретически живёт на таких DSP** [оценка]: imaging-DSP (XM-класс) — flicker/шумоподавление, коррекция объектива, детекция лиц/глаз, сцены, электронная стабилизация, CNN-инференс (CDNN); TeakLite-4 — аудиозапись/обработка/кодеки. JPEG/resize/стабилизация на нашем чипе в любом случае дублируются фиксированными блоками ISP/кодека — DSP не единственный путь.
- **Реалистичная цена входа для хобби-проекта** [оценка]: без CEVA-Toolbox (лицензия + роялти, только B2B, исходной ISA-доки нет) собрать **свой** код под XM4/XM6 или TL4 невозможно; путь «написать свой код для DSP» = недоступен. Доступные пути: (а) дизассемблировать штатную прошивку DSP (`ceva_flcor_main`-подобные разделы в дампе Z50, если найдём) и понять протокол IPCU — трудоёмко, месяцев [оценка]; (б) эксплуатировать штатные пути: вызывать функции firmware (как это делает родной стек камеры) — рискованно и не документировано; (в) игнорировать DSP и использовать GEVG/дисплей-блоки/кодек (план отчёта W1) — это и есть наш реалистичный маршрут.
- **RE-проекты, запускавшие свой код на Milbeaut-DSP: не найдено.** Ближайшее — hypoxic/GoPro-Research (анализ прошивок/загрузки GP1, без запуска кода на DSP): https://github.com/hypoxic/GoPro-Research **[из документа]**; кандидат «kanouharu/Lychee-3-Channel-Dash-Cam» (RE dashcam, связь с Milbeaut не подтверждена) **[неподтверждено]** — https://github.com/kanouharu/Lychee-3-Channel-Dash-Cam
- Итог для владельца [оценка]: ответ на исходный вопрос — «да, в чипе почти наверняка есть CEVA-DSP (imaging, раздел `ceva_flcor_main`-класса) + вероятно 2×TeakLite-4 (аудио), но добавить их в свой Linux можно только как "чёрные ящики" с штатной прошивкой через IPCU; программировать их без CEVA-Toolbox нельзя». Первые шаги, если интересно: найти в дампе прошивки Z50 CEVA-разделы и IPCU-регистры (по образцу xm6_peri @0x1D000000 у m20v; на m10v адрес будет другой), проверить, отвечают ли DSP_0..2 IRQ на штатный стек.

---

## Что не найдено (и как искал)

- **Дословный текст брифов SC2000/M10V (PDF)** — WebFetch не читает `application/pdf`; запросы: сайт socionextus.com, eu.socionext.com/assets/files/pr2017055. Содержание DSP-строки в брифе — только по сниппету поиска. **[неподтверждено]**
- **Какое ядро CEVA в SC2000A** — запросы: `"Socionext" CEVA DSP license Milbeaut "XM6" OR "XM4" OR "CEVA-BX" announcement`; найден только релиз 2015 без модели ядра. **[неподтверждено]**
- **Код `snidsp`/`xm6_peri` вне GoPro-дерева** — запросы: `github "snidsp" OR "sni_dsp" OR "xm6_peri" kernel Milbeaut driver`; `"drivers/snidsp" OR "sni dsp" milbeaut kernel GoPro GPL source download github`; инструменты: grep.app API (HTTP 429, дважды), searchcode.com API (HTTP 404), sbexr.rabexc.org `/latest/search?q=` (HTTP 404), github.com/search — требует логин для code search. **[неподтверждено]**
- **Публичная ISA/мэппинг CEVA-XM4/XM6** — запросы: `CEVA-XM6 toolbox SDK license cost "CEVA-Toolbox" OR CDNN compiler documentation instruction set`; открыты только маркетинговые PDF (Toolbox Product Note, CEVA-TeakLite-4 Family, MPR-анализ). Регистровых док нет. **[неподтверждено]**
- **Роль DSP в GP2 (стабилизация/CNN-детали) и в EXPEED 6** — запросы: `GoPro "ceva" dsp firmware reverse engineering Milbeaut hypoxic research`; `Nikon EXPEED 6 processor description ... DSP`. Ни GoPro, ни Nikon публично не связывают DSP с функциями. **[неподтверждено]**
- **RE-проект с запуском своего кода на Milbeaut-DSP** — не найден (см. запрос выше). **[неподтверждено]**
- **Расшифровка «flcor»** — запросы не дали ничего (термин встречается только в имени раздела GP1). **[неподтверждено]**

## Ссылки

1. https://www.prnewswire.com/news-releases/socionext-licenses-and-deploys-ceva-imaging-and-vision-dsp-for-milbeaut-image-processors-300164183.html — лицензия CEVA DSP для Milbeaut, 22.10.2015, MB86S27
2. https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study — GP1/SC2000A: разделы `ceva_flcor_main`, «assuming dsp»
3. https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research — GP2/m20v: «Integrated CEVA-XM6 DSP Core», IMEM/DMEM раскладка
4. https://socionextus.com/wp-content/uploads/2017/07/SC2000__SNA-Info_high-res-.pdf — бриф SC2000 (PDF, не читается WebFetch)
5. https://www.eu.socionext.com/assets/files/pr2017055-socionext-m10v.pdf — пресс-релиз M10V (PDF)
6. https://www.eu.socionext.com/nextnews/socionext-introduces-new-milbeaut%C2%AE-image-processor.html — анонс M10V (HTML, без DSP)
7. https://www.bdti.com/InsideDSP/2016/10/11/CEVA — анонс XM6 (512-бит VPU, 8x NN)
8. https://www.khronos.org/news/permalink/ceva-launches-xm6-fifth-generation-machine-learning-image-and-vision-dsp-so — XM6 + CDNN/OpenCL
9. https://www.ceva-ip.com/wp-content/uploads/MPR-CEVA-XM6-Accelerates-Neural-Nets-1.pdf — анализ XM6 (Linley/MPR)
10. https://www.ceva-ip.com/press/ceva-announces-ceva-bx-a-new-all-purpose-hybrid-dsp-controller-architecture-for-digital-signal-processing-and-digital-signal-control-in-iot-devices — CEVA-BX анонс
11. https://marketplace.visualstudio.com/items?itemName=ceva.ceva-toolbox-studio — CEVA-Toolbox Studio («A licensed version of the Ceva SDK must be installed»)
12. https://www.ceva-ip.com/wp-content/uploads/07_11_20_ToolBox_Product_Note_EN-V2.pdf — CEVA-Toolbox продукт-ноут (PDF)
13. https://www.prnewswire.com/news-releases/ceva-introduces-ceva-teaklite-4----the-most-powerful-low-power-32-bit-dsp-architecture-framework-for-advanced-audio-and-voice-applications-147555005.html — анонс TeakLite-4
14. https://www.ceva-ip.com/wp-content/uploads/CEVA-TeakLite-4-DSP-Family.pdf — семейство TL4 (PDF)
15. https://www.eenewseurope.com/en/spreadtrum-licenses-ceva-teaklite-4-audio-voice-dsp-for-next-generation-smartphone-soc — TL4 у Spreadtrum
16. https://www.bdti.com/InsideDSP/2012/04/24/CEVA — модель лицензий CEVA (роялти per chip)
17. https://github.com/torvalds/linux/blob/master/drivers/remoteproc/Makefile — нет CEVA remoteproc в mainline
18. https://docs.kernel.org/staging/remoteproc.html — фреймворк remoteproc
19. https://lkml.org/lkml/2020/6/12/769 — пример TI K3 DSP remoteproc (шаблон, не CEVA)
20. https://wiki.analog.com/resources/tools-software/linuxdsp/docs/linux-kernel-and-drivers/remoteproc/remoteproc — remoteproc на ADI DSP (шаблон)
21. https://www.nikon-asia.com/articles/nikon-z-7ii-z-6ii-dual-expeed-6-image-processing-engines-double-creative-power — «Dual EXPEED 6 Image-Processing Engines»
22. https://en.wikipedia.org/wiki/Expeed — EXPEED как multi-processor SoC
23. https://wiki.nikonians.org/EXPEED — «ASIC SoC made by Socionext Inc. to Nikon specifications»
24. https://github.com/hypoxic/GoPro-Research — RE-материалы GP1 (без кода для DSP)
25. https://github.com/kanouharu/Lychee-3-Channel-Dash-Cam — кандидат RE dashcam (связь с Milbeaut не подтверждена)
