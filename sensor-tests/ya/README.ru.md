# SENSOR PLUS · Z50 C2.60 YA

[Замеры](../README.ru.md) · [Следующие тесты](../NEXT.ru.md) · [Главная](../../README.ru.md) · [English](README.md)

[Приложение](plus.c) читает только 24 записи и восемь блоков. При несовпадении повторного чтения оно прекращает работу до сохранения. [Сборщик](build_plus.py) проверяет SHA-256 кода того запуска, который владелец подтвердил на одной физической Z50. Команды работают на ПК во временной папке и не устанавливают приложение. Не используйте адреса YA на другой прошивке.

Нужны Python 3.12 и [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) с arm-none-eabi-gcc в PATH. Эталон собран xPack GNU Arm 15.2.1-1.1. При другом компиляторе байты могут отличаться. Только для последней команды нужен [локально собранный YA](https://github.com/n510z/z50-sd-mods/blob/main/README.ru.md) в private. Для [простого сравнения](../README.ru.md) компилятор и прошивка не нужны.

### Windows PowerShell

```powershell
py -3.12 sensor-tests/ya/build_plus.py
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install unicorn==2.1.4
.\.venv\Scripts\python.exe sensor-tests/ya/check_plus.py private/EG1630YA.BIN
```

### macOS

```sh
python3.12 sensor-tests/ya/build_plus.py
python3.12 -m venv .venv
.venv/bin/python -m pip install unicorn==2.1.4
.venv/bin/python sensor-tests/ya/check_plus.py private/EG1630YA.BIN
```

[13 тестов ARM](check_plus.py) используют функцию копирования из YA, публичные строки S22, искусственную калибровку и имитацию файловой системы. Проверяются успешный запуск, занятый номер, видеорежим, занятость, неверная разметка, остановка, нехватка памяти, неверная геометрия, короткая запись, ошибка открытия, изменение между чтениями, отмена во время копирования и все 99 занятых номеров. Каждая строка должна начинаться с PASS. Третий банк в эмуляторе не отображён. Windows проверена локально, команды macOS даны для повторения.

[Разборщик SNP1](extract_plus.py) сохраняет частные данные. Запускайте его только из своей локальной папки вне репозитория. Для обезличенного сравнения достаточно [compare.py](../compare.py).
