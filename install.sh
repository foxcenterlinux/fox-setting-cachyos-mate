#!/bin/bash
# Fox setting for Cachy OS with mate: downloads the ready packages, checks them and installs them.
set -euo pipefail
TAG="v1.02-beta"
URL="https://github.com/foxcenterlinux/fox-setting-cachyos-mate/releases/download/$TAG"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUMS="$HERE/SHA256SUMS"
die() { echo "Error: $*" >&2; exit 1; }
# keep the window open, so the last message can be read
D=""; PAUSE=1
fin() { [ -z "$D" ] || rm -rf "$D"; [ $PAUSE = 0 ] || [ ! -t 0 ] || read -r -p "Press Enter to close. " _ || true; }
trap fin EXIT

[ "$(id -u)" -ne 0 ] || die "run this as your normal user, not as root"
command -v pacman >/dev/null || die "this is for CachyOS (pacman was not found)"
[ "$(uname -m)" = x86_64 ] || die "only x86_64 is supported"
[ -f "$SUMS" ] || die "SHA256SUMS is missing, clone the whole repository"
pacman -Qq mate-session-manager >/dev/null 2>&1 || die "the MATE desktop is not installed"
. /etc/os-release
if [ "${ID:-}" != cachyos ]; then
  read -r -p "This is tested only on CachyOS, you have ${PRETTY_NAME:-another system}. Continue? [y/N] " a
  [[ "$a" == [yY]* ]] || exit 0
fi

echo
echo "Fox setting $TAG will install:"
awk '{print "  " $2}' "$SUMS"
echo
echo "mate-panel, caja and compiz (if installed) are replaced by our builds of the same programs."
echo "Your look changes only after you press Apply, and it can be restored."
read -r -p "Continue? [y/N] " a
[[ "$a" == [yY]* ]] || exit 0

D="$(mktemp -d)"
cd "$D"
while read -r _ f; do
  if [ -f "$HERE/ready/$f" ]; then echo "Using ready/$f"; cp "$HERE/ready/$f" .; continue; fi
  echo "Downloading $f"
  curl -fL --retry 3 --progress-bar -o "$f" "$URL/$f"
done < "$SUMS"
sha256sum -c "$SUMS" || die "a checksum does not match, nothing was installed"

# --ask 4: agree to replace mate-panel, caja and compiz (you agreed above)
sudo pacman -U --ask 4 ./*.pkg.tar.zst

echo
if [ -n "${DISPLAY:-}" ]; then
  read -r -p "Apply the look now? [Y/n] " a
  [[ "$a" == [nN]* ]] || { PAUSE=0; mate-fox-oblik || true; exit 0; }
fi
echo "Open \"Fox setting\" from the menu, press Apply, then log out and back in."
