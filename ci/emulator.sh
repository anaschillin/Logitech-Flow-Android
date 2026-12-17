#!/usr/bin/env bash
# Disposable GitHub-hosted runner with no real Bluetooth devices.
set -euo pipefail
test "$GITHUB_ACTIONS" = true
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export ANDROID_USER_HOME="$RUNNER_TEMP/android-profile"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
image='system-images;android-34;default;x86_64'
sdkmanager --install "$image" 'emulator' > "$RUNNER_TEMP/sdk.log"
folder="$ANDROID_AVD_HOME/probe.avd"
echo no | avdmanager create avd --force --name probe --package "$image" --device pixel_6 --path "$folder"
test -s "$folder/config.ini"
if [[ ! -s "$ANDROID_AVD_HOME/probe.ini" ]]; then
  printf 'avd.ini.encoding=UTF-8\npath=%s\ntarget=android-34\n' "$folder" > "$ANDROID_AVD_HOME/probe.ini"
fi
emulator -list-avds | grep -Fx probe
if [[ ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$USER:rw" /dev/kvm
fi
emulator -avd probe -no-window -no-snapshot -no-boot-anim -no-audio -gpu swiftshader_indirect -cores 2 -memory 3072 > "$RUNNER_TEMP/avd.log" 2>&1 &
pid=$!
trap 'adb emu kill >/dev/null 2>&1 || true' EXIT
for tick in {1..90}; do
  if ! kill -0 "$pid" 2>/dev/null; then break; fi
  if [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]]; then
    adb shell input keyevent 82
    adb shell settings put global window_animation_scale 0
    adb shell settings put global transition_animation_scale 0
    adb shell settings put global animator_duration_scale 0
    python ci/android_smoke.py
    exit 0
  fi
  sleep 2
done
tail -45 "$RUNNER_TEMP/avd.log"
exit 1
