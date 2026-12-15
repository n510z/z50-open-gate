#!/usr/bin/env bash
# Тесты emurec.py исполнением (24.11.2026, v3): обычный и фрагментированный selftest, автовыход по --idle,
# аварийное завершение процесса (kill -9): с --segment закрытые части должны читаться; контроль без сегментов
# (один файл) должен быть нечитаем — это и есть причина появления --segment.
# Запуск: bash test_emurec.sh   — работает в локальном временном каталоге, результаты копируются рядом со скриптом.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d /c/Users/admin/AppData/Local/Temp/emurec-test-XXXXXX)"
cp "$HERE/emurec.py" "$T/emurec.py"
cd "$T" || exit 1
PY="python -I -X utf8"

PROD='
from PIL import Image, ImageDraw
import time, os, sys
name=sys.argv[1]; count=int(sys.argv[2]); period=float(sys.argv[3])
for i in range(count):
    im=Image.new("RGB",(640,360),(i*3%256,40,200)); ImageDraw.Draw(im).rectangle([0,0,60+i*6,80],fill=(255,255,0))
    im.save(name)            # как эмулятор: перезапись файла на месте
    time.sleep(period)
print("producer done", flush=True)
'

echo "== 1. selftest обычный"
$PY emurec.py --selftest 30 --out st-plain.mp4 | tail -n 1
echo "== 2. selftest фрагментированный"
$PY emurec.py --selftest 30 --frag --out st-frag.mp4 | tail -n 1

echo "== 3. --idle 1.5: рекордер запущен первым, источник даёт 10 кадров за 1.5 с и замолкает"
$PY emurec.py --watch idle.ppm --idle 1.5 --fps 10 --out idle.mp4 > idle.log 2>&1 &
REC=$!
sleep 1.5   # дать рекордеру закончить импорт библиотек, иначе первый кадр приходит раньше старта наблюдения
$PY -c "$PROD" idle.ppm 10 0.15
wait $REC
tail -n 1 idle.log

echo "== 4. kill -9 через 5 с, --segment 2 (источник: 80 кадров по 0.1 с)"
$PY emurec.py --watch kill.ppm --segment 2 --fps 10 --seconds 30 --out killed-seg.mp4 > killed-seg.log 2>&1 &
REC=$!
$PY -c "$PROD" kill.ppm 80 0.1 &
PROD_PID=$!
sleep 5
kill -9 $REC 2>/dev/null
wait $REC 2>/dev/null
wait $PROD_PID 2>/dev/null

echo "== 5. контроль: kill -9 через 5 с, без --segment"
$PY emurec.py --watch kill2.ppm --fps 10 --seconds 30 --out killed-plain.mp4 > killed-plain.log 2>&1 &
REC=$!
$PY -c "$PROD" kill2.ppm 80 0.1 &
PROD_PID=$!
sleep 5
kill -9 $REC 2>/dev/null
wait $REC 2>/dev/null
wait $PROD_PID 2>/dev/null

$PY - <<'EOF'
import av, os, glob
def check(f):
    try:
        c = av.open(f); s = c.streams.video[0]; n = 0
        for fr in c.decode(s): n += 1
        c.close()
        return True, f"READABLE: {n} frames, {os.path.getsize(f)} bytes"
    except Exception as e:
        return False, f"NOT READABLE ({type(e).__name__}), {os.path.getsize(f)} bytes"
res = {}
for f in ['idle.mp4', 'killed-seg.mp4'] + sorted(glob.glob('killed-seg-part*.mp4')) + ['killed-plain.mp4']:
    if os.path.exists(f):
        ok, msg = check(f); res[f] = (ok, msg); print(f"{f:26s}: {msg}")
    else:
        print(f"{f:26s}: (нет файла)")
parts_ok = [f for f in res if f.startswith('killed-seg') and res[f][0]]
idle_frames = int(res['idle.mp4'][1].split()[1]) if 'idle.mp4' in res and res['idle.mp4'][0] else 0
plain_ok = res.get('killed-plain.mp4', (True, ''))[0]
verdict = idle_frames >= 10 and len(parts_ok) >= 1 and not plain_ok
print('RESULT:', 'PASS' if verdict else 'FAIL',
      f"(idle: {idle_frames}/10 кадров; сегментов читается: {len(parts_ok)}; контроль без сегментов читается: {plain_ok})")
EOF
mkdir -p "$HERE/out/emurec-v3-tests"
cp -f idle.mp4 killed-seg*.mp4 killed-plain.mp4 "$HERE/out/emurec-v3-tests/" 2>/dev/null
echo "temp dir: $T"
