# Android 14 automatic call recording patch

This folder contains a source patcher for the LineageOS 21.0 (Android 14) Dialer baseline.

## Implemented by the patch

- Enables the baseline Dialer call-recording implementation.
- Adds an **Automatically record calls** switch under Sound settings.
- Automatic recording is **off by default**.
- Enabling it requires confirming a call-recording consent warning.
- When enabled, it attempts to record the currently active call, including a call that becomes active after another call ends or is put on hold.
- Automatic recording uses the existing country allowlist gate.
- Manual in-call recording remains available.
- A manual or automatic recording request made while the recorder service is still binding is queued and started when the service connects.
- A pending request is cancelled when the call ends or recording is stopped.
- Uses the device-protected default Dialer preferences shared by the main Dialer and in-call process.
- Retains the baseline MIC audio source (1) until two-way capture is proven on this firmware.

## Not implemented yet

- Selected-contact-only automatic recording.
- A new persistent notification/recording indicator beyond the baseline in-call recording UI and service behavior.
- Device-specific VOICE_CALL audio capture.
- APK packaging, signing, or a Magisk installer.

## Apply

1. Obtain and prepare the LineageOS Dialer source at branch `lineage-21.0`.
2. From the root of that source checkout, run:

   ```sh
   python3 /path/to/MotoEdge50Pro-AOSP-Dialer/tools/apply-automatic-recording.py .
   ```

3. Review the diff and build the Dialer in a matching Android 14 / LineageOS build environment. Install only after making a recovery/rollback plan.

## Device-specific caveats

- The existing service's MIC audio source may capture only the local microphone path and may not record the far end. Changing it to VOICE_CALL (4) is device/HAL dependent and must not be assumed to work.
- Verify both sides of audio, recording status/notification behavior, file save/playback, call waiting/hold behavior, and automatic-recording disable on the actual Motorola Edge 50 Pro firmware.
- The GitHub Actions workflow checks patcher syntax, applies it to the Android 14 source, and validates the resulting source diff/XML. It does not compile an APK or test on the phone.
- Users must comply with applicable call-recording consent laws.
