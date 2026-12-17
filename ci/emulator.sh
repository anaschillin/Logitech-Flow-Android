#!/usr/bin/env bash
# Dedicated GitHub-hosted runner, no real device or workstation.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
image='system-images;android-34;default;x86_64'
sdkmanager --install "$image" 'emulator' > "$RUNNER_TEMP/sdk.log"
echo no | avdmanager create avd -n probe -k "$image" --device pixel_6
if [[ ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$USER:rw" /dev/kvm
fi
emulator -avd probe -no-window -no-snapshot -no-boot-anim -no-audio -gpu swiftshader_indirect -cores 2 -memory 3072 > "$RUNNER_TEMP/avd.log" 2>&1 &
trap 'adb emu kill >/dev/null 2>&1 || true' EXIT
for tick in {1..90}; do
  if [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]]; then
    adb shell input keyevent 82
    python ci/android_smoke.py
    exit 0
  fi
  sleep 2
done
tail -45 "$RUNNER_TEMP/avd.log"
exit 1
