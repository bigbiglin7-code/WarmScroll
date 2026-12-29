#!/bin/bash
# Check dist/WarmScroll.app after a build. Uses no camera and grants no permission.
set -euo pipefail
app=dist/WarmScroll.app
codesign --verify --deep --strict "$app"
plutil -extract NSCameraUsageDescription raw "$app/Contents/Info.plist"
find "$app" -name '*camerapermission*' | grep .
echo "Files needing a newer system than macOS 13:"
find "$app" -type f \( -name '*.dylib' -o -name '*.so' -o -perm -u+x \) -print0 |
  while IFS= read -r -d '' f; do
    v=$(otool -l "$f" 2>/dev/null | awk '/LC_BUILD_VERSION/{b=1} b&&/minos/{print $2; exit}')
    if [ -n "$v" ] && [ "${v%%.*}" -gt 13 ]; then echo "$v $f"; fi
  done
"$app/Contents/MacOS/WarmScroll" --check
# Start it the way a person would and see that it stays open.
open "$app"
sleep 8
pgrep -f 'WarmScroll.app/Contents/MacOS/WarmScroll'
pkill -f 'WarmScroll.app/Contents/MacOS/WarmScroll'
test ! -e "$HOME/Library/Application Support/WarmScroll/error.txt"
echo "package ok"
