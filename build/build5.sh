# v5 on top of the tree left by build4.sh
set -e
W=/root/a40port; C=$W/out/system; S=$C/system; F=$WORK; T="$OUT/port-oneui9/images"
lab(){ setfattr -h -n security.selinux -v "$1" "$2"; }; get(){ getfattr -h --only-values -n security.selinux "$1" | tr -d '\0'; }
edit(){ c=$(get "$1"); cat > "$W/tmp.e"; cat "$W/tmp.e" > "$1"; lab "$c" "$1"; }
# Bluetooth module without the endless service wait and the self-deadlock
c=$(get $S/apex/com.android.bt.apex); [ -e $W/removed/com.android.bt.apex ] || cp $S/apex/com.android.bt.apex $W/removed/; cat $F/flash/com.android.bt.apex > $S/apex/com.android.bt.apex; lab "$c" $S/apex/com.android.bt.apex
# Samsung apps preinstalled on first boot, Samsung defaults, no Open Camera
c=$(get $S/etc/preinst/SamsungClock.apk)
for n in sbrowser messages calendar notes calculator recorder reminder; do cp $F/sapps/$n.apk $S/etc/preinst/Samsung_$n.apk; chmod 644 $S/etc/preinst/Samsung_$n.apk; lab "$c" $S/etc/preinst/Samsung_$n.apk; done
[ ! -e $S/etc/preinst_opt/OpenCamera.apk ] || mv $S/etc/preinst_opt/OpenCamera.apk $W/removed/
python3 - $S/etc/ur_firstboot.sh <<'P' | edit $S/etc/ur_firstboot.sh
import sys
t=open(sys.argv[1]).read()
t=t.replace('pm disable-user --user 0 com.sec.android.sdhms >/dev/null 2>&1\n','')
t='\n'.join(l for l in t.split('\n') if 'OpenCamera.apk' not in l)
d='''# Samsung apps are the defaults
cmd role add-role-holder --user 0 android.app.role.SMS com.samsung.android.messaging >> $L 2>&1
cmd role add-role-holder --user 0 android.app.role.BROWSER com.sec.android.app.sbrowser >> $L 2>&1
'''
if 'role.SMS' not in t: assert t.count('\ntouch $M\n')==1; t=t.replace('\ntouch $M\n','\n'+d+'touch $M\n')
print(t,end='')
P
sh -n $S/etc/ur_firstboot.sh; grep -nE 'role\.|sdhms|OpenCamera|^touch' $S/etc/ur_firstboot.sh; cat $S/etc/init/zz-bootlog.rc
grep -c PPP $S/cameradata/camera-feature.xml; grep -nE '^ro.(adb.)?secure|^persist.sys.usb.config' $S/build.prop; find $C -name '*.e' | head -2
rm -f $W/out/system-v5.img; mkfs.erofs -zlz4hc -T1640995200 --quiet $W/out/system-v5.img $C; s=$(stat -c %s $W/out/system-v5.img); echo "size $s of 5158993920"; [ $s -le 5158993920 ]; echo "$s $((s/4096))" > $F/flash/v5.size; echo BUILD5-OK
