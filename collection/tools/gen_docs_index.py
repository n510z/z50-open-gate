"""Regenerate DOCS-INDEX.ru.md / DOCS-INDEX.md of every repository (classification by path rules).

Usage:  py tools/gen_docs_index.py
A new document is classified by the FIRST rule (regex on its path) that matches in its repository's list below;
unmatched files go to the last section. Add a rule or a source folder here when you add a new kind of document.
Titles are taken from the first "#"/"##" heading of each file. Run tools/check_links.py afterwards."""
import re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
G = Path(__file__).resolve().parents[1]
import datetime
TODAY = datetime.date.today()
RU_DATE, EN_DATE = TODAY.strftime('%d.%m.%Y'), TODAY.isoformat()


def title_of(p):
    t = p.read_text(encoding='utf-8', errors='replace').lstrip('\ufeff')
    m = re.search(r'^#{1,2}\s+(.+)$', t, re.M)
    s = m.group(1).strip() if m else p.stem
    s = s.replace('|', '/').replace('`', '')
    return s if len(s) <= 150 else s[:147] + '…'


def build(repo, sources, cats, intro_ru, intro_en, out_name='DOCS-INDEX'):
    if len(sys.argv) > 1 and repo not in sys.argv[1:]:
        return
    root = G / repo
    files = []
    for d, pat in sources:
        for p in sorted((root / d).glob(pat)):
            if p.is_file() and p.suffix == '.md' and p.stat().st_size > 200 and 'DOCS-INDEX' not in p.name:
                files.append(p)
    seen, groups = set(), {c[0]: [] for c in cats}
    for p in files:
        rel = p.relative_to(root).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        for key, ru, en, rx in cats:
            if re.search(rx, rel, re.I):
                groups[key].append((rel, title_of(p)))
                break
        else:
            groups[cats[-1][0]].append((rel, title_of(p)))
    total = sum(len(v) for v in groups.values())
    for lang in ('ru', 'en'):
        lines = []
        if lang == 'ru':
            lines += [f'# {repo} · каталог документов ({RU_DATE})', '', '[English](DOCS-INDEX.md)', '', intro_ru, '',
                      f'Всего документов: **{total}**. Заголовки приведены на языке оригинала.', '',
                      '## Разделы', '']
        else:
            lines += [f'# {repo} · document catalogue ({EN_DATE})', '', '[Русская версия](DOCS-INDEX.ru.md)', '', intro_en, '',
                      f'Documents: **{total}**. Titles appear in their original language.', '',
                      '## Sections', '']
        for key, ru, en, rx in cats:
            if groups[key]:
                name = ru if lang == 'ru' else en
                anchor = key
                lines.append(f'- [{name.split(" — ")[0]}](#{anchor}) ({len(groups[key])})')
        lines.append('')
        for key, ru, en, rx in cats:
            rows = groups[key]
            if not rows:
                continue
            name = ru if lang == 'ru' else en
            head, _, desc = name.partition(' — ')
            lines += [f'<a id="{key}"></a>', f'## {head}', '']
            if desc:
                lines += [desc, '']
            lines += ['| Документ | Заголовок |' if lang == 'ru' else '| Document | Title |', '|---|---|']
            for rel, t in rows:
                lines.append(f'| [{Path(rel).name}]({rel.replace(" ", "%20")}) | {t} |')
            lines.append('')
        fn = f'{out_name}.ru.md' if lang == 'ru' else f'{out_name}.md'
        (root / fn).write_text('\n'.join(lines), encoding='utf-8')
    print(repo, total, {k: len(v) for k, v in groups.items()})


W = 'workspace-2026-12-16'
build('z50-qemu-emulator', [(W, '*.md'), (W + '/docs', '**/*.md'), ('.', 'UPDATE-*.md')], [
 ('start', 'С чего начать — назначение эмулятора, покрытие периферии, текущее ТЗ и правила работы',
           'Start here — purpose, peripheral coverage, the current spec and the working rules',
  r'(README-AI|TZ-EMULATOR-RU|EMULATOR-COVERAGE|docs/INDEX-RU|docs/emulator-README|^AGENTS|UPDATE-|README-RU\.md$|EMULATOR-KIT)'),
 ('s158', 'Этапы S158–S170: загрузка, меню, первые MOV — автономная загрузка, MCU, интерактивное MENU, запись MOV реальной прошивкой, модель MIPU LUT',
          'Stages S158–S170: boot, menu, first MOV — standalone boot, MCU, interactive MENU, MOV recorded by the real firmware, MIPU LUT model',
  r'^workspace-2026-12-16/S1(5\d|6\d|70)-'),
 ('s174', 'Этапы S174–S191: объектив, FTZ, Live View, запись — виртуальный объектив и FTZ, Live View, виртуальная SD, IIP, 4K25 и Open Gate в QEMU',
          'Stages S174–S191: lens, FTZ, Live View, recording — virtual lens and FTZ, Live View, virtual SD, IIP, 4K25 and Open Gate in QEMU',
  r'^workspace-2026-12-16/S1(7[4-9]|8\d|9[01])-'),
 ('s193', 'Этапы S193–S213: Open Gate 3840/4176, память, битрейт — охват кадра, Guard, 4176×2784, буферы, управление битрейтом на камере',
          'Stages S193–S213: Open Gate 3840/4176, memory, bitrate — frame coverage, Guard, 4176×2784, buffers, bitrate control on the camera',
  r'^workspace-2026-12-16/S(19[3-9]|20\d|21[0-3])-'),
 ('s214', 'Этапы S214–S230: тайминги 4176/UHD 40p и 4096 — повторы кадров, ожидание Y/UV, замеры штатного 4K30, ранняя остановка 4096×2560',
          'Stages S214–S230: 4176/UHD 40p timing and 4096 — frame repeats, Y/UV waits, stock 4K30 measurements, early stop at 4096×2560',
  r'^workspace-2026-12-16/S2(1[4-9]|2\d|30)-'),
 ('s231', 'Этапы S231 и далее — новые отчёты этапов (создаются tools/new_doc.py stage)',
          'Stages S231 onwards — new stage reports (created by tools/new_doc.py stage)',
  r'/S(23[1-9]|2[4-9]\d|[3-9]\d\d)-'),
 ('tz', 'ТЗ и история версий эмулятора — технические задания v2…v10, v10/v11, проверки',
        'Specs and version history — specs v2…v10, v10/v11 integration and checks',
  r'(TZ-|EMULATOR-TZ|V10-|V11-|EMULATOR-V11|VERIFICATION-LOCAL|S79-CAMERA|DIAG-S28)'),
 ('fw', 'Устройство прошивки и видеотракта — атлас EG, ОС T-Kernel, видеотракт, IMP, руководство по модификации, чертёж реконструкции',
        'Firmware and video path internals — EG atlas, T-Kernel OS, video path, IMP, modification manual, reconstruction blueprint',
  r'(FIRMWARE-AND-EMULATOR|firmware-atlas|IMP-2000|EG-ATLAS|Z50-FIRMWARE-MANUAL|RECONSTRUCTION-BLUEPRINT|TKERNEL|tkernel-library|slot-map|POWER-INPUT|GRID-ANALYSIS)'),
 ('og', 'Open Gate: исследования S109–S143 — сессии, ТЗ S121, сводка опытов S1–S108, дорожная карта open gate',
        'Open Gate research S109–S143 — sessions, spec S121, experiments S1–S108 digest, open gate roadmap',
  r'(OPEN-GATE|research/S1\d\d|EXPERIMENTS-S1|SESSION-FINAL)'),
 ('usb', 'USB/PTP-отладчик — отладка по USB, живые параметры тракта',
         'USB/PTP debugger — USB debugging, live video path parameters',
  r'(PTP-|USB-)'),
 ('apps', 'Приложения, звук, Bluetooth — платформа NKA, звуковой стек, BT-геймпад',
          'Apps, audio, Bluetooth — NKA platform, audio stack, BT gamepad',
  r'(APPS-PLATFORM|AUDIO-STACK|BT-GAMEPAD|BACKUP-README)'),
 ('ext', 'Внешние источники и обзоры — GitHub-поиск, чужие проекты, docx-документы, firewere, Ghidra',
         'External sources and reviews — GitHub scans, other projects, docx reviews, firewere, Ghidra',
  r'.'),
], 'Документы эмулятора QEMU Nikon Z50: снимок рабочей папки на 16.12.2026 ([workspace-2026-12-16](workspace-2026-12-16/)). '
   'Инструкция по запуску — [GUIDE.ru.md](GUIDE.ru.md).',
   'Documents of the Nikon Z50 QEMU emulator: snapshot of the workspace as of 2026-12-16 ([workspace-2026-12-16](workspace-2026-12-16/)). '
   'How to run it — [GUIDE.md](GUIDE.md).')

build('z50-open-gate', [('docs/dec2026', '*.md'), ('tools', '*/README.ru.md'), ('tools', 's[0-9]*/*.md'), ('.', 'UPDATE-*.md')], [
 ('state', 'Итоги и передачи работы — полное состояние, планы, передачи следующему исполнителю',
           'State and handoffs — full state, plans, handoffs to the next engineer',
  r'(01-OPEN|06-FULL|08-HANDOFF|15-Z50-HANDOFF|22-Z50-HANDOFF|29-Z50-HANDOFF|UPDATE-)'),
 ('cam', 'Результаты на камере (S228–S238) — 3984/4096/4224, очередь IIP, 4096×2304 25p на WV',
         'Camera results (S228–S238) — 3984/4096/4224, IIP backlog, 4096×2304 25p on WV',
  r'(18-Z50|19-Z50|23-Z50|26-Z50|30-Z50)'),
 ('4176', '4176×2784 и UHD 40p — пересмотр, аудит штатной прошивки, прогнозы',
          '4176×2784 and UHD 40p — re-examination, stock firmware audit, forecasts',
  r'(16-Z50|17-Z50)'),
 ('limits', 'Пределы ширины и M10V — FRECT, граница 256 макроблоков, две ширины в IDR',
            'Width limits and M10V — FRECT, the 256-macroblock boundary, two widths in one IDR',
  r'(19c|19d|19e)'),
 ('og30', 'OG30 (3216×2160 30p) из меню — кольцо буферов, XD/XE, история и результат XF',
          'OG30 (3216×2160 30p) from the menu — buffer ring, XD/XE, history and the XF result',
  r'(28-Z50|32-Z50)'),
 ('other', 'Другие камеры и внешние источники — Sony ZV-E10/ZV-E1, Sigma fp, Z8/Z6III, ArcaneLantern, GitHub',
           'Other cameras and external sources — Sony ZV-E10/ZV-E1, Sigma fp, Z8/Z6III, ArcaneLantern, GitHub',
  r'(04-GITHUB|07-EXTERNAL|12-SONY|19a|19b)'),
 ('emu', 'Эмулятор и разгон — апгрейды эмулятора, инженерный журнал S168–S169, аудит разгона',
         'Emulator and overclocking — emulator upgrades, engineering log S168–S169, overclocking audit',
  r'(03-EMULATOR|05-EMULATOR|13-Z50)'),
 ('new', 'Новые документы (№33 и далее) — передачи и испытания после 16.12',
         'New documents (No. 33 onwards) — handoffs and tests after Dec 16',
  r'docs/dec2026/(3[3-9]|[4-9]\d)-'),
 ('tools', 'Инструменты — живые USB-инструменты, раунды, сценарии S172–S174',
           'Tools — live USB tools, research rounds, S172–S174 scripts',
  r'.'),
], 'Документы Open Gate после 07.12.2026. Ранние документы репозитория — в [docs/](docs/). Как снимать — [GUIDE.ru.md](GUIDE.ru.md).',
   'Open Gate documents after 2026-12-07. Earlier repository documents are in [docs/](docs/). How to shoot — [GUIDE.md](GUIDE.md).')

L3 = 'research-2026-12/linux3/docs'
build('z50-linux', [('.', 'EARLY*.md'), (L3, '*.md'), ('research-2026-12/linux3', 'README-RU.md'), ('docs/dec2026', '*.md'),
                    ('src-linux4-v32', '*.md'), ('src-linux4-stageB2', '*.md'), ('src-linux4-stageB', '*.md'),
                    ('research-2026-12/linux2-r103', 'README-RU.md'), ('.', 'UPDATE-*.md')], [
 ('rel', 'Сборки и обновления — README деревьев v32, 33B, 33B.2, линия обновлений 27…32, r103',
         'Builds and updates — READMEs of the v32, 33B, 33B.2 trees, update line 27…32, r103',
  r'(src-linux4|linux2-r103|UPDATE-|linux3/README)'),
 ('audio', 'Звук — WM8962 через SIO6, штатный аудиотракт, передача 31',
           'Sound — WM8962 via SIO6, the stock audio path, handoff 31',
  r'(AUDIO|30-AUDIO|31-HANDOFF|21-EARLY1)'),
 ('perf', 'Скорость, 4K и железо — ускорение, 4K-воспроизведение, карта SoC, IIP, такты',
          'Speed, 4K and hardware — speed-up, 4K playback, SoC map, IIP, clocks',
  r'(01-LINUX|02-4K|03-SOC|06-IIP|07-HANDOFF|08-HANDOFF|10-LIVE)'),
 ('log', 'Журнал экспериментов и источники — проверенные факты, тупики, чужие исходники',
         'Experiment log and sources — verified facts, dead ends, third-party sources',
  r'(04-EXPERIMENT|05-SOURCES)'),
 ('v4', 'Линия v3d/v4 (12–13.12) — загрузка, CRC, SD, рабочий стол, касания, сеть, плеер, 4K-банки',
        'v3d/v4 line (Dec 12–13) — boot, CRC, SD, desktop, touch, network, player, 4K banks',
  r'(09-BOOT|1[1-9]-V4|20-V4Z|23-BUILD)'),
 ('new', 'Новые документы Linux (№33 и далее) — передачи и испытания после 16.12',
         'New Linux documents (No. 33 onwards) — handoffs and tests after Dec 16',
  r'docs/dec2026/(3[3-9]|[4-9]\d)-'),
 ('retro', 'Ретро-эмуляторы и питание — NES/SNES/Sega, геймпад, выключение через EX-MCU',
           'Retro emulators and power — NES/SNES/Sega, gamepad, power-off via EX-MCU',
  r'.'),
], 'Документы Linux на Nikon Z50 после 07.12.2026. Ранние документы — в [docs/](docs/). Установка — [GUIDE.ru.md](GUIDE.ru.md).',
   'Linux-on-Z50 documents after 2026-12-07. Earlier documents are in [docs/](docs/). Installation — [GUIDE.md](GUIDE.md).')

build('z50-sd-mods', [('.', 'YA*.md'), ('experiments/ya-isp', 'README*.md'), ('docs', '*.md'), ('builds', '*/*.md')], [
 ('ya', 'YA — сборка и проверка Picture Control', 'YA — build and Picture Control tests', r'^(?:YA[.]|experiments/ya-isp/)'),
 ('lut', 'Теория LUT/LOG — настоящие многобитные LUT, карта LUT/LOG/View Assist, путь цвета (WW)',
         'LUT/LOG theory — real multibit LUTs, LUT/LOG/View Assist map, colour path (WW)',
  r'(02-REAL|09-Z50|25-Z50)'),
 ('handoff', 'Передачи работы и результаты на камере — SD MOD 1.2, WS-handoff, WS на камере, после WY, XF/WV',
             'Handoffs and camera results — SD MOD 1.2, WS handoff, WS on the camera, after WY, XF/WV',
  r'^docs/(?!3[3-6]-)'),
 ('api', 'Формат дополнений и API — MOD API 1, библиотека пакетов, переключатели',
         'Add-on format and API — MOD API 1, package library, switches',
  r'(API-RU|LIBRARY-RU|SETTINGS-RU)'),
 ('proto', 'Прототипы (14–15.12) — sd-menu, 3D, live, rec, mod',
           'Prototypes (Dec 14–15) — sd-menu, 3D, live, rec, mod',
  r'builds/sd-menu(-3d|-live|-rec|-mod)?/'),
 ('w', 'Сборки WO…WZ — README и отчёты каждой сборки',
       'Builds WO…WZ — README and reports of each build',
  r'builds/sd-menu-w'),
 ('xz', 'XM Play 4 и XN…XZ — переходы, меню и калибровка', 'XM Play 4 and XN…XZ — transitions, menus and calibration',
  r'builds/sd-menu-x(m-play4|[n-z])/|^docs/3[3-6]-'),
 ('x', 'Сборки XA…XM — README, USB-диагностика OG30, PLAY DEBUG',
       'Builds XA…XM — README, OG30 USB diagnostics, PLAY DEBUG',
  r'.'),
], 'Документы ветки SD-дополнений и LUT. Пользовательская инструкция — [GUIDE.ru.md](GUIDE.ru.md), сборка прошивки — [FIRMWARE-BUILD.ru.md](FIRMWARE-BUILD.ru.md).',
   'Documents of the SD add-on and LUT line. User guide — [GUIDE.md](GUIDE.md), building firmware — [FIRMWARE-BUILD.md](FIRMWARE-BUILD.md).')

M = 'mv10-workspace'
build('z50-firmware-re', [(M, '*.md'), (M + '/docs', '*.md')], [
 ('dev', 'Разработка — справочник разработчика, приложения NKA, правки прошивки, тулбокс реверса, внешние находки',
         'Development — developer reference, NKA apps, firmware edits, RE toolbox, external findings',
  r'(DEV-GUIDE|GUIDE-NEW|07-APPS|37-RE-TOOLBOX|06-EXTERNAL|14-REVIEW)'),
 ('hw', 'Железо EXPEED 6 — пределы, ARM926, память, EX-MCU, кодер, патенты, похожие SoC',
        'EXPEED 6 hardware — limits, ARM926, memory pools, EX-MCU, encoder, patents, similar SoCs',
  r'(01-HARDWARE|05-ARM926|REPORT-EXPEED6|12-MEMORY|18-EXMCU|09-ENCODER|30-PATENTS|49-SIMILAR|47-SOCIONEXT|31-AF)'),
 ('og', 'Open Gate и PDAF — пределы, высокий кадр без мусорных строк, досье PDAF',
        'Open Gate and PDAF — limits, tall frame without garbage rows, PDAF dossier',
  r'(02-OPEN|25-OPEN|29-PDAF|34-OPEN)'),
 ('lut', 'LUT и Log — LUT в прошивке, LUTLAB, плагины, 10 бит',
         'LUT and Log — LUT in firmware, LUTLAB, plug-ins, 10-bit',
  r'(03-LUT|11-LUT|14-LUT)'),
 ('usb', 'USB — возможности USB, VDLAB, «код 43» в Linux (раунды r25…r44)',
         'USB — USB capabilities, VDLAB, "code 43" under Linux (rounds r25…r44)',
  r'(04-USB|10-VDLAB|3[689]-USB|4[0-5]-USB|42-USB)'),
 ('linux', 'Linux, SAPP, LCD — загрузка с карты, аудит SAPP, ЖК под Linux, идеи',
           'Linux, SAPP, LCD — card boot, SAPP audit, LCD under Linux, ideas',
  r'(08-HWPROBE|13-OC|16-LINUX|17-SAPP|20-SAPP|22-LINUX|23-LINUX|35-Z50|46-LCD|48-LCD)'),
 ('emu', 'Эмулятор — аудит, цепочка включения, соседи с GitHub, co-sim EX-MCU',
         'Emulator — audit, power-on chain, GitHub neighbours, EX-MCU co-simulation',
  r'(15-EMULATOR|21-EMULATOR|24-GITHUB|33-EXMCU)'),
 ('rec', 'Восстановление и подпись — кирпич, лестница восстановления, подпись контейнера',
         'Recovery and signing — brick diagnosis, recovery ladder, container signing',
  r'(19-BRICK|32-SAPP)'),
 ('misc', 'Bluetooth, геймпад, итоги — стенд ARM926 BT, 8BitDo, итог 20.11',
          'Bluetooth, gamepad, summaries — ARM926 BT bench, 8BitDo, summary of Nov 20',
  r'.'),
], 'Документы рабочей папки mv10 ([mv10-workspace](mv10-workspace/)). Сборка прошивки — [../z50-sd-mods/FIRMWARE-BUILD.ru.md](../z50-sd-mods/FIRMWARE-BUILD.ru.md).',
   'Documents of the mv10 workspace ([mv10-workspace](mv10-workspace/)). Building firmware — [../z50-sd-mods/FIRMWARE-BUILD.md](../z50-sd-mods/FIRMWARE-BUILD.md).')
