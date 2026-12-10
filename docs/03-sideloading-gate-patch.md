# 03 — Defeat the `INSTALL_FAILED_NOT_SUPPORT` sideload gate

On a stock MP02, `adb install` fails:

```
adb: failed to install app.apk: Failure [INSTALL_FAILED_NOT_SUPPORT]
```

## Where the gate really is

It is **not** in `PackageInstallerService.createSessionInternal` (that method is
stock AOSP). Punkt added a guard to **`PackageManagerShellCommand`** — the handler
behind `adb shell pm …` / `cmd package …`, which is what `adb install` drives.

In `onCommand(String)`, the `install` and `install-create` subcommands are gated:

```smali
# "install"
invoke-direct {p0}, …->isAllowed()Z
if-eqz v0, :print_INSTALL_FAILED_NOT_SUPPORT
invoke-direct {p0}, …->runInstall()I
```

and `isAllowed()` is:

```smali
const-string v1, "ro.build.type"
invoke-static SystemProperties.get(..)          # "user" on retail
const-string v2, "user"
...equals -> v1
if-eqz v1, :skip
const/4 v0, 1
:skip
xor-int/lit8 v0, v0, 1       # v0 = (build.type=="user") ? 1^1=0 : 0^1=1
return v0                     # → false on a "user" build  → gate fires
```

So Punkt only allows `pm install` on *engineering/userdebug* builds. On the retail
`user` build it always returns false.

## The one-byte fix

Change the final `xor-int/lit8` into `or-int/lit8`:

```
xor-int/lit8 v0, v0, 1   (opcode 0xdf)   →   or-int/lit8 v0, v0, 1   (opcode 0xde)
```

Now `v0 | 1` is **1 for every input**, so `isAllowed()` always returns true and
both call sites fall through to the real install. Same length, instruction
boundaries intact, verifier-clean.

In bytes, the sequence `12 10 df 00 00 01 0f 00` becomes `12 10 de 00 00 01 0f 00`
(i.e. flip the single `df` → `de`).

## Doing it

`services.jar` is **stripped** (only a manifest); the real dex lives — quickened —
in `oat/arm/services.vdex`. Steps:

### 1. Pull the framework files out of your `stock-system.img`

```bash
DBG=$(command -v debugfs || echo /opt/homebrew/opt/e2fsprogs/sbin/debugfs)
# NB: inside the system image, paths are /framework/... (the partition mounts at /system)
$DBG -R "dump /framework/services.jar          services.jar"          stock-system.img
$DBG -R "dump /framework/oat/arm/services.vdex  services.vdex"         stock-system.img
```

### 2. De-quicken the vdex → a normal dex

```bash
vdexExtractor -i services.vdex -o dequick/ --ignore-crc-error
# → dequick/services_classes.dex   (a standard, standalone dex)
```
(`--ignore-crc-error` is expected: un-quickening changes bytes, so the recorded
location checksum no longer matches. We recompute checksums ourselves next.)

### 3. Patch the gate + fix the dex checksums

```bash
python3 scripts/patch_install_gate.py dequick/services_classes.dex classes.dex
```

The script finds the unique `12 10 df 00 00 01 0f 00` pattern, flips `df`→`de`,
then recomputes the dex Adler-32 checksum (offset 8) and SHA-1 signature
(offset 12). It refuses to run if the pattern isn't unique.

### 4. Rebuild `services.jar` with the patched dex

```bash
mkdir jarbuild && cd jarbuild
unzip -o ../services.jar            # recovers META-INF/MANIFEST.MF
cp ../classes.dex .
zip -X -q services-patched.jar classes.dex META-INF/MANIFEST.MF
cd ..
```

### 5. Write it into a copy of the system image + drop the stale `oat`

The stock `oat` was compiled with `--compiler-filter=speed-profile` (it contains
native code), so you must remove `services.{odex,vdex,art}` to force the runtime
to use your patched `classes.dex` from the jar. See
[`scripts/deploy_to_system.sh`](../scripts/deploy_to_system.sh), which:

- copies `stock-system.img` → `system-patched.img`
- `rm`s `/framework/oat/arm/services.{odex,vdex,art}`, the old `services.jar`
  and `services.jar.prof`
- `write`s the patched jar to `/framework/services.jar`
- sets mode `0644`, uid/gid `0`, and the SELinux context
  `u:object_r:system_file:s0`
- runs `e2fsck -fn` to confirm the filesystem is still clean

```bash
scripts/deploy_to_system.sh stock-system.img jarbuild/services-patched.jar system-patched.img
```

### 6. Flash it via lk2nd and reboot

```bash
fastboot flash system system-patched.img      # with lk2nd running
fastboot reboot
```

First boot is slower (the runtime recompiles `services.jar` into `/data`, since
`/system` is read-only and the prebuilt `oat` is gone). Then:

```bash
adb install some.apk          # → Success
```

## Verifying it worked

```bash
adb install F-Droid.apk                              # Performing Streamed Install / Success
adb shell pm list packages | grep fdroid             # package:org.fdroid.fdroid
adb pull /system/framework/services.jar live.jar     # classes.dex sha256 == your patched dex
```

## If it bootloops
`system` is read-only and recoverable: boot lk2nd and
`fastboot flash system stock-system.img`. You're back to stock.

## Notes
- `pm install-create` with no args still prints `INSTALL_FAILED_NOT_SUPPORT` via a
  separate path. Cosmetic — `adb install` / `cmd package install*` work.
- No root, no boot-image surgery, SELinux stays enforcing. The patch only removes
  a vendor-added `user`-build check in the shell command handler.
