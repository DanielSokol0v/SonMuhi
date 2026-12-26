#!/bin/bash
# Собирает build/SonMuhi.exe (всё в одном файле). Запуск из Git Bash: bash tools/build_game.sh
cd "$(dirname "$0")/.."
"/f/SteamLibrary/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe" --headless --path . --export-release Windows build/SonMuhi.exe 2>&1 | grep -E "ERROR|rror:" | grep -vE "leaked|in use at exit|PagedAll"
ls -la build/*.exe
