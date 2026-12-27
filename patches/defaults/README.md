# Samsung apps as defaults

`Defaults.java` registers the Samsung apps as preferred through the package manager, so no chooser appears. It only needs ADB, not root.

Build: `javac --release 11 -cp android.jar -d out Defaults.java`, then `d8 --min-api 30 --lib android.jar --output defaults.jar out/Defaults.class`

Run: `adb push defaults.jar /data/local/tmp/` and `adb shell CLASSPATH=/data/local/tmp/defaults.jar app_process / Defaults`

Undo for one app: `adb shell pm clear-package-preferred-activities <package>`
