#!/usr/bin/env python3
"""Apply the optional auto-recording changes to a LineageOS 21.0 Dialer checkout.

Run from the root of android_packages_apps_Dialer:
    python3 /path/to/tools/apply-automatic-recording.py .

The script is deliberately strict: it stops if upstream source no longer matches
the expected Android 14 baseline instead of silently making a partial patch.
"""
from pathlib import Path
import sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

def edit(rel, replacements):
    path = ROOT / rel
    data = path.read_text(encoding="utf-8")
    for old, new, label in replacements:
        count = data.count(old)
        if count != 1:
            raise SystemExit(f"{rel}: expected one match for {label}, found {count}")
        data = data.replace(old, new, 1)
    path.write_text(data, encoding="utf-8")

call_recorder = "java/com/android/incallui/call/CallRecorder.java"
edit(call_recorder, [
    ("import android.content.Intent;\n", "import android.content.Intent;\nimport android.content.SharedPreferences;\n", "SharedPreferences import"),
    ("import android.os.RemoteException;\n", "import android.os.RemoteException;\nimport android.util.Pair;\n", "Pair import"),
    ("  private ICallRecorderService service = null;\n", "  private ICallRecorderService service = null;\n  private Pair<String, Long> pendingRecordLaunch = null;\n", "pending start state"),
    ("""    public void onServiceConnected(ComponentName name, IBinder service) {
      CallRecorder.this.service = ICallRecorderService.Stub.asInterface(service);
    }
""", """    public void onServiceConnected(ComponentName name, IBinder service) {
      CallRecorder.this.service = ICallRecorderService.Stub.asInterface(service);
      Pair<String, Long> pending = CallRecorder.this.pendingRecordLaunch;
      if (pending != null) {
        CallRecorder.this.startRecording(pending.first, pending.second);
        CallRecorder.this.pendingRecordLaunch = null;
      }
    }
""", "queued start after service binding"),
    ("""  public boolean startRecording(final String phoneNumber, final long creationTime) {
    if (service == null) {
      return false;
    }
""", """  public boolean startRecording(final String phoneNumber, final long creationTime) {
    if (service == null) {
      pendingRecordLaunch = Pair.create(phoneNumber, creationTime);
      return false;
    }
""", "queue manual/automatic start while binding"),
    ("""  public void finishRecording() {
    if (service != null) {
""", """  public void finishRecording() {
    pendingRecordLaunch = null;
    if (service != null) {
""", "clear queued start on stop"),
    ("""  @Override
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
""", """  @Override
  public void onCallListChange(final CallList callList) {
    DialerCall activeCall = callList.getActiveCall();
    if (!initialized && activeCall != null) {
      // Bind when the first active call is established.
      initialize();
      if (isCallRecordAutostart()) {
        startRecording(activeCall.getNumber(), activeCall.getCreationTimeMillis());
      }
    } else {
      String activePhoneNumber = getActiveRecordingPhoneNumber();
      if (activeCall != null) {
        if (!TextUtils.equals(activeCall.getNumber(), activePhoneNumber)) {
          if (activePhoneNumber != null) {
            finishRecording();
          }
          if (isCallRecordAutostart()) {
            startRecording(activeCall.getNumber(), activeCall.getCreationTimeMillis());
          }
        }
      } else if (activePhoneNumber != null) {
        DialerCall heldCall =
            callList.getCallWithStateAndNumber(DialerCallState.ONHOLD, activePhoneNumber);
        if (heldCall != null) {
          finishRecording();
        }
      }
    }
  }

  private String getActiveRecordingPhoneNumber() {
    CallRecording activeRecording = getActiveRecording();
    if (activeRecording != null) {
      return activeRecording.phoneNumber;
    }
    return pendingRecordLaunch != null ? pendingRecordLaunch.first : null;
  }

  private boolean isCallRecordAutostart() {
    // The in-call UI and main Dialer process share device-protected preferences.
    final String prefName = context.getPackageName() + "_preferences";
    final SharedPreferences prefs = context.createDeviceProtectedStorageContext()
        .getSharedPreferences(prefName, Context.MODE_MULTI_PROCESS);
    return prefs.getBoolean(context.getString(R.string.call_recording_autostart_key), false)
        && canRecordInCurrentCountry();
  }
""", "automatic start/stop call-list handling"),
    ("""  @Override
  public void onDisconnect(final DialerCall call) {
    CallRecording active = getActiveRecording();
    if (active != null && TextUtils.equals(call.getNumber(), active.phoneNumber)) {
      // finish the current recording if the call gets disconnected
      finishRecording();
    }

""", """  @Override
  public void onDisconnect(final DialerCall call) {
    String activePhoneNumber = getActiveRecordingPhoneNumber();
    if (activePhoneNumber != null && TextUtils.equals(call.getNumber(), activePhoneNumber)) {
      // Finish an active or still-pending recording when the call disconnects.
      finishRecording();
    }

""", "clear pending recording on disconnect"),
])

settings = "java/com/android/dialer/app/settings/SoundSettingsFragment.java"
edit(settings, [
    ("  private SwitchPreferenceCompat enableDndInCall;\n", "  private SwitchPreferenceCompat enableDndInCall;\n  private SwitchPreferenceCompat callRecordAutostart;\n", "automatic recording preference field"),
    ("    enableDndInCall = findPreference(\"incall_enable_dnd\");\n", "    enableDndInCall = findPreference(\"incall_enable_dnd\");\n    callRecordAutostart = findPreference(context.getString(R.string.call_recording_autostart_key));\n", "find preference"),
    ("""    if (!CallRecorderService.isEnabled(getActivity())) {
      getPreferenceScreen().removePreference(
              findPreference(context.getString(R.string.call_recording_category_key)));
    }
""", """    if (!CallRecorderService.isEnabled(getActivity())) {
      getPreferenceScreen().removePreference(
              findPreference(context.getString(R.string.call_recording_category_key)));
    } else {
      callRecordAutostart.setOnPreferenceChangeListener(this);
    }
""", "enable preference only when recorder is enabled"),
    ("""    } else if (preference == enableDndInCall) {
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
""", """    } else if (preference == enableDndInCall) {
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
          .setNegativeButton(android.R.string.cancel, (dialog, which) -> callRecordAutostart.setChecked(false))
          .show();
      return false;
    }
""", "first-enable confirmation"),
])

xml = "java/com/android/dialer/app/res/xml/sound_settings.xml"
edit(xml, [
    ("""        <ListPreference
            android:defaultValue="0"
            android:entries="@array/call_recording_encoder_entries"
            android:entryValues="@array/call_recording_encoder_values"
            android:key="@string/call_recording_format_key"
            android:summary="%s"
            android:title="@string/call_recording_format"
            app:iconSpaceReserved="false" />

""", """        <ListPreference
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

""", "automatic recording switch"),
])

strings = ROOT / "java/com/android/dialer/app/res/values/call_recording_autostart.xml"
strings.parent.mkdir(parents=True, exist_ok=True)
if strings.exists():
    raise SystemExit(f"{strings}: refusing to overwrite existing file")
strings.write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="call_recording_autostart_key" translatable="false">call_recording_autostart</string>
    <string name="call_recording_autostart_title">Automatically record calls</string>
    <string name="call_recording_autostart_summary">Start recording when a call becomes active. Off by default.</string>
    <string name="call_recording_autostart_warning_title">Call recording</string>
    <string name="call_recording_autostart_warning_message">Automatic recording will start for active calls. Recording laws vary by location. Make sure everyone required by law is informed and has given consent before recording.</string>
</resources>
""", encoding="utf-8")

config = ROOT / "java/com/android/dialer/callrecord/res/values/config.xml"
config_text = config.read_text(encoding="utf-8")
if '<bool name="call_recording_enabled">false</bool>' not in config_text:
    raise SystemExit(f"{config}: expected stock recording-disabled config; inspect before patching")
config.write_text(config_text.replace(
    '<bool name="call_recording_enabled">false</bool>',
    '<bool name="call_recording_enabled">true</bool>', 1), encoding="utf-8")

print("Applied optional automatic call recording patch.")
print("Automatic recording defaults OFF; audio source remains MIC (1) pending device-specific validation.")
