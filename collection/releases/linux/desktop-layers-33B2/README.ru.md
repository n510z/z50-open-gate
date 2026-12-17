# Слои Linux 33B.2 + RETRO3

> Архивная документация. Ссылки на неопубликованные сборки заменены именами файлов.

[English](README.md) · [SHA-256](SHA256.txt) · [Установка](https://github.com/n510z/z50-linux/blob/main/GUIDE.ru.md)

[Готовый комплект из 11 файлов](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) · [Проверка и пересборка](https://github.com/n510z/z50-linux/blob/main/README.ru.md)

Оба файла берутся из `linux4-stageB2/runs/v3d/release`. Размеры и SHA-256 сверены с `etc/z50-desktop/{image,media}.{bytes,sha256}` в INITRD.GZ и [манифестом SDK](../build-kit-stageB2/kit/sha256.json).

- `DESK3D.SFS` (303 878 144 байта) нужен для запуска рабочего стола. [Функция запуска](https://github.com/n510z/z50-linux/blob/main/src-linux4-stageB2/initrd-src/xdesktop_linux.go#L603) при отсутствии и файла, и старых нумерованных частей выдаёт `desktop layer absent`.
- `MEDIA3D.SFS` (114 307 072 байта) содержит слой приложений. [Загрузчик](https://github.com/n510z/z50-linux/blob/main/src-linux4-stageB2/initrd-src/xdesktop_linux.go#L535) допускает его отсутствие и запускает рабочий стол без этого слоя.

В комплект не входят образы пользовательского профиля и Bluetooth, игры и сохранения. QEMU использует отдельный тестовый HOME95.IMG. Работа на чистой карте после холодного включения физической Z50 требует проверки.
