"""pack.py ПАПКА : режет игру для Telegram (файл до 50 МБ). windows/SonMuhi_Windows_N.zip + sobrat_windows.bat, mac/SonMuhi_Mac_N.zip + sobrat_mac.command. Каждый архив открывается сам по себе."""
import sys, os, zlib, zipfile, hashlib
from multiprocessing import Pool
OUT = sys.argv[1]; B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build'); LIM = 47_000_000
def cuts(d):   # границы, при которых каждый кусок в сжатом виде меньше предела
    c = [0]; z = zlib.compressobj(6); n = 0
    for i in range(0, len(d), 1 << 20):
        n += len(z.compress(d[i:i + (1 << 20)])) + len(z.flush(zlib.Z_SYNC_FLUSH))
        if n > LIM: c.append(i); z = zlib.compressobj(6); n = len(z.compress(d[i:i + (1 << 20)]))
    return c + [len(d)]
def one(a):
    path, src, x, y, part = a
    with open(src, 'rb') as f: f.seek(x); d = f.read(y - x)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z: z.writestr(part, d)
    return os.path.basename(path), os.path.getsize(path)
BAT = r'''@echo off
chcp 65001 >nul
cd /d "%~dp0"
for %%i in (NUMS) do if not exist "SonMuhi_Windows_%%i*.zip" (
  echo Не хватает файла SonMuhi_Windows_%%i.zip. Скачайте все архивы в одну папку с этим скриптом.
  pause
  exit /b 1
)
echo Собираю игру, подождите минуту...
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; 1..COUNT | ForEach-Object { $z = Get-ChildItem ('SonMuhi_Windows_' + $_ + '*.zip') | Sort-Object LastWriteTime | Select-Object -Last 1; Expand-Archive -Force -LiteralPath $z.FullName -DestinationPath . }"
if errorlevel 1 goto bad
copy /b PARTS SonMuhi.exe >nul
if errorlevel 1 goto bad
del DELS
powershell -NoProfile -Command "if ((Get-FileHash SonMuhi.exe).Hash -ne 'HASH') { exit 1 }"
if errorlevel 1 goto bad
echo Готово. Игра: SonMuhi.exe. Архивы можно удалить.
pause
exit /b 0
:bad
echo Не получилось: какой-то архив скачался не полностью, не хватает места или игра сейчас запущена.
pause
exit /b 1
'''
SH = r'''#!/bin/bash
# Собирает «Сон мухи» для Mac из архивов, которые лежат рядом.
cd "$(dirname "$0")" || exit 1
for i in NUMS; do
  f=$(ls -t SonMuhi_Mac_$i*.zip 2>/dev/null | head -1)
  p=$(ls -t SonMuhi_mac.part$i 2>/dev/null | head -1)
  if [ -n "$f" ]; then unzip -oq "$f" || { echo "Архив $f повреждён, скачайте его заново."; exit 1; }
  elif [ -z "$p" ]; then echo "Не хватает файла SonMuhi_Mac_$i.zip. Скачайте все архивы в одну папку с этим скриптом."; exit 1; fi
done
echo "Собираю игру, подождите..."
cat PARTS > SonMuhi_mac_full.zip || exit 1
sum=$( (shasum -a 256 SonMuhi_mac_full.zip 2>/dev/null || sha256sum SonMuhi_mac_full.zip) | cut -d' ' -f1)
if [ "$sum" != "HASH" ]; then echo "Не получилось: какой-то архив скачался не полностью. Скачайте заново."; exit 1; fi
unzip -oq SonMuhi_mac_full.zip || exit 1
chmod +x "Son Muhi.app/Contents/MacOS/"*
rm -f DELS SonMuhi_mac_full.zip
echo "Готово. Игра: «Son Muhi» в этой папке."
'''
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for src, nm, part, tpl, script, sep, nl in ((f'{B}/SonMuhi.exe', 'Windows', 'SonMuhi.part', BAT, 'sobrat_windows.bat', '+', '\r\n'), (f'{B}/SonMuhi_mac.zip', 'Mac', 'SonMuhi_mac.part', SH, 'sobrat_mac.command', ' ', '\n')):
        d = open(src, 'rb').read(); c = cuts(d); n = len(c) - 1; h = hashlib.sha256(d).hexdigest(); P = [f'{part}{i}' for i in range(1, n + 1)]
        with Pool(4) as q: print(q.map(one, [(f'{OUT}/SonMuhi_{nm}_{i + 1}.zip', src, c[i], c[i + 1], P[i]) for i in range(n)]))
        t = tpl.replace('NUMS', ' '.join(map(str, range(1, n + 1)))).replace('COUNT', str(n)).replace('PARTS', sep.join(P)).replace('DELS', ' '.join(P)).replace('HASH', h.upper() if nm == 'Windows' else h); open(f'{OUT}/{script}', 'w', encoding='utf8', newline=nl).write(t)
