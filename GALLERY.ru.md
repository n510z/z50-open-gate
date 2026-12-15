# z50-open-gate · галерея: Open Gate в картинках

[English](GALLERY.md) · инструкция — [GUIDE.ru.md](GUIDE.ru.md)

Кадры и графики из опытов с полной высотой матрицы: что получилось, что ломалось и как это выглядело.

Метки: `[CAM]` — снято или измерено на камере, `[QEMU]` — настоящая прошивка в эмуляторе, `[UNI]` — настоящий ARM-код на стенде Unicorn/ПК, `[STATIC]` — расчёт, модель или макет без запуска. Картинки лежат в репозитории, здесь только ссылки на них.

## 1. `[CAM]` Битрейт 3840×2160 и 3840×2560

<img src="https://raw.githubusercontent.com/n510z/z50-qemu-emulator/main/workspace-2026-12-16/reports/s210-evidence/rate.png" width="640" alt="rate.png">

Битрейт H.264 в парах MOV с камеры: 3840×2160 29,97p и 3840×2560 25p. Частота и число кадров сохранены в обоих режимах (S210).

## 2. `[STATIC]` Карточка геометрии 3840×2560

<img src="images/og-geometry-card-k1-2997.png" width="640" alt="og-geometry-card-k1-2997.png">

Карточка геометрии K1 3840×2560 29,97p: окно сенсора, строки, макроблоки. Расчёт модели `og_geometry.py`; 29,97p на камере не проверялась.

## 3. `[STATIC]` Вся матрица для сравнения

<img src="images/og-geometry-card-full-matrix.png" width="640" alt="og-geometry-card-full-matrix.png">

Для сравнения — вся матрица 5568×3712 (фото, 3:2). Видеотракта на полную матрицу в прошивке нет.

## 4. `[CAM]` Тест энкодера на 2688 строк

<img src="images/encoder-enctest-2688-rows.jpg" width="640" alt="encoder-enctest-2688-rows.jpg">

Тест энкодера на 2688 строк: нижняя зелёная полоса — строки, в которые конвейер не дописал данные.

## 5. `[CAM]` Полоса мусора справа (S122)

<img src="images/raw/s122-lv-during-record-band.jpg" width="640" alt="s122-lv-during-record-band.jpg">

Live View во время записи на S122: справа полоса мусора — ширина окна не совпала с выходом ресайзера.

## 6. `[CAM]` S97, S98 и 1080p крупно

<img src="collection/figures/images/open-gate-compare/s98-camera-compare-s97-s98-1080p-wall.png" width="640" alt="s98-camera-compare-s97-s98-1080p-wall.png">

Стена крупно: S97 (3280×2160, фильтр 13/8, правая полоса), S98 (3840×2160, окно 26) и 1080p. Справа — рисунок по строкам, усиленный в 40 раз.

## 7. `[CAM]` Полоса PDAF-строк

<img src="images/og-pdaf-band-x30.png" width="640" alt="og-pdaf-band-x30.png">

Полоса фазовых (PDAF) строк, модуляция усилена в 30 раз (только диагностика). Режим 23,976p записывает без этой полосы.

## 8. `[STATIC]` Тоновые кривые LUT

<img src="images/lut-tones-curves.png" width="640" alt="lut-tones-curves.png">

Тоновые кривые LUT: STOCK, LOG10, LOG12, HASSEY — 8-битный код против ступеней экспозиции.

---

Ещё: `images/` (карточки 23,976p, LUT-симуляции), `images/raw/` (исходные кадры S115–S125 и тестов энкодера).
