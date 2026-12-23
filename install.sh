#!/sbin/sh
# Galaxy A40 (SM-A405FN) One UI 9 installer. Run inside TWRP: sh /data/a40/install.sh
# Checks every file, writes it, reads it back from the chip and rewrites 64 MB pieces that did not stick.
cd "$(dirname "$0")" || exit 1
B=/dev/block/by-name; C=67108864
die() { echo "STOP: $1"; exit 1; }
case "$(getprop ro.product.device) $(getprop ro.build.product)" in *a40*) ;; *) die "this is not a Galaxy A40";; esac
for f in vendor boot dtb dtbo system; do
  [ -s $f.img ] || die "$f.img is missing"; [ -b "$(readlink -f $B/$f)" ] || die "partition $f not found"
  want=$(awk -v f=$f.img '$2 == f || $2 == "*" f { print $1 }' SHA256SUMS); [ ${#want} = 64 ] || die "no checksum for $f.img in SHA256SUMS"
  [ "$(sha256sum $f.img | cut -c1-64)" = "$want" ] || die "$f.img is damaged, copy it again"
  echo "$f.img ok"
done
umount /system_root /system /vendor 2>/dev/null
for f in vendor boot dtb dtbo system; do
  P=$(readlink -f $B/$f); echo "writing $f"; dd if=$f.img of=$P bs=4194304 2>/dev/null; sync
  t=0; bad=1
  while [ $bad != 0 ] && [ $t -lt 4 ]; do
    t=$((t+1)); bad=0; i=0; echo 3 > /proc/sys/vm/drop_caches
    while :; do
      dd if=$f.img of=/tmp/part bs=$C skip=$i count=1 2>/dev/null; z=$(stat -c %s /tmp/part); [ "$z" -gt 0 ] || break
      if [ "$(md5sum < /tmp/part)" != "$(dd if=$P bs=$C skip=$i count=1 2>/dev/null | head -c $z | md5sum)" ]; then bad=$((bad+1)); dd if=/tmp/part of=$P bs=$C seek=$i 2>/dev/null; sync; fi
      i=$((i+1))
    done
  done
  rm -f /tmp/part; [ $bad = 0 ] || die "$f could not be written correctly, do not reboot"
  echo "$f verified"
done
echo "DONE"
