# Moto Edge 50 Pro — AOSP Dialer port

Target device: Motorola Edge 50 Pro  
Target firmware: Android 14, build U3UMS34.69-8-3-2  
Root environment: Magisk 31.0

## Goal

Prepare an Android 14-compatible AOSP/LineageOS Dialer port with **manual recording and an optional, user-controlled automatic recording mode**.

Recording behavior:
- Manual recording remains available from the in-call record control.
- Automatic recording is **off by default** and only activates after the user explicitly enables it in settings.
- If implemented, offer clearly labeled modes such as all calls or selected contacts, subject to what the Android 14 source supports.
- Show a clear in-call recording indicator and notification for manual and automatic recordings.
- Save recordings locally and provide playback and deletion controls.
- Provide a straightforward way to disable automatic recording at any time.

## Current device baseline

- Current default dialer: `com.google.android.dialer`
- Google Dialer version: `128.0.628175044` (versionCode 16143168; targetSdk 34)
- Installed patch package: `com.venkras.dialerpatch` (version 2.0)
- Qualcomm telephony service package: `com.qualcomm.qti.telephonyservice`

## Porting approach

Use the Android 14 / LineageOS 21.0 Dialer baseline and selectively backport the required Axion/AOSP call-recording UI and implementation. Axion's newer branches target newer Android platform versions and should not be treated as drop-in Android 14 sources.

The recording audio source configured by newer Axion source is `VOICE_CALL` (source value 4). Whether two-way call audio can actually be captured on this Motorola stock firmware depends on its audio HAL, framework policy, and SELinux rules; this must be tested on-device. A visible record control does not guarantee working two-way audio.

## Privacy and user controls

- Automatic recording is disabled on first install and remains disabled unless the user explicitly opts in.
- Clearly display the selected automatic-recording mode in settings; updates must not silently enable it.
- Keep a visible in-call indicator and notification while recording.
- Explain applicable call-recording consent requirements; users are responsible for ensuring required parties are informed and any required consent is obtained.
- Keep recordings local; do not upload them. Sharing/export should require an explicit user action.
- Allow users to stop recordings where supported, disable automatic recording, and delete saved recordings.

## Acceptance criteria

- Test manual recording independently from each automatic mode.
- Verify automatic recording is off by default and starts only according to the user's explicit selection.
- Verify notification visibility, local file creation, playback, deletion, reboot behavior, and uninstall/rollback.
- Test whether both sides of a call are audible on this exact firmware; do not claim two-way recording works until verified.
- Check applicable local laws and carrier/device restrictions before enabling recording.

## Status

Repository access is confirmed. This is project documentation and requirements only; no APK or Magisk module has been built or tested yet.
