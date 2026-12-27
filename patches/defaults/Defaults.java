import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import java.util.List;

/** Makes the Samsung apps open without a chooser. Run over ADB, see README.md in this folder. */
public final class Defaults {
    private static final String VIEW = Intent.ACTION_VIEW;

    private static PackageManager pm;

    public static void main(String[] args) throws Exception {
        Class<?> thread = Class.forName("android.app.ActivityThread");
        android.os.Looper.prepareMainLooper();
        Object system = thread.getMethod("systemMain").invoke(null);
        pm = ((Context) thread.getMethod("getSystemContext").invoke(system)).getPackageManager();

        String camera = "com.sec.android.app.camera";
        set(camera, "android.media.action.STILL_IMAGE_CAMERA", null, null);
        set(camera, "android.media.action.VIDEO_CAMERA", null, null);
        for (String type : new String[] {"jpeg", "png", "webp", "gif", "heic", "bmp"}) {
            set("com.sec.android.gallery3d", VIEW, "content://media/external/images/media/1", "image/" + type);
        }
        for (String type : new String[] {"mp4", "3gpp", "webm", "x-matroska", "quicktime"}) {
            set("com.samsung.android.video", VIEW, "content://media/external/video/media/1", "video/" + type);
        }
        for (String type : new String[] {"mpeg", "mp4", "ogg", "x-wav", "flac", "aac"}) {
            set("com.sec.android.app.music", VIEW, "content://media/external/audio/media/1", "audio/" + type);
        }
        set("com.samsung.android.app.contacts", VIEW, null, "vnd.android.cursor.dir/contact");
        set("com.samsung.android.calendar", VIEW, "content://com.android.calendar/time/1", null);
        set("com.samsung.android.email.provider", Intent.ACTION_SENDTO, "mailto:a@example.com", null);
    }

    private static void set(String wanted, String action, String data, String type) throws Exception {
        Uri uri = data == null ? null : Uri.parse(data);
        Intent intent = new Intent(action);
        intent.setDataAndType(uri, type);
        List<ResolveInfo> found = pm.queryIntentActivities(intent, PackageManager.MATCH_DEFAULT_ONLY);
        ComponentName[] all = new ComponentName[found.size()];
        ComponentName choice = null;
        int match = 0;
        for (int i = 0; i < all.length; i++) {
            ResolveInfo info = found.get(i);
            all[i] = new ComponentName(info.activityInfo.packageName, info.activityInfo.name);
            match = Math.max(match, info.match);
            if (choice == null && info.activityInfo.packageName.equals(wanted)) {
                choice = all[i];
            }
        }
        String label = action + " " + data + " " + type;
        if (choice == null || all.length < 2) {
            System.out.println("skip  " + label + " (" + all.length + " apps)");
            return;
        }
        IntentFilter filter = new IntentFilter(action);
        filter.addCategory(Intent.CATEGORY_DEFAULT);
        if (type != null) {
            filter.addDataType(type);
        }
        if (uri != null) {
            filter.addDataScheme(uri.getScheme());
            if (type == null && uri.getAuthority() != null) {
                filter.addDataAuthority(uri.getAuthority(), null);
            }
        }
        pm.addPreferredActivity(filter, match & IntentFilter.MATCH_CATEGORY_MASK, all, choice);
        ResolveInfo now = pm.resolveActivity(intent, PackageManager.MATCH_DEFAULT_ONLY);
        boolean ok = now != null && now.activityInfo.packageName.equals(wanted);
        System.out.println((ok ? "ok    " : "FAIL  ") + label + " -> " + (now == null ? "nothing" : now.activityInfo.name));
    }
}
