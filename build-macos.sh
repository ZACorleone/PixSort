#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python -m PyInstaller --noconfirm PixSort-mac.spec
app=dist/PixSort.app
codesign --verify --deep --strict "$app"
"$app/Contents/MacOS/PixSort" --self-test
version=$(python -c 'from version import VERSION; print(VERSION)')
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
ditto "$app" "$stage/PixSort.app"
ln -s /Applications "$stage/Applications"
dmg="dist/PixSort-$version-macOS-$(uname -m).dmg"
hdiutil create -ov -volname PixSort -srcfolder "$stage" -format UDZO "$dmg"
hdiutil verify "$dmg"
shasum -a 256 "$dmg"
