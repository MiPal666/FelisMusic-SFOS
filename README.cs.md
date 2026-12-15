# FelisMusic pro Sailfish OS

[English](README.md) | **Čeština**

![Ikona FelisMusic](icons/172x172/harbour-felismusic.png)

**Tvoje knihovna YouTube Music na Sailfish OS, včetně Chromecast Audio a skupin
reproduktorů Google Cast.** Nativní aplikace Silica pro poslech na telefonu,
Bluetooth sluchátkách nebo reproduktorech Cast.

## Funkce

- Hledání v katalogu YouTube Music, knihovně a nahrané hudbě.
- Oblíbené skladby, playlisty, alba, interpreti, mixy, profily, podcasty a historie.
- Vytváření a úpravy vlastních playlistů, přidávání, odebírání a přesouvání skladeb.
- Fronta, náhodné přehrávání, opakování a mixy s doporučeními.
- Hodnocení aktuální skladby přímo z Fronty. Opětovným klepnutím na aktivní palec hodnocení zrušíš.
- Přepínání mezi telefonem a reproduktory či skupinami Cast.
- Ovládání z coveru, zamykací obrazovky a Bluetooth sluchátek.
- Nativní nabídky Sailfish OS, přihlášení přes Google, české a anglické rozhraní.

## Instalace 1.0.3-1

Po publikaci stáhni `harbour-felismusic-1.0.3-1.aarch64.rpm` z
[Releases](https://github.com/MiPal666/FelisMusic-SFOS/releases).
Zavři běžící aplikaci, otevři RPM na telefonu a potvrď instalaci.
Případně v adresáři se staženým RPM spusť:

```sh
sudo pkcon install-local harbour-felismusic-1.0.3-1.aarch64.rpm
```

Balíček je pro **aarch64**. Vývojová sestavení byla ověřena na **Jolla Phone 2026
se Sailfish OS 5.2.0.22**, včetně lokálního přehrávání, Castu, Bluetooth ovládání
a uloženého přihlášení. Jiné telefony ani starší Sailfish OS zatím ověřené nejsou.
Python 3.11 nebo novější a potřebné systémové komponenty řeší závislosti RPM.
Python knihovny aplikace a ARM64 Deno jsou přibalené; na telefonu není potřeba
virtuální prostředí ani ruční instalace přes pip.

## První spuštění

1. Bez přihlášení se otevře **Účet**. Zvol **Přihlásit se** a dokonči přihlášení přes Google.
2. Po ověření se automaticky otevře **Knihovna**. Při dalším startu se kontroluje uložené přihlášení.

Od verze 1.0.4 se uložená relace migruje do Sailfish Secrets chráněných zámkem zařízení.
Původní nešifrovaný soubor se odstraní až po ověřeném zápisu. Profil WebView je oddělený.
Před plánovaným návratem na 1.0.3 se odhlas v 1.0.4. Starší verze Secrets nečte;
po návratu i případném dalším přechodu na 1.0.4 počítej s novým přihlášením.
3. V horní nabídce najdeš akce stránky a **Přejít na…**. Krátká **Nápověda** je v nabídce Knihovny.
4. Klepnutím na skladbu spustíš poslech; klepnutím na název ve spodní liště otevřeš **Frontu**.
5. Ve **Zvukovém výstupu** zvol telefon nebo reproduktor/skupinu Cast ve stejné síti.

Hledání funguje i bez přihlášení. Osobní knihovna vyžaduje ověřený účet.
Dostupnost služby a přehratelného obsahu závisí na YouTube Music.

## Aktualizace yt-dlp

V **O aplikaci → Aktualizovat yt-dlp** můžeš ověřit, jestli je dostupná novější
stabilní verze. Na stejné stránce vidíš právě používanou verzi. Po úspěšném
stažení FelisMusic zavři a znovu spusť. Pokud už máš aktuální verzi nebo se
aktualizace nezdaří, aplikace to oznámí a dál používá dosavadní verzi.

Při startu FelisMusic lokálně porovná verzi z RPM a staženou verzi a použije
nejnovější kopii, která projde kontrolou integrity a načtením. Při shodě použije
kopii z RPM. Aktualizace stažené před verzí 1.0.4 nemají kontrolní manifest,
proto se nenačtou; ověřenou kopii stáhni znovu volbou Aktualizovat yt-dlp.
Zachovávají se dvě nejnovější ověřené kopie a všechny právě používané kopie;
starší kopie bez manifestu zůstávají pro případ návratu na původní RPM.
Aktualizace se ukládají do datového adresáře aplikace a stačí běžná uživatelská
oprávnění.

## Poznámky

- Dlouhé názvy na konci řádku plynule mizí; automatické rolování není zapnuté.
- Někteří interpreti nabízejí pouze alba/singly nebo výsledku chybí odkaz na interpreta.
- Na telefonu platí hlasitost aplikace i systému; hlasitost Castu ovládej v aplikaci.
- Nahrané jsou skladby již nahrané do YouTube Music; aplikace sama soubory nenahrává.
- Jde o nezávislého klienta, nikoli oficiální aplikaci Googlu nebo YouTube.

## Hlášení chyb

Do [Issues](https://github.com/MiPal666/FelisMusic-SFOS/issues) přilož verzi/sestavení
z **O aplikaci**, telefon a verzi Sailfish OS, přesný postup, očekávané a skutečné
chování a použitý výstup (telefon/Cast). Pomůže screenshot nebo příslušný log.
Nezveřejňuj hesla, soubory relace, cookies ani adresy streamů.

## Sestavení ze zdrojů

Nainstaluj Sailfish SDK s aarch64 targetem a v kořeni repozitáře spusť:

```sh
bash tools/build-rpm.sh
```

Výchozí target je `SailfishOS-5.1.0.11-aarch64.default`; změnit jej můžeš přes
`FELISMUSIC_SDK_TARGET`, cestu k `sfdk` přes `FELISMUSIC_SFDK`. První sestavení
stáhne na hostiteli pevné verze závislostí z PyPI a Deno z upstream vydání.
Skript před sestavením zvýší číslo `Release` v RPM spec souboru. Číslo se použije
i při neúspěchu sestavení v SDK. Výsledné RPM bude v `RPMS/`.
Pro finální balíček sestavený s verzí a číslem vydání ze spec souboru spusť
`bash tools/build-rpm.sh --release`.
Přehled přibalených knihoven je v [THIRD_PARTY.md](THIRD_PARTY.md).
Generované knihovny a binární soubory se do Gitu nepřidávají.

Hostitelské regresní testy (Python/Node, Qt testy navíc vyžadují PyQt5 a Qt nástroje):

```sh
python3 -m unittest discover -s tests
```

Vývojové podklady: [migrace](MIGRATION.md), [reference desktopu](DESKTOP_REFERENCE.md),
[srovnání funkcí](DESKTOP_PARITY.md), [historie sestavení](docs/DEVELOPMENT_HISTORY.md).
[Desktopová verze](https://github.com/MiPal666/FelisMusic-Desktop) je samostatný projekt.

## Licence

Copyright © 2026 Michal Kasík (MiPal666). FelisMusic je pod licencí
**GPL-3.0-or-later**, viz [LICENSE](LICENSE) a [COPYRIGHT](COPYRIGHT).
Přibalené komponenty mají vlastní licence, viz [THIRD_PARTY.md](THIRD_PARTY.md).

