#!/bin/bash
# build.sh: build, sign and install the test input method, TextEntryIME.app (S3-M3 T7).
#
# Why apart from ../build.sh: an input method is its own process, which macOS starts from
# ~/Library/Input Methods/ when its input source is selected.
#
# What it does: compiles main.swift, writes Info.plist with the commit (and dirty = yes when
# prototypes/text_entry has uncommitted changes, which TextEntry refuses), signs with the
# certificate ../build.sh made, copies the app to ~/Library/Input Methods/, stops a copy that
# still runs from there, and registers it. It does not enable the input source: the author does
# that once in System Settings > Keyboard > Input Sources.
#
# Usage: prototypes/text_entry/ime/build.sh [--no-install] [--build-dir DIR]
#   --no-install      sign ad hoc and leave the app in the build folder (for tests)
#   --build-dir DIR   where the app is built (default: <repo>/out/text_entry/build)
#
# To remove it: take it out of Input Sources in System Settings, then delete
# ~/Library/Input Methods/TextEntryIME.app.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
BUILD_DIR="$REPO/out/text_entry/build"
INSTALL=1
CERT_NAME="VOX TextEntry Local Signing"  # ../build.sh creates it
BUNDLE_ID="org.example.inputmethod.TextEntryIME"

while [ $# -gt 0 ]; do
  case "$1" in
    --no-install) INSTALL=0 ;;
    --build-dir)
      shift
      BUILD_DIR="$1"
      ;;
    -h | --help)
      sed -n '2,20p' "$0"
      exit 0
      ;;
    *)
      echo "ime/build.sh: unknown argument: $1" >&2
      exit 2
      ;;
  esac
  shift
done

COMMIT="$(git -C "$REPO" rev-parse --short=12 HEAD)"
DIRTY=no
if [ -n "$(git -C "$REPO" status --porcelain -- prototypes/text_entry scripts/text_entry/streams)" ]; then
  DIRTY=yes
  if [ "$INSTALL" = 1 ]; then
    echo "ime/build.sh: uncommitted changes under prototypes/text_entry or the streams;" \
      "commit them first" >&2
    exit 1
  fi
fi

APP="$BUILD_DIR/TextEntryIME.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"
swiftc -swift-version 5 -O -target "$(uname -m)-apple-macos14.0" -module-name TextEntryIME \
  -framework Cocoa -framework Carbon -framework InputMethodKit \
  "$HERE/main.swift" -o "$APP/Contents/MacOS/TextEntryIME"
sed -e "s/__COMMIT__/$COMMIT/" -e "s/__DIRTY__/$DIRTY/" "$HERE/Info.plist" \
  > "$APP/Contents/Info.plist"
plutil -lint "$APP/Contents/Info.plist" > /dev/null

if [ "$INSTALL" = 1 ]; then SIGN="$CERT_NAME"; else SIGN="-"; fi
codesign --force --sign "$SIGN" --identifier "$BUNDLE_ID" "$APP"
codesign --verify --strict "$APP"

echo "commit: $COMMIT"
echo "dirty: $DIRTY"
echo "binary sha256: $(shasum -a 256 "$APP/Contents/MacOS/TextEntryIME" | cut -d' ' -f1)"
if [ "$INSTALL" = 0 ]; then
  echo "app: $APP (not installed)"
  exit 0
fi

DEST="$HOME/Library/Input Methods/TextEntryIME.app"
mkdir -p "$(dirname "$DEST")"
rm -rf "$DEST"
cp -R "$APP" "$DEST"
# macOS keeps the old process while its source is in use; the next selection starts the new one.
pkill -f "^$DEST/Contents/MacOS/TextEntryIME" || true
"$DEST/Contents/MacOS/TextEntryIME" --register
echo "installed: ~/Library/Input Methods/TextEntryIME.app"
