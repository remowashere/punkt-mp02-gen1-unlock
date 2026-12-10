# 01 — Unlock the bootloader

The 1st-gen MP02 ships with ADB enabled and authorised, and — crucially — with a
**working "OEM unlocking" toggle** in Developer options. That toggle is the
defining difference from the NG: the hardware/policy permits it
(`ro.oem_unlock_supported=true`). You must turn it on yourself; it is **not**
enabled at the factory.

> ⚠️ **This wipes all user data** and flips `verifiedbootstate` to `orange`.
> Back up anything you care about first. The device should be considered
> expendable.

## 1. Confirm you're on the 1st gen and enable OEM unlocking

```bash
adb shell getprop ro.oem_unlock_supported    # expect: true  (device permits unlock)
adb shell getprop ro.build.version.sdk        # expect: 27    (Android 8.1 → 1st gen)
```

Then enable the **"OEM unlocking"** toggle in Developer options. The Settings app
is present but hidden on the MP02; reach Developer options the standard way (tap
the build number 7×), then switch **OEM unlocking** ON. Confirm it took:

```bash
adb shell getprop sys.oem_unlock_allowed      # should now read: 1
```

> If `sys.oem_unlock_allowed` is still `0`, `fastboot flashing unlock` will be
> refused. Enable the toggle first.

## 2. Reboot to the bootloader

```bash
adb reboot bootloader
fastboot getvar unlocked        # unlocked: no
fastboot getvar secure          # secure: yes
```

The device enumerates as USB `18D1:D00D` in fastboot.

## 3. Unlock

```bash
fastboot flashing unlock
```

On the MP02 this returns `OKAY` and auto-wipes `userdata`, then reboots. (There's
no on-screen confirmation prompt to press, unlike some phones.) After it comes
back up:

```bash
adb shell getprop ro.boot.flash.locked          # 0
adb shell getprop ro.boot.verifiedbootstate     # orange
# and in fastboot:
fastboot getvar unlocked                          # unlocked: yes
fastboot getvar get_unlock_ability                # 1
```

## 4. Re-enable USB debugging (the wipe turned it off)

After the wipe, ADB authorisation is gone. Walk through first-time setup, then
re-enable Developer options and USB debugging:

- The developer menu is reachable but hidden; tap the build number 7× in the
  (hidden) Settings, then enable **USB debugging** and accept **"always allow"**
  for your host key.

You now have an unlocked bootloader and working ADB. Continue to
[02 — lk2nd & partition access](02-lk2nd-partition-access.md).

### Notes
- Being unlocked disables verified-boot enforcement (dm-verity), which is why a
  modified `system` will boot later.
- The runtime is still `ro.secure=1` and SELinux **enforcing** — unlocking the
  bootloader does **not** give you a root shell. That's fine; the sideloading fix
  doesn't need one.
