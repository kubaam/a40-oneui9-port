set -e
W=/root/a40port; C=$W/out/system; S=$C/system; T="$OUT/port-oneui9/images"; F=$WORK
lab(){ setfattr -h -n security.selinux -v "$1" "$2"; }; edit(){ c=$(getfattr -h --only-values -n security.selinux "$1" | tr -d '\0'); cat > "$W/tmp.e"; cat "$W/tmp.e" > "$1"; lab "$c" "$1"; }
# 1. leftovers of the A50 port out, matching KernelSU manager in
mkdir -p $W/removed; for f in $S/etc/preinst/URUpdater.apk $S/etc/preinst_opt/{APatch,SukiSU,KernelSU,DynamicIsland}.apk; do [ -e $f ] && mv $f $W/removed/; done
cp $F/ksu/ksu.apk $S/etc/preinst/KernelSU.apk; chmod 644 $S/etc/preinst/KernelSU.apk; lab "$(getfattr -h --only-values -n security.selinux $S/etc/preinst/SamsungClock.apk | tr -d '\0')" $S/etc/preinst/KernelSU.apk
# 2. setup wizard on by default, performance manager without A40 tables off
sed 's/\[ "\$setupwiz" != 1 \]/[ "$setupwiz" = 0 ]/' $S/etc/ur_setupmode.sh | edit $S/etc/ur_setupmode.sh; grep -c 'setupwiz" = 0' $S/etc/ur_setupmode.sh
sed -e 's/^if \[ "\$setupwiz" = 1 \]; then/if [ "$setupwiz" != 0 ]; then/' -e '0,/^M=\/data/s//pm disable-user --user 0 com.sec.android.sdhms >\/dev\/null 2>\&1\nM=\/data/' $S/etc/ur_firstboot.sh | edit $S/etc/ur_firstboot.sh; grep -nE 'setupwiz" != 0|sdhms' $S/etc/ur_firstboot.sh
# 3. ADB closed: needs authorisation, no root, not forced on
rm -f $S/etc/init/zz-forceadb.rc; sed -e 's/^ro.adb.secure=0/ro.adb.secure=1/' -e 's/^ro.secure=0/ro.secure=1/' -e 's/^persist.sys.usb.config=adb$/persist.sys.usb.config=mtp/' $S/build.prop | edit $S/build.prop; grep -nE '^ro.(adb.)?secure|^persist.sys.usb.config|debuggable' $S/build.prop
# 4. name
sed -e 's/Galaxy A50</Galaxy A40</' -e 's/A3LSMA505FN/A3LSMA405FN/' $S/etc/floating_feature.xml | edit $S/etc/floating_feature.xml
# 5. SELinux: enforce for every app domain except system_app/platform_app, and for shell
D=$S/etc/selinux; python3 - $D/mapping/202604.cil <<'P' | edit $D/mapping/202604.cil
import re,sys
t=open(sys.argv[1]).read(); keep=[];n=[]
for l in t.split('\n'):
    m=re.match(r'\(typepermissive (\S+?)\)$',l)
    if m and m[1] not in('system_app','platform_app') and (re.search(r'_app(_\d+)?(_all)?$|^untrusted_|^isolated_|^ephemeral_|^sdk_sandbox|^webview_zygote$|^shell$',m[1])): n.append(m[1]); continue
    keep.append(l)
print('\n'.join(keep),end=''); print(len(n),'enforcing:',' '.join(sorted(n)),file=sys.stderr)
P
X=$S/system_ext/etc/selinux; V=$W/mnt/vfin; mkdir -p $V; umount $V 2>/dev/null || true; mount -o ro,loop "$T/vendor-working.img" $V
/root/src/selinux/secilc/secilc $D/plat_sepolicy.cil -m -M true -G -N -c 30 $D/mapping/202604.cil $D/plat_sepolicy_genfs_202504.cil $D/plat_sepolicy_genfs_202604.cil $X/system_ext_sepolicy.cil $V/etc/selinux/plat_pub_versioned.cil $V/etc/selinux/vendor_sepolicy.cil -o /tmp/f.bin -f /dev/null && echo POLICY-OK; umount $V
rm -f $W/out/system-v4.img; mkfs.erofs -zlz4hc -T1640995200 --quiet $W/out/system-v4.img $C; fsck.erofs $W/out/system-v4.img | tail -1
s=$(stat -c %s $W/out/system-v4.img); [ $s -le 5158993920 ]; cp $W/out/system-v4.img "$T/"; h=$(sha256sum "$T/system-v4.img" | cut -c1-64); echo $h > $F/flash/v4.sha; echo "$s $((s/4096))" > $F/flash/v4.size; echo "$h $s BUILD4-OK"
