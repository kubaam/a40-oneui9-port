# One UI 9 (Android 17) custom ROM for the Samsung Galaxy A40 (SM-A405FN)

[![Latest release](https://img.shields.io/github/v/release/kubaam/a40-oneui9-port?label=download)](https://github.com/kubaam/a40-oneui9-port/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/kubaam/a40-oneui9-port/total)](https://github.com/kubaam/a40-oneui9-port/releases)
[![Stars](https://img.shields.io/github/stars/kubaam/a40-oneui9-port)](https://github.com/kubaam/a40-oneui9-port/stargazers)
![Android 17](https://img.shields.io/badge/Android-17-3DDC84?logo=android&logoColor=white)
![One UI 9](https://img.shields.io/badge/One%20UI-9.0-1428A0?logo=samsung&logoColor=white)

**English** · [Česky](README.cs.md)

**Samsung stopped the Galaxy A40 at Android 11. This port runs One UI 9 on Android 17 on it**, with TWRP, KernelSU root and the Google apps.

![One UI 9 with Android 17 on the Galaxy A40: home screen, apps, software information and Settings](docs/screenshots.png)

- **Current Samsung software:** One UI 9.0 with the Samsung Camera, Gallery, Phone, Messages and Internet as defaults
- **Working hardware:** rear, front and ultrawide camera, 1080p video and Wi-Fi. NFC and Bluetooth turn on. [Full list, including what is untested](#what-works)
- **Fast enough for daily apps:** 45-second start, Settings open in 0.7 s, Phone in 0.8 s. [Measurements](#performance)
- **Safe installer:** checks every file and reads each partition back
- **Everything documented:** every fix with its cause, in `patches/`

**[Download](https://github.com/kubaam/a40-oneui9-port/releases/latest)** · **[Install guide](#install)** · **[Questions](#questions)**

If this gave your A40 a second life, a ⭐ helps other owners find it.

Unofficial port, not made or endorsed by Samsung. System: One UI 9 from the S26 FE by way of the [Galaxy A50 port](https://github.com/shumway66/a50-oneui9-port). Kernel and vendor: [LineageOS 24 for the A40](https://github.com/Exynos7885-aosp/ota/releases). Everything below is already patched in the released images; the `patches/` folder shows how.

## Read this first

- **Installing erases the phone.** Unlocking the bootloader also trips Knox for good. Samsung Pay and Secure Folder will not work again, and other Samsung or banking apps may refuse to run.
- Only for **SM-A405FN**. Developed and tested on one phone.
- SELinux is enforcing, but system and vendor domains are still permissive. Do not treat this as a secure phone for banking.
- The installer was run on the test phone over an existing install, keeping its data. A clean install with the setup wizard has not been tried yet.
- No warranty. Have the stock firmware and Odin ready.

## What works

Checked on one SM-A405FN with this exact system image:

| Feature | State |
|---|---|
| Boot, reboot, home and lock screen | Works |
| Samsung Camera: rear, front, ultrawide photos, 1080p30 video with sound | Works. Photos are single frame, the night-shot merging is off because it hung during testing |
| Wi-Fi, internet | Works |
| Bluetooth | Turns on, pairing not tested |
| NFC | Turns on, no tag or payment tested |
| Fingerprint | Sensor service runs, enrolling not tested |
| Speaker, earpiece, microphones | Detected, video records sound. Not judged by ear |
| Vibration | The driver accepts it, not felt by a person |
| Calls, SMS, mobile data | **Not tested**, no SIM. The modem runs without crashing |
| Google sign-in, Play Integrity | **Not tested** |
| All 30 launcher apps | Open without a crash |
| Settings | All 23 sections, 116 taps, no crash |

Samsung Messages, Internet, Phone and One UI Home are the defaults. About phone still shows model `SM-S741B`, because the Galaxy Store picks One UI 9 apps by it. The phone's name is Galaxy A40.

## Install

You need: a Windows, Linux or macOS computer with [platform-tools](https://developer.android.com/tools/releases/platform-tools), a data cable, 60% battery. On Windows also the Samsung USB driver and Odin.

1. **Back up** everything you need from the phone.
2. **Unlock the bootloader.** Settings > About phone > Software information, tap *Build number* 7 times. In Developer options turn on *OEM unlocking*. Power off, hold *Volume Up + Volume Down* and plug in the cable, then long-press *Volume Up* and confirm. The phone is erased. Start it once and connect it to the internet, or TWRP may be refused.
3. **Flash TWRP.** Enter download mode again, press *Volume Up* once. In Odin put `AP_TWRP_A40.tar` in *AP*, turn off *Auto Reboot* and press *Start*.
4. **Go straight to TWRP.** Hold *Volume Down + Power* until the screen goes black, then at once *Volume Up + Power*.
5. **Format data.** *Wipe > Format Data*, type `yes`. Then *Reboot > Recovery*.
6. **Put the image back together** (the release splits it because of GitHub's 2 GB limit):
   - Windows: `cmd.exe /d /c "copy /b system.img.xz.001+system.img.xz.002 system.img.xz"`
   - Linux, macOS: `cat system.img.xz.0* > system.img.xz`

   Unpack `system.img.xz` and `vendor.img.xz` with 7-Zip or `xz -d`.
7. **Copy and install:**
   ```
   adb shell mkdir -p /data/a40
   adb push system.img vendor.img boot.img dtb.img dtbo.img SHA256SUMS install.sh /data/a40/
   adb shell sh /data/a40/install.sh
   ```
   Continue only if the last line is `DONE`. The script reads everything back: on the test phone one write silently lost 24 MB, and this caught it.
8. `adb shell rm -r /data/a40` and `adb reboot`. The first start takes a few minutes.
9. **Optional, once Android runs:** open photos, videos, music, contacts and mail in the Samsung apps without a chooser. `patches/defaults/` has the source.
   ```
   adb push defaults.jar /data/local/tmp/
   adb shell CLASSPATH=/data/local/tmp/defaults.jar app_process / Defaults
   ```

**Root:** KernelSU is built into the kernel and its manager is preinstalled. ADB is on, and each computer has to be allowed on the phone.

**Phone keeps returning to TWRP?** Run step 7 again. If that does not help, flash the stock firmware with Odin.

## Performance

Measured on the phone, median of 3 cold starts:

- Once the phone has been used for a while, run `adb shell cmd package bg-dexopt-job` (about 10 minutes, on the charger). Compared with before, Messages, Gallery and My Files started 11 to 14 % faster, the other apps the same or slightly faster.
- Do not force a full compile (`cmd package compile -m speed`) of apps. Most of them started slower afterwards, up to 42 % for Settings. `cmd package compile --reset <package>` undoes it.
- Samsung's `networkdiagnostic` freezes at every start because it waits for a modem service this phone does not have. Turn it off: `adb shell pm disable-user --user 0 com.samsung.android.networkdiagnostic`.
- Turning window blur off made no measurable difference.
- Known limit: 30 to 38 % of the notification shade's frames are late, because of SystemUI's own work on the CPU. Scrolling Settings: 3 %.

**New in v7:**

- The compile profiles did not match the patched framework, so ART ignored them and compiled only 190 KB of `services.jar`. With corrected checksums it is 4 MB. `patches/art/`, `build/build7.sh`
- The CPU speeds up on touch and app launch. `patches/vendor/`
- Starting the phone takes 45 seconds instead of about 2 minutes. Knox Guard waited 3 x 25 s for a security service the A40 does not have. The limit is now 1 s, the lock itself is unchanged. `patches/knoxguard/`
- Median cold start, v6 to v7: Phone 1325 to 804 ms, Settings 880 to 706, My Files 762 to 516, Gallery 559 to 418, Contacts 687 to 531, Clock 179 to 139, Messages 741 to 675, Camera 699 to 686.
- `ro.config.low_ram=false` gave no measurable gain and left 185 MB less memory available, so it stays `true`.
- **Updating from v6 without formatting data:** delete `/data/misc/apexdata/com.android.art/dalvik-cache` in TWRP before the reboot, or the old compiled framework stays in use.

## What was fixed, and why

| Part | Cause | Fix |
|---|---|---|
| Samsung Camera | The app asks for four YUV streams, the HAL takes three. Its Samsung mode takes four but freezes the ISP and panics the kernel. The shutter event never arrived. | HAL wrapper, `patches/camera/` |
| Video | The encoder's capacity check fails on this kernel | `patches/codec/` |
| Bluetooth, whole phone freezing | Endless wait for a Samsung service the A40 does not have, plus a debug log that deadlocks the Bluetooth thread | `patches/bluetooth/` |
| Modem | LineageOS ships a stub of `vendor.samsung.hardware.radio` that ignores arguments, even for dialling | Samsung's library from the A50 |
| Earpiece, call microphone | Samsung reads `audio_policy_configuration_sec.xml`, the A40 only has the name without `_sec` | Copied under the new name |
| "Device Health Manager keeps stopping" | No frequency tables | `patches/hyper/` |
| NFC | The feature was never announced | `patches/nfc/` |
| USB dead after boot | One UI asks for the `sec_charging` mode, the vendor had no rule for it | `patches/vendor/` |
| Boot animation | It started before its library was mounted and crashed | `patches/vendor/` |

`build/` and `tools/` hold the scripts as they were used, with paths from `$WORK` and `$OUT`. They document the work and are not a one-click build.

## Questions

**Can the Galaxy A40 get Android 17 or One UI 9?** Not from Samsung. This unofficial ROM is a way to run both on the SM-A405FN.

**Does it work on the SM-A405FM, SM-A405S or the Galaxy A50?** Only the SM-A405FN was tested, and the installer only checks for "a40". Do not flash it on another model. For the A50 use [the A50 port](https://github.com/shumway66/a50-oneui9-port).

**Is it rooted?** KernelSU is built into the kernel. You decide in its manager which apps get root.

**Do banking apps, Google Wallet or Samsung Pay work?** Samsung Pay does not, because Knox is tripped. Play Integrity and banking apps are untested, expect some to refuse.

**Do calls and mobile data work?** Not tested, there was no SIM in the test phone. If you try it, please [open an issue](https://github.com/kubaam/a40-oneui9-port/issues) with the result.

**How do I go back to stock?** Flash the official A405FN firmware with Odin. Knox stays tripped.

**How can I help?** Test the untested rows in [What works](#what-works) and report them, good or bad.

## Kernel source (GPL-2.0)

`boot.img` comes unmodified from [lineage-24.0-20261013-UNOFFICIAL-a40](https://github.com/Exynos7885-aosp/ota/releases/tag/a40-20261013-211715). Source: [Exynos7885-aosp/kernel_samsung_exynos7885](https://github.com/Exynos7885-aosp/kernel_samsung_exynos7885), branch `lineage-24.0`.

## Credits

shumway66 (A50 port), Exynos7885-aosp (LineageOS, kernel), TeamWin (TWRP), KernelSU. Samsung and Google own their software.
