#!/usr/bin/env bash
#
# deploy_to_system.sh — write a patched services.jar into a copy of the MP02
# system image, remove the stale precompiled oat, and fix perms + SELinux context.
#
# Usage:
#   deploy_to_system.sh <stock-system.img> <patched-services.jar> <out-system.img>
#
# Requires e2fsprogs (debugfs, e2fsck). On macOS: brew install e2fsprogs.
#
# It operates on a COPY; your stock image is left untouched as a backup.
set -euo pipefail

if [ $# -ne 3 ]; then
  sed -n '2,12p' "$0"; exit 1
fi
STOCK="$1"; JAR="$2"; OUT="$3"

DBG="$(command -v debugfs || echo /opt/homebrew/opt/e2fsprogs/sbin/debugfs)"
FSCK="$(command -v e2fsck || echo /opt/homebrew/opt/e2fsprogs/sbin/e2fsck)"
[ -x "$DBG" ]  || { echo "debugfs not found (install e2fsprogs)"; exit 1; }

WORK="$(mktemp -d)"
SELV="$WORK/selinux_system_file.bin"
CMDS="$WORK/cmds.txt"
# SELinux label for /system files: exactly 26 bytes (25 chars + trailing NUL)
printf 'u:object_r:system_file:s0\0' > "$SELV"

echo "[*] copying $STOCK -> $OUT"
cp "$STOCK" "$OUT"

cat > "$CMDS" <<EOF
rm /framework/oat/arm/services.odex
rm /framework/oat/arm/services.vdex
rm /framework/oat/arm/services.art
rm /framework/services.jar
rm /framework/services.jar.prof
write $JAR /framework/services.jar
sif /framework/services.jar mode 0100644
sif /framework/services.jar uid 0
sif /framework/services.jar gid 0
ea_set -f $SELV /framework/services.jar security.selinux
quit
EOF

echo "[*] applying debugfs edits"
"$DBG" -w -f "$CMDS" "$OUT"

echo "[*] verifying"
"$DBG" -R "stat /framework/services.jar" "$OUT" 2>/dev/null | grep -iE "mode|user|group|size:"
"$DBG" -R "ea_get /framework/services.jar security.selinux" "$OUT" 2>&1 | grep -v "^debugfs"
if "$DBG" -R "ls -l /framework/oat/arm" "$OUT" 2>/dev/null | grep -qi services; then
  echo "!! services.* still present in oat/arm — expected them removed"; exit 1
else
  echo "    oat/arm/services.* removed OK"
fi

echo "[*] e2fsck"
"$FSCK" -fn "$OUT" || true

rm -rf "$WORK"
echo "[*] done: $OUT"
echo "    flash with lk2nd running:  fastboot flash system $OUT && fastboot reboot"
