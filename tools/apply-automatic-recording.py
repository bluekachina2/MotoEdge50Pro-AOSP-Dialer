#!/usr/bin/env python3
"""Apply Android 14 (LineageOS 21.0) optional auto-recording changes.

Run from the root of a clean LineageOS Dialer lineage-21.0 checkout:
    python3 /path/to/apply-automatic-recording.py .
"""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

def replace_once(rel, old, new, label):
    path = ROOT / rel
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{rel}: expected exactly one match for {label}; found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

def require(rel, needle, label):
    if needle not in (ROOT / rel).read_text(encoding="utf-8"):
        raise SystemExit(f"{rel}: missing expected Android 14 baseline element: {label}")

rec = "java/com/android/incallui/call/CallRecorder.java"
replace_once(rec, "import android.util.Log;\n",
    "import android.util.Log;\nimport android.util.Pair;\n", "Pair import")
replace_once(rec, "  private ICallRecorderService service = null;\n",
    "  private ICallRecorderService service = null;\n"
    "  // A call can become active before bindService() has delivered its binder.\n"
    "  private Pair<String, Long> pendingRecordLaunch = null;\n", "pending recording state")
replace_once(rec,
    """    public void onServiceConnected(ComponentName name, IBinder service) {
      CallRecorder.this.service = ICallRecorderService.Stub.asInterface(service);
    }
""",
    """    public void onServiceConnected(ComponentName name, IBinder service) {
      CallRecorder.this.service = ICallRecorderService.Stub.asInterface(service);
      Pair<String, Long> pending = CallRecorder.this.pendingRecordLaunch;
      if (pending != null) {
        CallRecorder.this.pendingRecordLaunch = null;
        CallRecorder.this.startRecording(pending.first, pending.second);
      }
    }
""", "start queued recording after service binding")
replace_once(rec,
    """  public boolean startRecording(final String phoneNumber, final long creationTime) {
    if (service == null) {
      return false;
    }
""",
    """  public boolean startRecording(final String phoneNumber, final long creationTime) {
    if (service == null) {
      // Keep the request until the asynchronous service connection completes.
      pendingRecordLaunch = Pair.create(phoneNumber, creationTime);
      return false;
    }
""", "queue recording while service binds")
replace_once(rec,
    """  public void finishRecording() {
    if (service != null) {
""",
    """  public void finishRecording() {
    // A stop/disconnect must also cancel a request that has not reached the service yet.
    pendingRecordLaunch = null;
    if (service != null) {
""", "cancel pending recording on stop")
replace_once(rec,
    """  @Override
  public void onCallListChange(final CallList callList) {
    if (!initialized && callList.getActiveCall() != null) {
      // we'll come here if this is the first active call
      initialize();
    } else {
      // we can come down this branch to resume a call that was on hold
      CallRecording active = getActiveRecording();
      if (active != null) {
        DialerCall call =
            callList.getCallWithStateAndNumber(DialerCallState.ONHOLD, active.phoneNumber);
        if (call != null) {
          // The call associated with the active recording has been placed
          // on hold, so stop the recording.
          finishRecording();
        }
      }
    }
  }
""",
    """  @Override
  public void onCallListChange(final CallList callList) {
    DialerCall activeCall = callList.getActiveCall();
    if (!initialized && activeCall != null) {
      initialize();
    }

    String recordingNumber = getActiveRecordingPhoneNumber();
    if (activeCall != null) {
      if (recordingNumber != null && !TextUtils.equals(
          activeCall.getNumber(), recordingNumber)) {
        finishRecording();
        recordingNumber = null;
      }
      if (recordingNumber == null && isCallRecordAutostart()) {
        startRecording(activeCall.getNumber(), activeCall.getCreationTimeMillis());
      }
    } else if (recordingNumber != null) {
      // Stop when the recorded call is no longer the active call (for example, held).
      finishRecording();
    }
  }

  private String getActiveRecordingPhoneNumber() {
    CallRecording recording = getActiveRecording();
    if (recording != null) {
      return recording.phoneNumber;
    }
    return pendingRecordLaunch == null ? null : pendingRecordLaunch.first;
  }

  private boolean isCallRecordAutostart() {
    // SoundSettingsFragment stores preferences in device-protected storage too.
    Context deviceContext = context.createDeviceProtectedStorageContext();
    String preferencesName = context.getPackageName() + "_preferences";
    return deviceContext.getSharedPreferences(preferencesName, Context.MODE_PRIVATE)
            .getBoolean(context.getString(R.string.call_recording_autostart_key), false)
        && canRecordInCurrentCountry();
  }
""", "automatic call start/stop lifecycle")
replace_once(rec,
    """  @Override
  public void onDisconnect(final DialerCall call) {
    CallRecording active = getActiveRecording();
    if (active != null && TextUtils.equals(call.getNumber(), active.phoneNumber)) {
      // finish the current recording if the call gets disconnected
      finishRecording();
    }
""",
    """  @Override
  public void onDisconnect(final DialerCall call) {
    String recordingNumber = getActiveRecordingPhoneNumber();
    if (recordingNumber != null && TextUtils.equals(call.getNumber(), recordingNumber)) {
      // Finish active recordings and cancel requests still waiting for the service binder.
      finishRecording();
    }
""", "disconnect cleanup")

settings = "java/com/android/dialer/app/settings/SoundSettingsFragment.java"
replace_once(settings, "  private SwitchPreferenceCompat enableDndInCall;\n",
    "  private SwitchPreferenceCompat enableDndInCall;\n"
    "  private SwitchPreferenceCompat callRecordAutostart;\n", "automatic recording preference field")
replace_once(settings, '    enableDndInCall = findPreference("incall_enable_dnd");\n',
    '    enableDndInCall = findPreference("incall_enable_dnd");\n'
    '    callRecordAutostart = findPreference(\n'
    '        context.getString(R.string.call_recording_autostart_key));\n',
    "find automatic recording preference")
replace_once(settings,
    """    if (!CallRecorderService.isEnabled(getActivity())) {
      getPreferenceScreen().removePreference(
              findPreference(context.getString(R.string.call_recording_category_key)));
    }
""",
    """    if (!CallRecorderService.isEnabled(getActivity())) {
      getPreferenceScreen().removePreference(
              findPreference(context.getString(R.string.call_recording_category_key)));
    } else {
      callRecordAutostart.setOnPreferenceChangeListener(this);
    }
""", "show automatic recording setting only when recorder is enabled")
replace_once(settings,
    """    } else if (preference == enableDndInCall) {
      boolean newValue = (Boolean) objValue;
      if (newValue && !notificationManager.isNotificationPolicyAccessGranted()) {
        new AlertDialog.Builder(getContext())
            .setMessage(R.string.incall_dnd_dialog_message)
            .setPositiveButton(R.string.allow, (dialog, which) -> {
              dialog.dismiss();
              Intent intent = new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS);
              startActivity(intent);
            })
            .setNegativeButton(R.string.deny, (dialog, which) -> dialog.dismiss())
            .show();

        // At this time, it is unknown whether the user granted the permission
        return false;
      }
    }
""",
    """    } else if (preference == enableDndInCall) {
      boolean newValue = (Boolean) objValue;
      if (newValue && !notificationManager.isNotificationPolicyAccessGranted()) {
        new AlertDialog.Builder(getContext())
            .setMessage(R.string.incall_dnd_dialog_message)
            .setPositiveButton(R.string.allow, (dialog, which) -> {
              dialog.dismiss();
              Intent intent = new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS);
              startActivity(intent);
            })
            .setNegativeButton(R.string.deny, (dialog, which) -> dialog.dismiss())
            .show();

        // At this time, it is unknown whether the user granted the permission
        return false;
      }
    } else if (preference == callRecordAutostart && (Boolean) objValue) {
      new AlertDialog.Builder(getContext())
          .setTitle(R.string.call_recording_autostart_warning_title)
          .setMessage(R.string.call_recording_autostart_warning_message)
          .setPositiveButton(android.R.string.ok, (dialog, which) -> {
            callRecordAutostart.setChecked(true);
          })
          .setNegativeButton(android.R.string.cancel, (dialog, which) -> {
            callRecordAutostart.setChecked(false);
          })
          .show();
      // Persist only after the user explicitly confirms the warning.
      return false;
    }
""", "explicit opt-in warning")

xml = "java/com/android/dialer/app/res/xml/sound_settings.xml"
replace_once(xml,
    """        <ListPreference
            android:defaultValue="0"
            android:entries="@array/call_recording_encoder_entries"
            android:entryValues="@array/call_recording_encoder_values"
            android:key="@string/call_recording_format_key"
            android:summary="%s"
            android:title="@string/call_recording_format"
            app:iconSpaceReserved="false" />

""",
    """        <ListPreference
            android:defaultValue="0"
            android:entries="@array/call_recording_encoder_entries"
            android:entryValues="@array/call_recording_encoder_values"
            android:key="@string/call_recording_format_key"
            android:summary="%s"
            android:title="@string/call_recording_format"
            app:iconSpaceReserved="false" />

        <SwitchPreferenceCompat
            android:defaultValue="false"
            android:key="@string/call_recording_autostart_key"
            android:title="@string/call_recording_autostart_title"
            android:summary="@string/call_recording_autostart_summary" />

""", "automatic recording switch")

values = ROOT / "java/com/android/dialer/app/res/values/call_recording_autostart.xml"
if values.exists():
    raise SystemExit(f"{values}: refusing to overwrite an existing file")
values.write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="call_recording_autostart_key" translatable="false">call_recording_autostart</string>
    <string name="call_recording_autostart_title">Automatically record calls</string>
    <string name="call_recording_autostart_summary">Automatically start recording active calls. Off by default.</string>
    <string name="call_recording_autostart_warning_title">Automatic call recording</string>
    <string name="call_recording_autostart_warning_message">If enabled, calls may be recorded automatically. Recording laws vary by location. Make sure everyone required by law is informed and has given consent before recording.</string>
</resources>
""", encoding="utf-8")

config = "java/com/android/dialer/callrecord/res/values/config.xml"
replace_once(config, '<bool name="call_recording_enabled">false</bool>',
    '<bool name="call_recording_enabled">true</bool>', "enable existing recording implementation")
ET.parse(ROOT / "java/com/android/dialer/app/res/values/call_recording_autostart.xml")
ET.parse(ROOT / "java/com/android/dialer/app/res/xml/sound_settings.xml")
require(rec, "getActiveRecordingPhoneNumber()", "queued and active recording tracking")
require(settings, "callRecordAutostart.setOnPreferenceChangeListener(this)", "opt-in preference listener")
print("Applied Android 14 optional auto-recording patch.")
print("Automatic recording defaults OFF; existing MIC source (1) is retained pending device testing.")
