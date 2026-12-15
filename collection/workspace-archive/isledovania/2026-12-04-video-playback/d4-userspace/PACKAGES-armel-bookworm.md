# D4: медиа-набор Debian bookworm armel (проверено packages.debian.org 2026-12-04)

Пометки: размер = скачивание / установленный (страница пакета armel). Всё присутствует в armel, кроме отмеченного.

## Плеер и декодеры
| Пакет | Версия | Размер | Зачем |
|---|---|---|---|
| mpv | 0.35.1-4 | 1 053 кБ / 2 886 кБ | плеер; `--hwdec=v4l2m2m-copy --vo=x11` (или `--vo=drm` после мини-DRM); встроенный yt-dlp-хук (lua) |
| ffmpeg | 7:5.1.9-0+deb12u1 | 1 766 кБ / 2 340 кБ | CLI-проверка декодеров; h264_v4l2m2m включён в сборке (v4l2_m2m в autodetect) |
| libavcodec59 и др. | 7:5.1.x | ~7-10 МБ суммарно установленных [Г, оценка по составу] | библиотеки ffmpeg для mpv/ffplay |

## GStreamer
| Пакет | Версия | Размер | Зачем |
|---|---|---|---|
| gstreamer1.0-plugins-base | 1.22.0-3+deb12u6 | 673 кБ / 2 271 кБ | демультиплексоры частично, видеоconvert, аудиоconvert |
| gstreamer1.0-plugins-good | 1.22.0-5+deb12u3 | 2 008 кБ / 7 257 кБ | **v4l2h264dec** (stateful), qtdemux, matroskademux, h264parse, queue2 |
| gstreamer1.0-plugins-bad | 1.22.0-4+deb12u7 | 2 502 кБ / 9 136 кБ | **kmssink**, v4l2codecs (stateless v4l2h264sldec — не нужен для stateful), dep libdrm2 |
| gstreamer1.0-libav | 1.22.0-2 | 94 кБ / 256 кБ | avdec_h264 (софт-фолбэк) |
| gstreamer1.0-tools | 1.22.0 | ~100 кБ [Г] | gst-launch-1.0 для тестов |
| gstreamer1.0-alsa | 1.22.0 | мал [Г] | вывод звука после ALSA-порта |

## DRM/KMS (для варианта «видеокарта» (б))
| Пакет | Версия | Размер | Зачем |
|---|---|---|---|
| libdrm2 | 2.4.114-1+b1 | 33 кБ / 112 кБ | kmssink, mpv vo=drm, weston |
| libdrm-dev | 2.4.114-1 | ~200 кБ [Г] | сборка нашего userspace |
| weston | 10.0.1-1 | 703 кБ / 4 986 кБ | Wayland-композитор с pixman-рендером (без GPU), только после DRM |

## YouTube-клиент
| Пакет | Версия | Размер | Заметка |
|---|---|---|---|
| yt-dlp (bookworm) | 2023.03.04-1 (arch all) | ~3 МБ [Г] | НЕ использовать: экстракторы YouTube протухли (2023) |
| yt-dlp (pip, свежий) | 2026.11.23 | ~15-25 МБ с зависимостями [Г] | требует JS-рантайм (yt-dlp-ejs): deno/node/bun/quickjs; deno по умолчанию |
| quickjs | в bookworm НЕТ | — | единственный реалистичный rантайм на armel (чистый C, кросс-сборка тривиальна, ~1-2 МБ) |
| deno / node | на armel НЕТ (deno: только x86_64/aarch64; официальные node-бинарники armv7l = armhf ABI) | — | не запускаются у нас |

## Что НЕДОСТУПНО в bookworm armel (проверено)
- chromium, firefox-esr, midori, qt6webengine (только armhf+); quickjs; weston — доступен, но требует DRM-драйвер.
- Готового v4l2h264dec-драйвера Milbeaut не существует ни в Debian, ни в mainline (пишем свой — задача D1).

## Итог по месту (установленный объём, [Г] оценка)
- Минимум для «локальный MP4 + звук позже»: mpv + ffmpeg-libs ≈ 12-18 МБ.
- GStreamer-набор: ≈ 20-25 МБ.
- YouTube-клиент (python-зависимости + quickjs): ≈ 20-30 МБ.
- Итого «полный медиа-набор»: ≈ 60-80 МБ установленных; при скорости карты 3-5,5 МБ/с — 15-30 с на чтение слоя; разумно запечь в squashfs, а не ставить по месту.

## Порядок установки
1. Ядро r99 с опциями V4L2 M2M + dma-buf + CMA (см. [REPORT-RU.md](REPORT-RU.md) §5).
2. ffmpeg + mpv (проверка декодера: `ffmpeg -decoders | grep v4l2m2m`; `gst-inspect-1.0 v4l2h264dec`).
3. GStreamer base/good (+bad для kmssink позже).
4. Тест локального файла: `gst-launch-1.0 filesrc ! qtdemux ! h264parse ! v4l2h264dec ! видео-sink` / `mpv --hwdec=v4l2m2m-copy файл`.
5. Звук — после ALSA-порта (§3 отчёта); до того играть без звука.
6. yt-dlp — только вместе с QuickJS или через внешний сервер.
