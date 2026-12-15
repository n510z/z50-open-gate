# Nikon Z50 · Linux 33B.2 + RETRO3 с рабочим столом

[English](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)

[Комплект из 11 файлов](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) · [SHA-256 архива](ZIP-SHA256.txt) · [SHA-256 содержимого](SHA256.txt) · [Установка и откат](https://github.com/n510z/z50-linux/blob/main/GUIDE.ru.md)

К [девяти файлам](../Z50-Linux-33B2-RETRO3-FULL/SHA256.txt) добавлены [DESK3D.SFS и MEDIA3D.SFS](../desktop-layers-33B2/README.ru.md). Для подготовки в PowerShell из корня github2 выполните `py -3.12 -B z50-linux/build_retro3.py --restore`. [Пересборка RETRO3](https://github.com/n510z/z50-linux/blob/main/README.ru.md) использует готовую базу 33B.2. Метаданные ZIP могут меняться. Сравнивайте хеши распакованных файлов.

В комплект входят FCEUmm, Snes9x и PicoDrive. Приём PCM в QEMU не подтверждает качество звука и скорость игр на физической Z50. На камере есть отдельный результат [для SNES с временным pcm33](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md).
