#!/usr/bin/env bash
# Builds the Swift package and assembles build/PromptVoiceAgent.app.
# No Xcode project needed — SwiftPM only. See ../../SPECS.md for the pipeline this drives.
set -euo pipefail
cd "$(dirname "$0")"

swift build -c release

# Build AppIcon.icns from the source logo (Resources/AppIcon.png, 2000x2000).
ICONSET=build/AppIcon.iconset
rm -rf "$ICONSET"
mkdir -p "$ICONSET"
for size in 16 32 128 256 512; do
  sips -z "$size" "$size" Resources/AppIcon.png --out "$ICONSET/icon_${size}x${size}.png" >/dev/null
  double=$((size * 2))
  sips -z "$double" "$double" Resources/AppIcon.png --out "$ICONSET/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o build/AppIcon.icns

APP=build/PromptVoiceAgent.app
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp Resources/Info.plist "$APP/Contents/"
cp build/AppIcon.icns "$APP/Contents/Resources/"
cp .build/release/PromptVoiceAgent "$APP/Contents/MacOS/"

# Sign with a stable local identity if one exists (keeps Accessibility/Mic grants
# across rebuilds), else ad-hoc sign (permissions may need re-granting each rebuild).
if security find-identity -v -p codesigning 2>/dev/null | grep -q "PromptVoiceAgent Dev"; then
  codesign --force --deep --sign "PromptVoiceAgent Dev" "$APP" && echo "signed with PromptVoiceAgent Dev"
else
  codesign --force --deep --sign - "$APP" && echo "signed ad-hoc (permissions may reset on rebuild)"
fi

echo "Built $APP — run: open \"$APP\""
