# v7 on top of the v6 tree: shorter Knox Guard wait, then compile profiles that match the patched jars
# Usage: build7.sh REPO_DIR IMAGE_DIR
set -eu
W=/root/a40port; C=$W/out/system; S=$C/system; R=$1; T=$2; Q=$W/v7/prof; mkdir -p "$Q"
fix() { # profile, then the jars or apk it describes
  p=$1; shift; o="$Q/$(basename "$p")"; [ -e "$o.orig" ] || cp "$p" "$o.orig"
  python3 -I "$R/patches/art/fix_profile.py" "$o.orig" "$o" "$@"
  c=$(getfattr -h --only-values -n security.selinux "$p" | tr -d '\0'); cat "$o" > "$p"; setfattr -h -n security.selinux -v "$c" "$p"; cmp "$o" "$p"
}
j=$S/framework/services.jar; [ -e "$Q/services.jar.orig" ] || cp "$j" "$Q/services.jar.orig"
python3 -I "$R/patches/knoxguard/shorten_wait.py" "$Q/services.jar.orig" "$Q/services.jar"
c=$(getfattr -h --only-values -n security.selinux "$j" | tr -d '\0'); cat "$Q/services.jar" > "$j"; setfattr -h -n security.selinux -v "$c" "$j"; cmp "$Q/services.jar" "$j"
fix "$S/etc/boot-image.prof" "$S/framework/framework.jar" "$S/framework/telephony-common.jar"
for p in "$S"/framework/*.jar.prof "$S"/priv-app/*/*.apk.prof; do echo "-- ${p##*/}"; fix "$p" "${p%.prof}"; done
I=$W/out/system-v7.img; rm -f "$I"
mkfs.erofs -zlz4hc -T1640995200 --quiet "$I" "$C"
s=$(stat -c %s "$I"); echo "size $s of 5158993920"; [ "$s" -le 5158993920 ]
fsck.erofs "$I" >/dev/null && echo "fsck ok"
cp "$I" "$T/system-v7.img"; sha256sum "$I" "$T/system-v7.img"; echo BUILD7-OK
