# S229. Что дают Sigma fp, Nikon Z8 и Z6III, Ricoh GR IV для Open Gate на Z50

15 декабря 2026 г. Анализ открытых реализаций и отдельный тест WI C2.60 на ПК. Для этого сравнения камеру не подключали, частоты не меняли. Сторонний код читали как текст.

**Основной вывод.** У Sigma fp действительно есть отдельная настройка числа колонок опорной области кодировщика с вариантом 120 колонок. Для Z50 это была проверяемая версия границы 3840. В проверенном пути настройки AVC оригинальной WI обращений по тем же смещениям нет. В изученных примерах не нашлось подтверждённой записи 4100+ по ширине с полным полем 3:2 на таком же тракте EXPEED 6 → AVC. Оснований назначить частоту CPU, DDR или кодировщика причиной сбоя 3968c эти источники не дают.

## Что измерено на WI Z50

Офлайн выполнены [формирование очереди и проверка класса STOP](../../tools/s174-tools/s229_mesh.py) с дополнительным наблюдением за [потребителем AVC](../../tools/s174-tools/s227_offset.py#L15-L73). SHA-256 исходного `EG1630WI.BIN` равен `11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180`. Использованы восемь слов `movie_cfg` из [дампа Guard](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/guard72/during.json). В тесте подставлены очередь из трёх пар Y/UV, выделение памяти и часть функций ОС. Второй опорный адрес перенесён в копии WI. Параметры битрейта в тесте потребителя фиксированы, результаты описывают геометрию. Регистры в Unicorn представлены памятью. Тест не выполняет DMA и не измеряет разгон или скорость.

По каждому профилю наблюдались 125 записей по 32 бита и два чтения в диапазоне от `0x24070000` до `0x24071FFF`. Адреса и разрядность операций записи совпали по порядку, в том числе при повторном программировании триплета. Перечислены смещения с отличиями значений относительно Guard.

| Профиль | X, шаг в байтах | +E00 | +E04 | +C80, макроблоки | +480 | Все отличия от Guard |
|---|---|---|---|---|---|---|
| [3840×2560](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/guard-replay.json) | 128, 3984 | 8F00 | A00 | 9600 | 40000F90 | базовый |
| [3968×2560](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/3968c-replay.json) | 0, 3984 | 8F80 | A00 | 9B00 | 40000F90 | 43C, C80, E00 |
| [4224×2816](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/4224g-replay.json) | 128, 4368 | 9080 | B00 | B580 | 40001110 | 43C, 480, C80, E00, E04 |

Ширина, высота, число макроблоков и шаг в таблице записаны шестнадцатерично, кроме столбца X и шага в байтах. По `+43C` передаются адреса плоскостей. Изменение `X` со 128 на 0 сдвигает каждый из шести указателей на −128 байт. Поэтому 3968c изменяет сразу несколько условий по сравнению с Guard. Прямая запись всех 46 464 макроблоков для 4224×2816 подтверждает расчёт WI. Обработку этой ширины физическим кодировщиком опыт не устанавливает.

### Проверка версии о 120 колонках

В [разборе fp-codec-lab](https://github.com/charlatanshost/fp-codec-lab/blob/2f0c003f42ea4f60d9c2365e16429c2358b1f607/codec-driver-map/README.md#L75-L100) у Sigma fp 5.02 описан видеокодек на базе `0x300C0000`. Для входа у него есть `+26C` с расчётом через ширину в макроблоках. Для рабочей области `+264` может принимать фиксированное значение 40, 60, 120 либо округлённую вверх ширину в единицах по 32 пикселя. Отсюда гипотеза о границе 120 × 32 = 3840. В близком [исследовании fpSup](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/projects/sensorlab-imx410/tools/mov_encoder_research.py#L262-L282) выбор режима, уровень AVC, бюджет блоков и размеры буферов вычисляются разными функциями.

При проверке Z50 не было чтений или записей по `+264` и `+26C`. Ни одно записанное слово не равно 120. Поэтому прямой перенос этого механизма Sigma в проверенный участок Nikon не подтверждается. Возможность отличающегося битового поля или внутренней границы в аппаратуре сохраняется.

Аналогичная константа 120 в [H.264 из qemu-expeed](https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/expeed6_h264.c#L69-L72) имеет другую единицу. Это 120 × 16 = 1920 для [фиксированного SPS FHD](https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/expeed6_h264.c#L140-L166) на конкретной ревизии. В модели IIP полезнее [описание ячейки из 40 байт](https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/iip_model.h#L50-L61). Там координаты четырёх углов измеряются в 1/256 пикселя. [Модель суммирует размеры ячеек](https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/iip_model.c#L269-L289), в то время как WI Z50 в ветке видео отдельно рассчитывает хвост по высоте. Одного числа колонок FRECT для определения ширины недостаточно.

## Что реально снимают другие камеры

* **Sigma fp.** У [производителя](https://www.sigma-global.com/en/cameras/fp/?tab=support) CinemaDNG и MOV/H.264 разделены. 4096×2160 помечено как RAW на выходе. Описание [релиза Res-Custom](https://www.cined.com/sigma-fp-fpsup-mods-add-og4k-open-gate-lossless-cinemadng-gyroflow-data-raw-monitoring/) указывает 3840×2560 из полного поля в CinemaDNG. В [отдельном экспериментальном ядре OG4K-4000](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/fpSup/opengate/og4k/README.md#L1-L21) предусмотрены 4016×2676 RAW12 и активное поле 4000×2666, пока только офлайн. Код [согласует восемь полей](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/fpSup/opengate/og4k/core.S#L254-L264), включая повторный размер растра, кадрирование и два коэффициента масштабирования. Нельзя объединять эти два результата в один.
* **Sigma fp у lachgil.** Из [таблицы режимов](https://github.com/lachgil/sigma-fp-lab/blob/9987fb22d74f52688917156380d6d4238a9e638a/README.md#L34-L58) видно, что 4176×2174 M6 берёт только 69% ширины и 54% высоты. В M130 3968×2640 охват составляет около 65% по ширине. Полный кадр M117 с биннингом 2×2 имеет 3032×2012. У M130 [запись на SSD длилась две минуты при 23,976 кадра/с, около пяти секунд при 29,97](https://github.com/lachgil/sigma-fp-lab/blob/9987fb22d74f52688917156380d6d4238a9e638a/docs/modes/results.md#L16-L43). Там накопитель уже принимал сотни МБ/с до остановки. Для 3968c Z50 при нуле готовых кадров ограничение карты этим примером не подтверждается.
* **Sigma fp L.** Вариант [CineMod 3.02](https://github.com/gueipul/sigma-fp-l-opengate-cinemod/blob/2a87c0a8efe45b3ada01fc3d0e5358b779d68eba/README.md#L135-L140) использует свой сенсорный режим с биннингом 3×3 и независимо масштабирует окно дисплея. [Режим 3:2](https://github.com/gueipul/sigma-fp-l-opengate-cinemod/blob/2a87c0a8efe45b3ada01fc3d0e5358b779d68eba/README.md#L60-L64) относится к CinemaDNG около 3,2K.
* **Nikon Z8.** У 4,1K N-RAW 3:2 [сбой до REC и зависание при фокусировке](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/8ef50cbc30fce8a0633eed94e04a4a051d036e07/CHANGELOG.md#L20-L26) устранили, исправив преобразование координат автофокуса. Четыре плоскости оставались 1920×1080, а прямой и обратный пересчёт сохранял кадрирование 16:9. Прямоугольник доходил до строки 6022 при пределе 5520. [Исправление](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/8ef50cbc30fce8a0633eed94e04a4a051d036e07/z8opengate/fixes/hooks.S#L5-L18) использует 1920×1280 и отдельно меняет размер слота воспроизведения EVF. Это различные неисправности. AF здесь означает фокусировку. AFN в описании IIP Z50 — отдельный блок аффинного преобразования.
* **Nikon Z6III.** В [локальной версии](https://github.com/RdWing/z63patch/blob/7807aab42694227d0e7e5012d3b974272e7c266b/docs/features/open-gate.md#L65-L67) H.265 3:2 отсутствует. Проверен [более свежий отчёт автора](https://github.com/RdWing/z63patch/blob/bf6874f41c99c1d1951e4c993362d83a326ce40c/docs/features/h265-open-gate.md#L36-L51). В QEMU короткие файлы 3840×2560 и 4800×3200 закрывались с верными размерами. На камере при старте обоих вариантов зависало изображение. Для 4800×3200 у автора оставалось около 2 МБ расчётного запаса и 2 из 20 виртуальных запусков зависли после записи. Причина не установлена.
* **Ricoh GR IV.** [Код мода 3K для AVC](https://github.com/cqkking/ricoh-gr4-4k-mod/blob/9c751734ff3a5a35136774129ab034e8c8692992/src/video_4k/build_4k_v120_firmware.py#L272-L345) согласует размер слота, Y, UV, повторный блок параметров и число макроблоков 192 × 108 для 3072×1728. Это полезный список проверок для Nikon. Совпадение карт регистров не установлено.

## Почему для начала важнее геометрия

В [разборе MOV Sigma](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/projects/sensorlab-imx410/notes/MOV_DESIGN.md#L194-L219) неизвестная ширина может выбрать FHD, а новая высота при штатной ширине ведёт в аварийную ветвь выбора качества. Размер для live view, параметры записи, таймбаза и объём служебного буфера проходят разные проверки. [Пределы реального кодировщика](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/projects/sensorlab-imx410/notes/MOV_DESIGN.md#L257-L266) автор оставляет открытыми. Эти записи сверены с [новой ревизией fpSup](https://github.com/ijigen/fpSup/blob/4fa787df37331ef819c151037628bce3860419e0/projects/sensorlab-imx410/notes/MOV_DESIGN.md#L194-L219). У Nikon есть свой [пример выбора класса при STOP](../../tools/s174-tools/s228_class.py), но его корректность не проверяет процессы при старте.

На Sigma fp [особый режим канала включается выше 99 кадров/с](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/research/imaging-hw/notes/HIGH_FRAME_RATE_PATH.md#L8-L31). Там одновременно меняются ожидание аппаратных событий, перезагрузка DMA и разрешение тактов канала. [При 239,76 кадра/с в CinemaDNG 12 бит](https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/research/imaging-hw/notes/HIGH_FRAME_RATE_PATH.md#L55-L64) длительность до автоматической остановки выросла с 14,7 до 36–40 с. Это опыт с долей разрешённых тактов, который нельзя пересчитать в частоту AVC Z50 при 25 кадрах/с. В [модели CRG EXPEED 6](https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/expeed6_crg.c#L1-L25) собраны аналогии с GoPro, Stubby и Z9. В них нет физического измерения запаса частоты на этой Z50.

Для следующего разбора информативнее установить, завершилось ли первое задание IIP, какой размер и какой адрес Y/UV оно передало, какой потребитель забрал этот номер кадра и появился ли первый завершённый NAL. Разбирать задержки по частотам имеет смысл после сопоставления этих событий на заведомо исправной геометрии. Отдельно сверять края координат в предпросмотре и записи, поля AF и результирующий кадр на карте. Проверка по четырём ячейкам FRECT не исключает ошибки в середине сетки.

## Воспроизведение проверки MMIO на ПК

Нужны локальная WI, журнал Guard и окружение S229 с Unicorn и PyAV. В текущей машине PyAV установлен во временный каталог. Этот фрагмент только запускает локальную модель и печатает отличия.

```powershell
$env:PYTHONPATH="$env:TEMP\s229-deps"; Set-Location -LiteralPath Z:\proshivka\open+lut\s174-tools
@'
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
import s227_offset as avc
from s229_mesh import replay
from s198_refs import MMIO
class Trace(avc.Context):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.u.hook_add(UC_HOOK_MEM_WRITE,
            lambda _,acc,addr,n,v,data: wr.append((addr-MMIO,n,v)),
            begin=MMIO,end=MMIO+0x1fff)
        self.u.hook_add(UC_HOOK_MEM_READ,
            lambda _,acc,addr,n,v,data: rd.append((addr-MMIO,n)),
            begin=MMIO,end=MMIO+0x1fff)
avc.Context = Trace
base = None
for name in ("guard", "3968c", "4224g"):
    wr, rd = [], []
    report = replay(name)
    if base is None:
        base = wr
    assert [(r,n) for r,n,v in base] == [(r,n) for r,n,v in wr]
    assert all(q[0] not in (0x264,0x26c) for q in wr+rd)
    assert all(n == 4 and v != 120 for r,n,v in wr)
    vals = {r:v for r,n,v in wr}
    diff = sorted({hex(r) for (r,n,v),(_,_,prev) in zip(wr,base) if v != prev})
    print(name,len(wr),len(rd),[hex(vals[i]) for i in (0xe00,0xe04,0xc80,0x480)],diff)

'@ | python -B -
```
