# Moto Edge 50 Pro — AOSP Dialer port

Target device: Motorola Edge 50 Pro  
Target firmware: Android 14, build U3UMS34.69-8-3-2  
Root environment: Magisk 31.0

## Goal

Prepare an Android 14-compatible AOSP/LineageOS Dialer port with manual recording and optional, user-controlled automatic recording.

Recording behavior:
- Manual recording remains available from the in-call record control.
- Automatic recording is off by default and only activates after the user explicitly enables it in settings.
- The first implementation targets all eligible active calls; selected-contact rules are not implemented yet.
- Keep a visible in-call recording state and verify notification behavior on the target device.
- Save recordings locally using the baseline Dialer recording datastore; provide playback and deletion through supported baseline UI.
- No upload; sharing/export must require an explicit user action.
- Include a consent warning and respect the source's country allowlist.

## Device baseline

- Current default dialer: `com.google.android.dialer`
- Google Dialer version: `128.0.628175044` (versionCode 16143168; targetSdk 34)
- Installed patch package: `com.venkras.dialerpatch` (version 2.0)
- Qualcomm telephony service package: `com.qualcomm.qti.telephonyservice`

## Porting approach

Use the Android 14 / LineageOS 21.0 Dialer baseline and selectively backport required Axion/AOSP call-recording behavior. Axion's newer branches target newer Android platform versions and are not drop-in Android 14 sources.

The initial automatic-recording patch enables the existing recording implementation, adds an opt-in switch (off by default), preserves the manual control, queues recording requests while the recorder service binds, and uses the existing country allowlist. It retains MIC audio source (1) pending device-specific testing.

## Privacy and user controls

- Automatic recording is disabled on first install and remains disabled unless the user explicitly opts in.
- Enabling automatic recording requires confirming a consent warning.
- Recordings remain local; do not upload them.
- Users must be able to disable automatic recording and delete recordings.
- Users are responsible for ensuring required parties are informed and any required consent is obtained.

## Acceptance criteria

- Compile against the Android 14 / LineageOS 21.0 platform.
- Test manual recording independently from automatic recording.
- Verify automatic recording is off by default and starts only after explicit opt-in.
- Verify notification/indicator visibility, local file creation, playback, deletion, reboot behavior, and uninstall/rollback.
- Test whether both sides of a call are audible on this exact firmware; do not claim two-way recording works until verified.
- Check applicable local laws and carrier/device restrictions before enabling recording.

## Status

The Android 14 patcher and `tools/build-dialer-in-lineage.sh` build helper are maintained on branch `android-14-port`. The helper applies the patch and invokes `m Dialer` inside an already-synced LineageOS 21.0 Android 14 tree after the caller selects a valid lunch product. It does not fetch the platform tree, create a firmware product, or produce a Magisk module. No APK has been compiled or device-tested yet; selected-contact rules and enhanced persistent notification work remain outstanding.
