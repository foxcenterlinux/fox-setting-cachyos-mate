#!/bin/bash
# Builds and installs everything from source, one package after another. Not needed if you use install.sh.
set -euo pipefail
[ "$(id -u)" -ne 0 ] || { echo "Run this as your normal user, not as root." >&2; exit 1; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
W="$HERE/out"; mkdir -p "$W"
sudo pacman -S --needed base-devel git
for p in compiz-fox mate-panel-fox caja-fox emerald-gtk3 gtk-nocsd kora-icon-theme caja-admin fox-setting-cachyos-mate; do
  echo "== $p"
  rm -rf "${W:?}/$p"
  if [ -d "$HERE/packages/$p" ]; then cp -a "$HERE/packages/$p" "$W/$p"; else git clone "https://aur.archlinux.org/$p.git" "$W/$p"; fi
  ( cd "$W/$p" && makepkg -s --nocheck && sudo pacman -U --ask 4 ./*.pkg.tar.zst )
done
echo "Done. Open \"Fox setting\" from the menu and press Apply."
