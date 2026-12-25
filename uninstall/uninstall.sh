#!/bin/bash
# Fox setting: restores the previous look and puts the official MATE Panel and Caja back.
set -uo pipefail
trap '[ ! -t 0 ] || read -r -p "Press Enter to close. " _' EXIT
[ "$(id -u)" -ne 0 ] || { echo "Run this as your normal user, not as root." >&2; exit 1; }
pacman -Qq fox-setting-cachyos-mate >/dev/null 2>&1 || { echo "Fox setting is not installed."; exit 0; }
read -r -p "Remove Fox setting and restore the previous look? [y/N] " a
[[ "$a" == [yY]* ]] || exit 0

mate-fox-oblik --varni --tiho || echo "There was no saved look, your settings stay as they are."
sudo pacman -R --noconfirm fox-setting-cachyos-mate || exit 1
# the official panel and file manager replace ours in one step
sudo pacman -S --ask 4 mate-panel caja || exit 1
# what nothing else needs
r=(); for p in compiz-fox emerald-gtk3 gtk-nocsd kora-icon-theme caja-admin; do pacman -Qq "$p" >/dev/null 2>&1 && r+=("$p"); done
[ ${#r[@]} -eq 0 ] || sudo pacman -Rsu "${r[@]}"
echo "Done. Log out and back in."
