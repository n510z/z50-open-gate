# PIPELINE-TRACES — сквозные сценарии EG Z50 («как всё вызывается»)

Пять главных трасс. Цепочки собраны из: callgraph (191 725 рёбер, 96.7%),
BOOT-SEQUENCE (задачи/IRQ), камерных сессий [К], блюпринта [S]/[Q]. Каждое
звено адресное — правится/дополняется через callgraph.json и WRITERS-MAP.

## 1. Бут (ядро → сервисы)

```
ROM вектор 0x10020000 (ARM)
  └─ ядро T-Kernel (вне EG) → main EG
      └─ регистратор сервисов 0x102f8904 (селектор групп 0x102f8a18)
          └─ модульные init'ы (34 задачи через task_create_helper 0x10172c6a,
             35 регистраций IRQ через int_register_helper 0x101aeea6):
             таблицы → docs/BOOT-SEQUENCE.md
      └─ mod_init_def_int_0x2016 0x102690b8:
             int_register_helper(0x84, 0x10268fd2)  IRQ 132
             int_register_helper(0x85, 0x10268e78)  IRQ 133
             int132_dispatcher 0x10268fd2 → ISR 0x10268efc → tk_set_flg(0xc1d36c40)
```

Порядок старта задач (кто первый — по приоритетам T_CTSK в init'ах, полная
таблица 34 входов в [BOOT-SEQUENCE.md](BOOT-SEQUENCE.md)). Группа 2 регистратора = PTP-операции
`0x11387fe0` [S/Q v10].

## 2. Старт LiveView (StartLV = 0x3)

```
PTP StartLV (0x9201) → операция в таблице 0x11387fe0
  └─ capture-сервис (модуль 101f) — блокер LV
      └─ конфигурация сенсора: 0x1011e0cc (request) → 0x1011b8e6 (колонка)
         → таблица 0x119a9f2e → копия записи 0x50 из блоба [0xc18faf34+0x14]+0x8d0
         → 0x100e4866 → 0x100d97bc (TG)
      └─ ресайзер: resizer_stage_dispatch 0x100c9254 (msg{type,area})
         → t1_select 0x10100efa / t2_select 0x10100f24
         → гейт T1[+8]==T2[+0x6e] → stage_dims_prepare 0x100cb018
         → стабы 0x100e3f36/44 → enable 0x20069f00 (биты 0/4)
      └─ диспетчер статуса 0x101165e0 (msg 0x41082800): битовая маска →
         таблица обработчиков RAM 0xc1806690..b8 (11 слотов)
```

Значения LV-пути — см. WRITERS-MAP (stride, dims, tiles).

## 3. Запись 4K (sensor → файл) [К imp-deep]

```
кадр: сенсор → ch8 0x2c0a0800 → TG 0x20061230 → RAW 0x20068500
  └─ IRQ 99 (RAW-пачки) → обработчик → буферы
  └─ resizer: ветка 4K дескриптора 0x101245da-e2 жёстко 6000/4000/2268
     (descriptor_stride_wh_write 0x101244aa — писатель stride/rows/width [К])
  └─ IMP (dual): imp_acquire 0x100e211a (msg 0x42180810)
     → imp_run 0x100e1718 (msg 0x42180804 start … 0x42180803 done /
        0x42180806 abort / 0x4218080b fatal)
        флаг-объекты: IMP0 0xc1d8811c, IMP1 0xc1d88288; маски 0xc0/0x110/0x120
        слоты out 0x82800000 шаг 0x11a8000, тайлы 736/736/720 [К]
  └─ кодер H.264 (0x24070e00=0x8000|W, 0x24070c80 MB) — finish =
     IRQ 106 + 4 миниатюры + event 0x40 [Q E2]
  └─ муксер MOV: mux_box_setter 0x102c237c (colr/pasp/nclc/tmcd боксы,
     ctx+0x4a0..4ac), шаблоны 0x10645906/0x10645969
  └─ файл: ftyp/moov/free/mdat@0x2c0000 → SD (write 0x102924fa)
```

Кадровый FSM: msg 0x4190008 на кадр; цикл статуса ISP 0x21/0x8/0x10/0x40
(бит 6 = конец кадра); in-flight 0xc261de14; FE FSM 0xc18db25c.

## 4. Плейбэк wide-клипа — механика бага П4 [К]

```
плеер выбирает путь превью → гейт ДЕБАГА ОТКРЫТ [К]
  └─ 3280-кадр гонится через ПРЕВЬЮ-путь ресайзера
      └─ НЕКООРДИНАЦИЯ: все регистры ресайзера = 0xE900000 (стопор S43),
         IMPы выключены
          └─ дисплей читает мусор буферов → зелень/фиолет [П наблюдение]
```

Точка патча (Путь B): диспетчер ступени/плеер — адреса через callgraph:
`0x100c9254` (dispatch), семейство `0x11dc*` (шаблоны прямоугольников
превью full 3984 / 1920 — WRITERS-MAP П1).

## 5. USB/PTP-сессия (наши отладочные каналы)

```
USB → PTP 0x94FD/FE/FF (таблица 0x11387fe0, суб-команды 161×0x1c @0x1138a154)
  └─ 0x94FF → сессия 0x10347bbc; lookup 0x10347d70 → 0x10328538
  └─ FEE0 bulk read (≤0x8000): whitelist RAM-окон; гейт = setting 0x158e==1 (D1A6)
  └─ FEE1 identity+gate; FEE2 4 слова; FEE3/FEE5/FEE6 записи
  └─ отправка 0x104198fc / приём 0x10419810 / ответ 0x1041998a
  └─ runtime-реестр сессий 0xc29250f4 (билдер 0x1032c024)
```

Z50-специфика: ops 90C0-90CF/9201-920F/9400-9464/9520-9533; remote recording
D1F0=1 → 0x920A/0x920B [К].

---

### Как проверять/обновлять трассы
- полные графы: `build/callgraph.json` (классы доверия в рёбрах);
- значения регистров: [`docs/WRITERS-MAP.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/writers-map.md) (кто пишет);
- задачи/IRQ: [`docs/BOOT-SEQUENCE.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/boot-sequence.md); сообщения: [`docs/MESSAGES.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/messages.md);
- регресс после правок: `verify.cmd` (ALL PASS) + `check_tree` 47 052/0.
