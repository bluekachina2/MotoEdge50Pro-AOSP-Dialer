# Android 14 automatic call recording patch

This folder contains a source patcher for the LineageOS 21.0 (Android 14) Dialer baseline.

## Implemented in this patch

- Enables the existing call-recording service.
- Adds an **Automatically record calls** switch under Sound settings.
- The switch is **off by default** and is only enabled after the user confirms a recording-consent warning.
- When enabled, recording is attempted for every active call; manual in-call recording remains available.
- Automatic recording is gated by the Dialer's existing country allowlist.
- Keeps the existing in-call recording controls and progress UI.
- Uses the existing shared device-protected Dialer preferences so the main Dialer and in-call process read the same setting.
- Keeps the baseline audio source at MIC (1) until two-way capture is proven on this firmware.

Selected-contact rules, a new persistent notification, and device-specific VOICE_CALL audio capture are not implemented by this first patch.

## Apply

1. Obtain and prepare the LineageOS Dialer source at branch `lineage-21.0`.
2. From the root of that source checkout, run:

   ```sh
   python3 /path/to/MotoEdge50Pro-AOSP-Dialer/tools/apply-automatic-recording.py .
   ```

3. Review the diff, build the Dialer in a matching Android 14 / LineageOS build environment, and install only after making a recovery/rollback plan.

## Device-specific caveats

- The existing service's MIC audio source may capture only the local microphone path and may not record the far end. Changing it to VOICE_CALL (4) is device/HAL dependent and must not be assumed to work.
- Verify both sides of audio, recording status/notification behavior, file save/playback, call waiting/hold behavior, and automatic-recording disable on the actual Motorola Edge 50 Pro firmware.
- The GitHub Actions workflow checks Python syntax and applies the patch to the upstream Android 14 Dialer source. It does not compile an APK or test on the phone.
- This is a source patch, not a prebuilt APK or Magisk module. No APK or module has been built or tested yet.
- Users must comply with applicable call-recording consent laws.
