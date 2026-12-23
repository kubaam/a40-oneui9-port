set -e
W=/root/a40port; C=$W/out/system; T="$OUT/port-oneui9/images"
grep -rn 'ro.vndk.version' $C/system/build.prop $C/system/system_ext/etc/build.prop $C/system/etc/prop.default 2>/dev/null || true
cp -a $C/system/build.prop $W/build.prop.v1; c=$(getfattr -h --only-values -n security.selinux $C/system/build.prop | tr -d '\0')
sed -i '/^ro\.vndk\.version=33$/d' $C/system/build.prop; setfattr -n security.selinux -v "$c" $C/system/build.prop
stat -c '%a %u %g' $W/build.prop.v1 $C/system/build.prop; diff $W/build.prop.v1 $C/system/build.prop || true
mkdir -p $C/cpefs; chmod 755 $C/cpefs; setfattr -n security.selinux -v "$(getfattr -h --only-values -n security.selinux $C/efs | tr -d '\0')" $C/cpefs; getfattr -h -n security.selinux $C/cpefs $C/system/build.prop 2>/dev/null
ls $C/system/apex | grep -i vndk || echo "no vndk apex"
rm -f $W/out/system-v2.img; mkfs.erofs -zlz4hc -T1640995200 --quiet $W/out/system-v2.img $C; fsck.erofs $W/out/system-v2.img | tail -1
s=$(stat -c %s $W/out/system-v2.img); [ $s -le 5158993920 ]; cp $W/out/system-v2.img "$T/"; cd "$T"; sha256sum system-v2.img | tee -a SHA256SUMS; echo "$s blocks $((s/4096)) BUILD2-OK"
