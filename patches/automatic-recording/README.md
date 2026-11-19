# Android 14 automatic call recording patch

This folder contains a source patcher for the LineageOS 21.0 (Android 14) Dialer baseline.

## Apply

1. Obtain and prepare the LineageOS Dialer source at branch `lineage-21.0`.
2. From the root of that source checkout, run:

   ```sh
   python3 /path/to/MotoEdge50Pro-AOSP-Dialer/tools/apply-automatic-recording.py .
   ```

3. Review the diff, build the Dialer in a matching Android 14 / LineageOS build environment, and install only after making a recovery/rollback plan.

The patch adds an opt-in switch in Sound settings, first-enable consent reminder, and call-list-triggered autostart. The setting is false by default and read from device-protected Dialer preferences shared with the in-call process. Existing manual recording controls are retained.

## Device-specific caveats

- The patch enables the existing call-recording service but deliberately leaves audio source at MIC (1). Changing it to VOICE_CALL (4) is device/HAL dependent and must not be assumed to work.
- Verify both sides of audio, notification visibility, file save/playback, call waiting/hold behavior, and auto-record disable on the actual Motorola Edge 50 Pro firmware.
- This is a source patch, not a prebuilt APK or Magisk module. It has not yet been compiled or tested on-device.
- Users must comply with applicable call-recording consent laws.
