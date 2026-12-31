# One UI 9 (Android 17) pro Samsung Galaxy A40 (SM-A405FN)

[![Latest release](https://img.shields.io/github/v/release/kubaam/a40-oneui9-port?label=download)](https://github.com/kubaam/a40-oneui9-port/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/kubaam/a40-oneui9-port/total)](https://github.com/kubaam/a40-oneui9-port/releases)
[![Stars](https://img.shields.io/github/stars/kubaam/a40-oneui9-port)](https://github.com/kubaam/a40-oneui9-port/stargazers)
![Android 17](https://img.shields.io/badge/Android-17-3DDC84?logo=android&logoColor=white)
![One UI 9](https://img.shields.io/badge/One%20UI-9.0-1428A0?logo=samsung&logoColor=white)

[English](README.md) · **Česky**

**Samsung u Galaxy A40 skončil na Androidu 11. S touhle romkou na něm běží One UI 9 s Androidem 17**, včetně TWRP, rootu přes KernelSU a aplikací Googlu.

![One UI 9 s Androidem 17 na Galaxy A40: plocha, aplikace, informace o softwaru a Nastavení](docs/screenshots.png)

**[Stáhnout](https://github.com/kubaam/a40-oneui9-port/releases/latest)**

Pokud ti to oživilo starou A40, dej repu ⭐, ať ho najdou i další majitelé.

Neoficiální port, Samsung s ním nemá nic společného. Systém: One UI 9 ze S26 FE přes [port pro Galaxy A50](https://github.com/shumway66/a50-oneui9-port). Kernel a ovladače: [LineageOS 24 pro A40](https://github.com/Exynos7885-aosp/ota/releases). Hotové obrazy už mají všechny opravy v sobě, složka `patches/` ukazuje, jak vznikly.

## Nejdřív si přečti

- **Instalace smaže celý telefon.** Odemčení bootloaderu navíc natrvalo spálí Knox. Samsung Pay a Zabezpečená složka už nikdy nepůjdou a některé další samsungí nebo bankovní aplikace se můžou odmítnout spustit.
- Jen pro **SM-A405FN**. Vyvinuto a vyzkoušeno na jednom telefonu.
- SELinux je zapnutý, ale systémové části a ovladače mají zatím volnější pravidla. Neber to jako bezpečný telefon na bankovnictví.
- Instalační skript proběhl na zkušebním telefonu přes stávající systém, se zachováním dat. Čistá instalace s úvodním průvodcem zatím vyzkoušená není.
- Bez záruky. Měj po ruce originální firmware a Odin.

## Co funguje

Ověřeno na jednom SM-A405FN přesně s tímhle obrazem systému:

| Funkce | Stav |
|---|---|
| Start, restart, plocha a zamykací obrazovka | Funguje |
| Samsung fotoaparát: zadní, přední a širokoúhlé fotky, video 1080p30 se zvukem | Funguje. Fotí po jednom snímku, noční skládání více snímků je vypnuté, protože se při testech zasekávalo |
| Wi-Fi, internet | Funguje |
| Bluetooth | Zapne se, párování nezkoušeno |
| NFC | Zapne se, čtení štítků ani placení nezkoušeno |
| Otisk prstu | Služba čidla běží, přidání otisku nezkoušeno |
| Reproduktor, sluchátko, mikrofony | Systém je vidí, video nahrává zvuk. Poslechem neposouzeno |
| Vibrace | Ovladač je přijme, v ruce nevyzkoušeno |
| Hovory, SMS, mobilní data | **Neověřeno**, bez SIM. Modem běží bez pádů |
| Přihlášení ke Googlu, Play Integrity | **Neověřeno** |
| Všech 30 aplikací z nabídky | Otevřou se bez pádu |
| Nastavení | Všech 23 sekcí, 116 klepnutí, žádný pád |

Výchozí jsou Samsung Zprávy, Internet, Telefon a plocha One UI. V Informacích o telefonu zůstává model `SM-S741B`, protože podle něj Galaxy Store vybírá aplikace pro One UI 9. Telefon se jmenuje Galaxy A40.

## Instalace

Potřebuješ počítač s [platform-tools](https://developer.android.com/tools/releases/platform-tools), datový kabel a aspoň 60 % baterie. Na Windows ještě ovladač Samsung USB a Odin.

1. **Zálohuj** si z telefonu všechno, co chceš zachovat.
2. **Odemkni bootloader.** Nastavení > Informace o telefonu > Informace o softwaru, klepni 7× na *Číslo sestavení*. V Možnostech pro vývojáře zapni *Odemknutí OEM*. Vypni telefon, drž *Hlasitost nahoru + dolů* a připoj kabel, pak dlouze stiskni *Hlasitost nahoru* a potvrď. Telefon se smaže. Jednou ho spusť a připoj k internetu, jinak může TWRP odmítnout.
3. **Nahraj TWRP.** Znovu do download režimu, jednou stiskni *Hlasitost nahoru*. V Odinu dej `AP_TWRP_A40.tar` do *AP*, vypni *Auto Reboot* a dej *Start*.
4. **Hned do TWRP.** Drž *Hlasitost dolů + Zapínání*, dokud nezhasne displej, a okamžitě pak *Hlasitost nahoru + Zapínání*.
5. **Naformátuj data.** *Wipe > Format Data*, napiš `yes`. Pak *Reboot > Recovery*.
6. **Slož obraz systému** (kvůli limitu GitHubu 2 GB je rozdělený):
   - Windows: `cmd.exe /d /c "copy /b system.img.xz.001+system.img.xz.002 system.img.xz"`
   - Linux, macOS: `cat system.img.xz.0* > system.img.xz`

   `system.img.xz` a `vendor.img.xz` rozbal v 7-Zipu nebo přes `xz -d`.
7. **Zkopíruj a nainstaluj:**
   ```
   adb shell mkdir -p /data/a40
   adb push system.img vendor.img boot.img dtb.img dtbo.img SHA256SUMS install.sh /data/a40/
   adb shell sh /data/a40/install.sh
   ```
   Pokračuj, jen když je poslední řádek `DONE`. Skript všechno zpětně přečte: na zkušebním telefonu se při jednom zápisu potichu ztratilo 24 MB a tahle kontrola to odhalila.
8. `adb shell rm -r /data/a40` a `adb reboot`. První start trvá několik minut.

**Root:** KernelSU je přímo v kernelu a jeho aplikace je předinstalovaná. ADB je zapnuté, každý počítač se musí povolit na displeji.

**Telefon se pořád vrací do TWRP?** Zopakuj krok 7. Když to nepomůže, nahraj Odinem originální firmware.

Co přesně bylo rozbité a proč, je v tabulce [v anglickém návodu](README.md#what-was-fixed-and-why). Zdrojové kódy kernelu a poděkování tamtéž.

## Výkon

Změřeno na telefonu, medián ze 3 studených startů:

- Až budeš telefon chvíli používat, spusť `adb shell cmd package bg-dexopt-job` (asi 10 minut, na nabíječce). Zprávy, Galerie a Soubory pak startovaly o 11 až 14 % rychleji, ostatní aplikace stejně nebo o něco rychleji.
- Nevynucuj plný překlad aplikací (`cmd package compile -m speed`). Většina pak startovala pomaleji, Nastavení až o 42 %. Vrátí to `cmd package compile --reset <balíček>`.
- Diagnostika Samsungu `networkdiagnostic` zamrzá při každém spuštění, protože čeká na modemovou službu, kterou tenhle telefon nemá. Vypni ji: `adb shell pm disable-user --user 0 com.samsung.android.networkdiagnostic`.
- Vypnutí rozmazaného pozadí nemělo měřitelný vliv.
- Známé omezení: asi 30 % snímků lišty oznámení se opozdí kvůli výpočtům samotného SystemUI. Při posouvání Nastavení jsou to 4 %.

**Novinky ve v7:**

- Kompilační profily neseděly na upravený framework, takže je ART ignoroval a ze `services.jar` zkompiloval jen 190 KB. S opravenými kontrolními součty jsou to 4 MB. `patches/art/`, `build/build7.sh`
- Procesor při dotyku a spuštění aplikace zrychlí. `patches/vendor/`
- Telefon startuje 45 sekund místo asi 2 minut. Knox Guard čekal 3 x 25 s na bezpečnostní službu, kterou A40 nemá. Limit je teď 1 s, samotný zámek se nemění. `patches/knoxguard/`
- USB po startu funguje samo a startovací obrazovka už nepadá. `patches/vendor/`
- Medián studeného startu, v6 a v7: Telefon 1325 a 804 ms, Nastavení 880 a 706, Soubory 762 a 516, Galerie 559 a 418, Kontakty 687 a 531, Hodiny 179 a 139, Zprávy 741 a 675, Kamera 699 a 686.
- `ro.config.low_ram=false` nic měřitelného nepřineslo a ubralo 185 MB dostupné paměti, proto zůstává `true`.
- **Přechod z v6 bez formátování dat:** před restartem smaž v TWRP `/data/misc/apexdata/com.android.art/dalvik-cache`, jinak se dál používá starý kompilát frameworku.
- **Volitelně po instalaci:** fotky, videa, hudba, kontakty a e-mail se otevřou v Samsung aplikacích bez výběru:
  ```
  adb push defaults.jar /data/local/tmp/
  adb shell CLASSPATH=/data/local/tmp/defaults.jar app_process / Defaults
  ```
