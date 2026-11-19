# Moto Edge 50 Pro — AOSP Dialer port

Target device: Motorola Edge 50 Pro
Target firmware: Android 14, build U3UMS34.69-8-3-2
Root environment: Magisk 31.0

## Goal

Prepare an Android 14-compatible AOSP/LineageOS Dialer port with **manual call recording only**.

Required behavior:
- Recording starts only when the user explicitly taps the in-call record control.
- No automatic or rule-based recording.
- Show a clear recording notification/status while recording.
- Save recordings locally and provide in-app playback.

## Current device baseline

- Current default dialer: `com.google.android.dialer`
- Google Dialer version: `128.0.628175044` (versionCode 16143168; targetSdk 34)
- Installed patch package: `com.venkras.dialerpatch` (version 2.0)
- Qualcomm telephony service package: `com.qualcomm.qti.telephonyservice`

## Porting approach

Use the Android 14 / LineageOS 21.0 Dialer baseline and selectively backport the required Axion/AOSP call-recording UI and implementation. Axion's newer branches target newer Android platform versions and should not be treated as drop-in Android 14 sources.

The recording audio source configured by newer Axion source is `VOICE_CALL` (source value 4). Whether two-way call audio can actually be captured on this Motorola stock firmware depends on its audio HAL, framework policy, and SELinux rules; this must be tested on-device. A visible record control does not guarantee working two-way audio.

## Safety and acceptance criteria

- Do not enable automatic recording.
- Do not claim recording works until verified on this exact firmware with both sides of a test call audible.
- Verify notification visibility, local file creation, playback, reboot behavior, and uninstall/rollback.
- Keep this project as source/build scaffolding until a reproducible build and device test have succeeded.

## Status

Repository access is confirmed. Initial project documentation only; no APK or Magisk module has been built or tested yet.
