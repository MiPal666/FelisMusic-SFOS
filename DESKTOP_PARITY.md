# Funkční srovnání SFOS a desktopu

Stav 2026-11-16: **příprava stabilního vydání 1.0.0-1**. Michal dokončil
průchod ovládáním i testování RC1 běžným používáním a schválil sestavení 114.
Označení RC je odstraněno z aktuální aplikace, doplněny veřejné CZ/EN podklady
pro GitHub. Michal schválil finální RPM 1.0.0-1 na telefonu včetně verze, odkazů a
zachovaného přihlášení.
Historické telefonní zkoušky a konkrétní rozdíly jsou zaznamenané níže.
Desktopový checkout **1.0.1**; [DESKTOP_REFERENCE.md](DESKTOP_REFERENCE.md).

Dohodnutý plán zahrnuje zbývající desktopové funkce uvedené níže, přizpůsobené
SFOS. Označení RC samo o sobě tento rozsah nezužuje. Hledání a jeho rozsahy,
mixy, přímé náhodné spuštění, Nahrané, Profily, Podcasty, sdílení a výstupy
zůstávají součástí plánu. K jeho dokončení patří také systémové ovládání,
cover a ověření čisté instalace, restartů, sítě a záložního resolveru.

**Hotovo** = SFOS má použitelnou odpovídající funkci. Neznamená shodnou vnitřní
implementaci nebo celý soubor souvisejících desktopových akcí.
**Částečně / jinak** = základ existuje, ale zůstává konkrétní funkční rozdíl.
**Chybí** = příslušná funkce není v aktuální SFOS aplikaci zapojena.

## Poznatky z běžného používání RC1 (2026-11-14 až 2026-11-16)

Michal po běžném používání nehlásí další funkční problém.

- [x] Hledání: v 114 doplněn chybějící český překlad „Search YouTube Music“
  na „Hledat v YouTube Music“. Kontrola stejné stránky doplnila také
  „Search text“ → „Hledaný text“ a „No results found.“ → „Žádné výsledky nenalezeny.“
  Michal nainstaloval a ověřil 114 na telefonu; překlady schváleny.
- [x] Dlouhé názvy: screenshot potvrzuje plynulé mizení textu na pravém okraji;
  týká se všech typů položek, nejen alb. Michalovi osobně nevadí. Doporučeno
  zatím ponechat současný vzhled bez rolování textu; Michal souhlasil.
  Případnou další úpravu řešit samostatně. V 114 zobrazení názvů zůstává beze změny.
- [x] Cover/mute: Michal 2026-11-16 upřesnil, že šlo o jeho omyl.
  Není hlášenou regresí; bez změn coveru.

## Poslech a fronta

| Funkce desktopu | SFOS | Poznámka |
| --- | --- | --- |
| Lokální přehrávání, pauza, pokračování, Stop | Hotovo | Nativní QtMultimedia, Stop ponechává frontu a vybranou skladbu. |
| Předchozí / další, přímá volba skladby ve frontě | Hotovo | Respektuje přehratelné položky a aktuální pořadí. |
| Posun v čase | Hotovo | Seek v připraveném lokálním souboru. |
| Přehrát seznam od vybrané skladby | Hotovo | Nová fronta ze snapshotu; další prohlížení ji nepřepíše. |
| Repeat off / celá fronta / jedna skladba | Hotovo | Včetně opětovného otevření dohrané skladby a čekání na konec neúplného seznamu před repeat-all. |
| Reset režimů při vytvoření nové fronty | Hotovo | Nová fronta začíná bez shuffle/repeat; přidání do existující fronty režimy zachovává. |
| Náhodné pořadí rozehrané fronty | Částečně / jinak | SFOS má přepínač shuffle a vlastní pořadí. Desktop má akci zamíchat frontu, ponechá aktuální výskyt a nepovolí ji u neúplných zdrojů. Není to stejný ovládací kontrakt. |
| Jednotlivá skladba jako další / na konec | Hotovo | Společná nabídka, bez přerušení právě hrajícího audia. |
| Přidat celé album / playlist / výběr do fronty | Hotovo pro současné online zdroje | Celé album a konečný playlist, výběr skladeb z playlistu, alba, interpreta, knihovních Skladeb, Oblíbené hudby, Historie, hledání, mixu a fronty. |
| Posunout položku fronty nahoru/dolů | Implementováno v 34 | Zachovává hrající výskyt a přepočítává prefetch. V režimu shuffle SFOS upravuje náhodnou posloupnost a po vypnutí obnoví běžné pořadí. |
| Odebrat konkrétní výskyt z fronty | Implementováno v 35 | Hrající nebo pozastavená položka se odebere po dohrání, přechodu na jinou skladbu nebo po zastavení. |
| Vyprázdnit frontu | Hotovo | Akce v menu Fronty. |
| Uložit frontu/výběr jako playlist | Částečně | Uložení výběru funguje v playlistu, albu, skladbách interpreta, knihovních Skladbách, Oblíbené hudbě, Historii, hledání a od 55 také v mixech a frontě. Vybrat vše je od 57 přímo v nabídce seznamu, Michal ověřil na Jolle. |
| Návrat ke zdroji skladby | Implementováno v 81, ověřeno na Jolle | Fronta/Info, zdroj každého výskytu, zachovaná stránka nebo nové načtení parametrů. Playlisty mají setVideoId; nejednoznačné kopie se neoznačí náhodně. Obnovený mix varuje před změnou. Plný desktopový graf historických snapshotů se tím nenahrazuje. 443 testů. |
| Doplňování mixu / seznamu po ručním vložení do fronty | Implementováno v 74, ověřeno na Jolle | Zachová čtečku/cursor všech vázaných zdrojů, zdrojové duplicity a rozehrané audio. Přesun/odebrání invaliduje čekající rádiovou dávku; nový refill je možný. 398 testů; základ původu není plný desktopový graf snapshotů. |

## Knihovna, hledání a prohlížení

| Funkce desktopu | SFOS | Poznámka |
| --- | --- | --- |
| Knihovní playlisty, jejich obsah a přehrání | Hotovo | Včetně prázdných seznamů, duplicit a nedostupných řádků. |
| Knihovní skladby | Hotovo | Samostatný autentizovaný zdroj, není zaměněn za oblíbené. |
| Oblíbená hudba | Hotovo | Seznam a přehrání playlistu LM. |
| Obnovování oblíbených při každém vstupu | Implementováno v 76, ověřeno na Jolle | Nová navigační návštěva obnoví i stránku v zásobníku, potvrzený zápis ji označí k obnově. Běžný návrat z Info/ukládání zachová výběr; čtení hodnocení refresh nespouští. |
| Knihovní alba a detail alba | Hotovo | Skladby, obaly, návazná navigace a přehrání. |
| Knihovní interpreti, skladby/alba/singly | Hotovo | Rozlišení přesného knihovního MPLAUC zdroje a veřejného katalogu. |
| Řazení knihovny / oblíbených / interpreta | Hotovo pro podporované sekce | Knihovní Skladby/Alba/Interpreti ověřeny v 59, seznam playlistů v 60, Oblíbená hudba v 61. Řazení sekcí detailu interpreta ověřeno v 63. |
| Historie poslechu | Implementováno v 25 | Osobní seznam, přehrání, TrackActions, Obnovit; Michal potvrdil ve 25. |
| Mixy pro vás | Implementováno v 25 | Domovská stránka a ID filtr jako Desktop loadMixes; obaly, obsah a přehrání, Michal potvrdil ve 25. |
| Profily uživatelů a jejich obsah | Implementováno v 72 | Vlastní knihovní filtr, řazení a postupné načítání, Videa/Playlisty s cache a ručním pokračováním, výběr a podporované akce. Michal ověřil v 72 na Jolle. |
| Podcasty a epizody | Implementováno v 72 | Knihovní seznam, řazení, správná navigace SE/RDPN/běžný podcast a akce podle typu epizod. Samostatná editace odběrů/uložení epizod nebyla nalezena zapojená ani v desktopovém GUI. Michal ověřil v 72 na Jolle. |
| Nahrané skladby/alba/interpreti | Implementováno v 71 | Knihovní sekce s řazením a postupným načítáním; privátní detaily, výběr, fronta/playlisty, náhodné spuštění a mix interpreta. Michal přijal 71 jako funkční včetně hledání; dostupnost volitelných akcí závisí na YTM. |
| Hledat skladby v katalogu | Hotovo | Limit 20; v 68 společný model smíšených výsledků a fronta všech přehratelných výsledků od vybraného výskytu. |
| Hledat playlisty v katalogu | Implementováno v 32 | Samostatný filtr a otevření konečných playlistů. |
| Hledat vše / alba / interprety / videa / profily / podcasty / epizody | Implementováno v 68 | Alba/interpreti/videa ověřeny do 67. Vše a nové typy s odpovídajícími detaily a akcemi Michal ověřil v 69. |
| Hledat v knihovně / nahraných | Implementováno v 68 | Stejné přípustné filtry a adaptér vybrané záložky jako desktop. Bez účtu neaktivní, žádný anonymní fallback. Michal ověřil v 69. |
| Obnovit, prázdný výsledek a chyba seznamu | Hotovo | Neúplně načtený seznam má zvláštní upozornění. |
| Postupné načítání a okamžité přehrání prefixu | Hotovo | Michalem potvrzeno ve 24; zbytek se doplňuje i do rozehrané fronty. |
| Úplná shoda všech pravidel stránkování | Částečně / jinak | SFOS stránkuje navíc přehledy knihovny; alba/singly interpreta stále čte celé. Od 74 ruční vložení zachovává doplňování starého zdroje; desktop má nadále podrobnější graf snapshotů a některé jiné ochrany hromadných akcí. |
| Dynamické mixy přes WatchPages | Částečně / jinak, implementováno v 25 | Preview, přesný cursor a automatické doplňování podle poslechu. Ve 26 běžné tlačítko odstraněno; po request chybě lze ve frontě opakovat stejný cursor ručně, desktop má automatický retry. Parser/token chyba vyžaduje Obnovit. |

## Nabídky skladeb a kolekcí

| Funkce desktopu | SFOS | Poznámka |
| --- | --- | --- |
| Společné akce skladby napříč seznamy | Hotovo | Jako další, na konec, album, interpret, Informace, Mix; zbývající desktopové akce viz níže. |
| Otevřít album a vybrat interpreta včetně hostů | Hotovo | Podle skutečných ID; více interpretů má vlastní výběr. |
| Informace o skladbě a obal | Hotovo | Název, interpret, album, délka, dostupné hodnocení a případná pozice/název fronty. |
| Zjistit a měnit hodnocení | Implementováno v 76–77, ověřeno na Jolle | LIKE/DISLIKE/INDIFFERENT v Info, od opravy 77 také u Nahraných; neznámý stav hráče/Info zjišťuje autentizovaný watch probe. Pozdní čtení nepřepíše zápis/nový účet. Chyba ponechá UNKNOWN s retry (desktop předpokládá INDIFFERENT). 417 testů v 77. |
| Přidat/odebrat skladbu z knihovny | Implementováno v 30 | Informace o skladbě, zápis přes feedback token a následné ověření stavu. |
| Uložit/odebrat album nebo cizí playlist v knihovně | Implementováno | Alba od 31, cizí playlisty od 32. Stav vychází z explicitního ovládání hlavičky. |
| Odebírat/přestat odebírat interpreta | Implementováno v 33 | Ověření podle kanálu z hlavičky interpreta a opakované čtení při zpožděné odezvě. |
| Přidat skladbu/výběr/celou kolekci do playlistu | Implementováno pro online i nahrané zdroje | Jedna skladba, celé album nebo konečný playlist, výběr ze všech podporovaných seznamů včetně mixu a fronty. Nahrané mají od 71 samostatné sekce a stejné podporované akce; Michal sestavení přijal jako funkční. |
| Veřejný odkaz: kopírovat / otevřít v prohlížeči | Implementováno v 75, ověřeno na Jolle | Desktopová pravidla známých veřejných entit, offline Clipboard/prohlížeč, potvrzení kopie; nabídky řádků, detailů a Info. Bez Nahraných/osobních mixů a změny viditelnosti playlistu. 404 testů. |
| Multivýběr a hromadné akce | Částečně | Výběr z konečného playlistu, alba, skladeb interpreta, knihovních Skladeb, Oblíbené hudby, Historie, hledání a od 55 z mixů a fronty. Uložení do playlistu a vložení do fronty. Vlastní playlist podporuje hromadné odebrání. Vybrat vše je od 57 přímo v nabídce seznamu, Michal ověřil na Jolle. Podrobné srovnání je v DESKTOP_REFERENCE.md. |
| Vytvořit prázdný playlist / playlist se skladbami | Hotovo pro současné online zdroje | Prázdný playlist, jedna skladba, celé album/konečný playlist i ruční výběr, včetně názvu a viditelnosti. Popis lze následně změnit úpravou playlistu. |
| Upravit název/popisek/viditelnost vlastního playlistu | Implementováno v 40 | Formulář vychází z načteného detailu. Před zápisem se ověří vlastnictví. |
| Přesunout/odebrat výskyty ve vlastním playlistu | Částečně | Od 41 odebrání jednoho výskytu, od 42 přesun o jednu pozici, od 48 také hromadné odebrání. SFOS uchovává rozehranou frontu jako samostatnou kopii. |
| Zachování výběru při neúspěšném odebrání | Implementováno v 78, automaticky ověřeno | Pending blokuje akce, ne výběr. Read error zachová výběr i retry; uncertain zachová výběr, další zápis blokuje do Obnovit. Úspěch/změna modelu jej zruší. 422 testů včetně reálného Qt 5; na Michalovu žádost bez telefonní simulace chyby. |
| Smazat vlastní playlist | Implementováno v 43 | Samostatné potvrzení a možnost ověřit nejednoznačnou odpověď bez dalšího zápisu. |
| Souhrnná hlavička kolekce | Implementováno v 79, ověřeno na Jolle | Autor/rok, načtený/celkový/dostupný počet a známá délka, obal/popis v Info. Duplicity se sčítají, chybějící délky nejsou nula; mix nemá předstíraný konec. Ostatní sekce mají počet položek. 433 testů. |

## Mixy a doporučení

| Funkce desktopu | SFOS | Poznámka |
| --- | --- | --- |
| Mix z jedné skladby | Hotovo | Seed zůstane první; při stejném hrajícím seedu se zachová audio a pozice. |
| Automatické doplňování rádia | Hotovo | Dedup nových doporučení, čekání na konci, retry a ochrana po Stop/nové volbě. |
| Mix celého alba / playlistu | Hotovo v 27 | Používá ID celé kolekce, stejně jako desktop. |
| Mix interpreta | Implementováno v 70 | Používá přímo vydané radioId; dostupný napříč sekcemi, nezávisle na neprázdnosti skladeb. Michal potvrdil zkoušené funkce 70 na Jolle; rozsah jednotlivých testů nebyl rozepsán. |
| Mix Oblíbené hudby | Implementováno v 70 | Autentizovaný RDAMPLLL, navazuje na automatické doplňování. Michal potvrdil zkoušené funkce 70 na Jolle; rozsah jednotlivých testů nebyl rozepsán. |
| Spustit náhodně album/playlist/interpreta/oblíbené/knihovní skladby | Implementováno, nové akce v 70 | Album/playlist již ověřeny; v 70 přímé akce interpreta, Oblíbených a knihovních Skladeb. Interpret používá veřejné skladby i z jiných sekcí; místní seznamy zachovávají všechny výskyty. Michal potvrdil zkoušené funkce 70 na Jolle; rozsah jednotlivých testů nebyl rozepsán. |
| Mix nahraného interpreta | Implementováno v 71 | Přesné soukromé radioId a konečný WatchPages stream; serverové pořadí, duplicity a ruční vložení se zachovají. Bez katalogového refillu. Součást přijaté 71; telefonní test omezuje dostupnost serverových dat/akcí. |

## Audio, účet a prostředí

| Funkce desktopu | SFOS | Poznámka |
| --- | --- | --- |
| Přímé stažení audia + autentizovaný yt-dlp fallback | Hotovo | SFOS přehrává připravený lokální soubor, nejde o postupný streaming audia. |
| Přednačtení bezprostředně další skladby | Hotovo s omezeným poslechovým ověřením | Implementace a regrese existují; Michal neuměl přínos spolehlivě rozpoznat při poslechu, bude jej sledovat v provozu. Gapless není garantované. |
| Dlouhodobější desktopová audio cache | Částečně / jinak | SFOS vlastní aktuální a jednu přednačítanou přípravu, nepotřebné soubory uklízí; neprohlašovat stejný cache kontrakt jako desktop. |
| Přihlášení, ověření účtu, zachování přihlášení a odhlášení | Hotovo jinou platformní cestou | SFOS má vlastní WebView a SessionStore. V 86 přímé Google přihlášení a nativní dokončení; ověření tohoto nového toku na Jolle čeká. |
| Nativní mobilní navigace a kompaktní přehrávač | Hotovo | Přejít na…, Účet, verze včetně RPM release, page stack, spodní přehrávač. |
| Ovládání z minimalizované aplikace | Hotovo, obal v 80 ověřen na Jolle | Play/Pause a Stop; obal zachovaný při pauze/Stop. Při spuštění bez skladby, chybějícím/načítaném/chybném obalu lokální logo. 435 testů. MPRIS je samostatná integrace. |
| Systémové MPRIS / ovládání z Bluetooth | Ověřeno v 63 | Amber.Mpris předává metadata a ovládání přehrávání, další/předchozí a seek. Michal potvrdil funkčnost bloku 62 na Jolle. |
| Chromecast a skupiny, přepínání výstupů | 82 přijato na Jolle v rozsahu zkoušených funkcí | Opt-in discovery audio/skupin, přímé URL/fallback/prefetch, pozice/pauza, ACK a ochrany starých výsledků, návrat lokálně a ztráta spojení bez automatického spuštění telefonu. |
| Hlasitost/mute z aplikace | 82 přijato na Jolle v rozsahu zkoušených funkcí | Lokální gain/mute aplikace, skutečná receiver hlasitost/mute, směrované MPRIS Volume. Systémová hlasitost dál ovlivňuje telefon; fyzická tlačítka podle testu 82 Cast neovládají. V 83 rychlý panel a cover mute čekají na test. |
| Čeština a anglický fallback podle prostředí | Hotovo v rozsahu SFOS UI | SFOS má český katalog, angličtina je zdrojový text; desktop má vlastní širší překladové katalogy. |

Obnova uložené fronty po restartu se zde nepočítá jako mezera vůči hotovému
desktopovému GUI: příslušné legacy CLI funkce nebyly při referenčním průchodu
nalezeny zapojené do desktopového backendu. Totéž platí pro jiné funkce pouze
zmíněné ve starém plánu bez odpovídajícího současného GUI volání.

## Dohodnuté pokračování po 73 (2026-11-12)

1. Fronta a doplňování zdrojů: po ručním vložení/přesunu zachovat čtečku,
   původ výskytů a ochrany před opožděnými dávkami; implementováno v 74,
   398 testů prošlo, Michal potvrdil 74 na Jolle; připraveno ke commitu.
2. Hodnocení a Oblíbené: 76–77 potvrzeny na Jolle a uloženy v `64831b4`.
   Zachování výběru při neúspěšném odebrání z playlistu: hotovo v 78,
   automaticky ověřeno 422 testy; čeká na sestavení RPM/commit, ne na simulaci Wi-Fi.
   Selhání/nejednoznačný zápis ověřovat automaticky, telefonní vypínání Wi-Fi
   nemusí chybu spolehlivě vyvolat a timeout nepotvrzuje neprovedení zápisu.
3. Sdílení veřejných odkazů (kopírovat/otevřít): na Michalovu žádost přesunuto
   před blok 2; Michal potvrdil 75 na Jolle, připraveno ke commitu.
4. Souhrny kolekcí: na Michalovu žádost nyní před Castem; implementováno v 79,
   433 testů, Michal potvrdil 79 na Jolle; připraveno ke commitu.
5. Cover v Lipsticku: obal/logo v 80, 435 testů; Michal potvrdil na Jolle, připraveno ke commitu.
6. Návrat ke zdroji: v 81, 443 testů; Michal potvrdil na Jolle, připraveno ke commitu.
7. Cast a výstupy společně s hlasitostí/mute až jako poslední funkční blok,
   podle Michalova pokynu z 12. 11. Fyzická tlačítka Jolly pro Cast vyžadují
   vlastní integraci a ověření, nepředpokládat ji automaticky.
8. Michal projde celou funkční aplikaci a navrhne konečné ovládání/design;
   rozsáhlé přeuspořádání nabídek odložit do této fáze.

## Závěrečná kontrola před RC – dohodnuto po 81

Po Castu/výstupech/hlasitosti následuje Michalův průchod ovládáním a návrhy
designu, jejich implementace a společné ověření. Poté ověřit čistou instalaci
i aktualizaci, restart a zachování přihlášení; přehrávání na pozadí, zamčený
displej a sluchátka; výpadek/obnovu sítě a záložní resolver; přechody telefon/Cast,
ztrátu zařízení a vzdálenou hlasitost; výřez, orientace, dlouhé názvy, mezery
v nabídkách a překlady. Zbývající odlišnosti od desktopu výslovně posoudit,
nepovažovat je automaticky za další povinné velké bloky vývoje.

Michal připomněl první přihlášení: zbytečné načítání celé webové aplikace YTM.
Při závěrečném průchodu porovnat desktopový přihlašovací tok a omezit toto
načítání, pokud to dovolí ověření a uložení relace. Jde o poznámku k pozdějšímu
řešení, nikoli pokyn nyní měnit přihlašování nebo rušit funkční ověření účtu.

Návrat ke zdroji: uchovat zdroj a identitu výskytu už při úpravě fronty.
Od 81 „Přejít ke zdroji“ v nabídce konkrétní skladby ve Frontě
a jako tlačítko v Informacích. Spodní lišta prozatím stále otevírá Frontu.
U běžné skladby se pokusit obnovit konkrétní řádek zdroje; doporučení mixu
odkazuje na zdrojový mix/interpreta, nikoli vymyšlený přesný původní řádek.
Umístění a uživatelskou přívětivost akce doladit při závěrečném průchodu.

Před každou další implementací ověřit konkrétní desktopový kód a související
testy uvedené v referenční mapě.

Sestavení 57 doplňuje pětisekundový zrušitelný odpočet destruktivních
akcí v UI. Tato mobilní ochrana rozšiřuje desktopové potvrzování.

Sestavení 58 mění navigaci podle Michalova mobilního návrhu: společný
rozcestník všech sekcí a přímé přechody místo desktopového postranního
panelu. Profily, Podcasty a Nahrané zůstávají neaktivními položkami.

Sestavení 59 implementuje serverové řazení knihovních Skladeb, Alb
a Interpretů (recently_added/a_to_z/z_to_a) s pokračováním načítání.
Michal ověřil na Jolle; ostatní řazení zůstává rozpracovanou paritou.

Sestavení 60 přidává řazení seznamu playlistů (Výchozí YTM, A–Z, Z–A).
Lokální casefold odpovídá desktopu; shodné názvy zachovají pořadí YTM
namísto desktopového podtitulu jako druhého klíče. Průběžně načtené
položky se řadí po každé dávce. Michal ověřil sestavení 60 na Jolle.

Sestavení 61 doplňuje lokální řazení kompletní Oblíbené hudby podle
desktopového sortLiked (Výchozí YTM, A–Z, Z–A), bez nového stahování
při změně pořadí. Zachovává výskyty a původní pořadí. Michal ověřil na Jolle.

Sestavení 63 dokončuje řazení sekcí interpreta: výchozí YTM, A–Z, Z–A,
u alb a singlů i nejnovější/nejstarší s neznámým rokem vždy na konci.
Volby se pamatují zvlášť pro skladby a jednotlivé druhy vydání; veřejné
a knihovní skladby sdílejí volbu stejně jako desktop. Řazení je dostupné
po úplném načtení a je místní. Michal ověřil řazení 63 i MPRIS z 62 na Jolle.

Sestavení 64 přidává katalogové hledání alb a interpretů, samostatný
model kolekcí a přímé otevření detailu. Telefonní ověření čeká. Další
typy hledání a scopes zůstávají v původním plánu.

Oprava 65 mění pouze výběr typu hledání na samostatnou stránku, aby
položka Skladby nezůstávala pod výřezem JP2026. Funkce 64 Michal ověřil.

Sestavení 66 vrací typ hledání do nativního menu přímo pod ovládacím
prvkem. Bezpečné okraje viewportu respektují výřez podle orientace.
Samostatný výběr z 65 Michal ověřil, změnu 66 musí ověřit na telefonu.

Michal ověřil nabídku 66. Při závěrečné kontrole UI sjednotit starší
výběry na samostatných stránkách s tímto nativním vzorem, kde je vhodný.

Sestavení 67 přidává hledání videí s přehráváním zvuku, jednotlivými
akcemi a hromadným výběrem jako u skladeb. Telefonní ověření čeká.

Sestavení 68 sjednocuje celé Hledání: katalogové typy, Vše, osobní rozsahy,
smíšený model, přehrávání/výběr, profily a jejich ruční pokračování, podcastové
a soukromé nahrané detaily. Samostatné knihovní sekce a sdílení zůstávají
v plánu. Hledání má dvě nativní rozbalovací nabídky podle ověřeného vzoru 66.
Celý blok Michal ověřil v sestavení 69; prošlo 344 automatických testů.

Sestavení 69 na Michalovu žádost převádí výběr sekcí interpreta/profilu
na společné nativní InlineChoice jako Hledání. ContentPage chrání výřez
ve všech orientacích. Ostatní starší výběrové stránky zatím nemigrují.
Michal potvrdil celé sestavení 69 jako funkční na Jolle.

Sestavení 70 doplňuje mix interpreta přes vydané radioId, autentizovaný mix
Oblíbených RDAMPLLL a přímé náhodné spuštění interpreta/Oblíbených/knihovních
Skladeb. Náhodné spuštění interpreta se vztahuje na jeho veřejné skladby i při
spuštění z jiné sekce. SFOS je v takovém případě načítá na požádání, zatímco
desktop používá cache sekcí. 361 testů prošlo; Michal potvrdil zkoušené funkce 70 na Jolle.

Sestavení 71 dokončuje sekci Nahrané (Skladby/Alba/Interpreti, řazení,
postupné načítání, privátní navigace, výběr/playlist/fronta/shuffle a konečný
mix nahraného interpreta). 378 testů prošlo; Michal přijal 71 jako funkční
na Jolle včetně hledání v Nahraných. Rozsah ověření omezuje specifické chování
YTM a dostupnost volitelných akcí. Profily a Podcasty
na hlavním rozcestníku zatím zůstávají neaktivní.

Sestavení 72 zapojuje knihovní Profily a Podcasty do hlavní navigace.
Profily zachovávají cache načtených sekcí a cursory při přepnutí Videa/Playlisty,
Podcasty používají vlastní seznam a endpointy SE/RDPN/běžného podcastu.
Řazení nových sekcí je nativní a respektuje výřez. 391 testů prošlo;
Michal potvrdil 72 jako funkční na Jolle. Celý hlavní rozcestník má nyní funkční destinace.

Sestavení 73 mění pořadí Nahraných na Alba/Interpreti/Skladby a výchozí otevření na Alba. Michal opravu ověřil na Jolle; prošlo 14 navigačních testů.

## Přijaté rozdíly a přihlášení po srovnání 85

Michal přijal nezávislou rozehranou frontu po změně playlistu, případně nově
načtený zdroj mixu bez změny původní fronty, ruční opakování pokračování
neúspěšného dynamického mixu, odlišný shuffle i menší cache. Nejde proto o další
povinné velké bloky před designem. Nevyřešený timeout Castu tím přijat jako
normální rozdíl není a dál zůstává sledovaný. Přihlašování požaduje upravit nyní;
86 mění jeho UI/navigaci, zachovává backendové ověření a čeká na telefonní test.

Michal přijal podobu přihlášení 86 na Jolle. Pořadí stránek před přihlášením
a po něm odkládá k pozdějším úpravám; nyní je neměnit.

## Design hlavní stránky – 87

Po výslovném schválení: původní pořadí rozcestníku, větší písmo/řádky,
jednoduché bílé ikony a zkušební vodoznak loga s krytím 7 %. Hlavní pulldown
O aplikaci / Nápověda / Účet / Zvukový výstup. Nápověda zatím provizorní.
16 navigačních testů, QML/SVG/překlady prošly; telefonní posouzení čeká.
Každý další designový krok nejprve projednat a realizovat až po Michalově „můžeš“.

## Znovu zachycený problém Castu po 87

Hlavní design 87 Michal přijal jako hotový. Poté znovu zachytil ValueError při
získání streamu po úspěšném připojení Castu; nyní tedy nejde jen o dřívější
neopakovatelné pozorování. 88 přidává pevný důvod a bezpečný modul/funkci/řádek,
aby další telefonní výpis určil příčinu. Desktop nemá přidanou SFOS validaci
hostu streamu; tento rozdíl je zatím kandidát, ne prokázaná příčina.
489 testů prošlo; chyba zůstává otevřená, design se do vyjasnění nepředělává.

## Společný vzhled a Přejít na… – 89

Po explicitním schválení rozšířen schválený vodoznak na nativní stránky.
Společné pulldown menu neobsahuje verzi/Účet, Outputs má správný český kontext,
mezery se řídí viditelnými skupinami. Přejít na… používá dvousloupcový panel
nad zachovanou stránkou s ikonami a 13 cíli. Dostupnost a skutečné přechody se
řídí dosavadní navigací, výřez chrání bezpečný viewport. 490 testů, 41 QML,
466 překladů; telefonní test 89 čeká. Cast není tímto krokem označen za opravený.

## Prokázaná příčina jednoho Cast selhání – 90

Telefonní výpis zachytil selhání přímé cesty, dokončení záložní extrakce yt-dlp
a SFOS odmítnutí unexpected_stream_host. Desktop tento předpoklad CDN nemá.
90 jej z fallbacku odstraňuje, zachovává ověření HTTPS/struktury a ACK přijímače.
493 testů včetně reprodukce před/po a nového playlistu po Stop na zachovaném
Castu. Telefonní test 90 čeká. Nečinnost a ostatní historické timeouty nejsou
vydávány za vysvětlené. Design Oblíbených zatím čeká na samostatné schválení.

## Design Oblíbené hudby a stabilní záhlaví – 91

Schváleno vlastní SFOS pořadí menu Oblíbených, mix před shuffle. Ostatní menu
beze změny pořadí; mezery sledují pouze viditelné akce. Společná záhlaví seznamů
při načítání udrží nahoře nadpis, ale nevracejí posunutý seznam na začátek.
495 testů včetně skutečného Qt ListView a pořadí/signálů menu; Jolla test 91 čeká.
Michalův test 90 s dohráním a dalším playlistem na Castu prošel; další občasné
potíže se dál sledují konzolovou diagnostikou.

## Režimy přehrávání – vzhled 92

Náhodně a Opakovat označují aktivní stav jen barvou textu/ikony podle ambience
(Theme.highlightColor), bez trvalého obdélníku. Význam a přepínání beze změny.
qmllint prošel; Jolla vizuální test čeká. 91 schválen na telefonu.

## Viditelné místní nabídky – 93

⋯ otevře původní menu řádku; podržení zůstává. Akce celých kolekcí v otevřeném
detailu jsou v posuvném panelu u názvu, mimo zkrácený pulldown stránky/výběru.
Význam akcí, podmínky a odpočty zachované; desktop collectionContextMenu ověřen.
Playlisty: Obnovit před Řadit podle…, řazení přímo v bezpečném viewportu bez
nové stránky. 499 testů, 10 QML a 467 překladů; test 93 na Jolle čeká.
92 Michal schválil. Cast se tímto nemění.

## Revize a opravy 94 – 93 není schváleno

Řazení všech pulldown převedeno na InlineChoice a opraven dosah záhlaví přes
headerItem. Playlistové ⋯ jsou u obalů v knihovním seznamu, nikoli u nadpisu
otevřeného playlistu; načítání původním readerem neovlivní frontu a akce kontrolují
request/ID. Původní backend a ochrany editace/mazání beze změny.
503 testů, 9 QML, 468 překladů; telefonní test 94 čeká.
Opakovaný native pure-virtual pád při návratu z playlistů na úvod není zatím
prokázaně vysvětlený. Ošetřena deaktivace/rušení záhlaví a zavírání menu před
odebráním stránky. Host stress test není důkaz opravy native Silica na Jolle.

## Nativní pád pulldownu a zarovnání ⋯ – 95

94 znovu padá i bez Castu/přehrávání: otevřít playlist, vytáhnout pulldown, zpět.
GDB zastavil pure-virtual při QQmlBinding/guard teardown přes native Silica.
Společné mezery nově používají prostá data příznaků/skupin místo reference
na sousední MenuItem.visible; není změněna dostupnost ani význam akcí.
⋯ playlistů přesunuty na pravý okraj jako u skladeb. 505 testů, 2 QML.
Test 95 na Jolle čeká; odstranění vzoru vazeb není zatím důkaz opravy pádu.

## Snapshot playlistu a nativní teardown – 96

95 pád neodstranil. GDB se symboly rozlišil ModelNodeMetaObject::initialize při
rušení QQmlBinding a oznámení role duration řádku 16. Backend dříve vracel přes
playlistSnapshot živé get() obaly; ty teď z UI vazeb zmizely. Zobrazení i snapshot
používají prostou cache obnovovanou po dávce, ověřeném odebrání a přesunu,
vyprázdněnou při clear. Zachovány occurrence identifikátory a nezávislá fronta.
507 testů a 3 QML kontroly; telefonní test 96 čeká. Host novějšího Qt nepotvrzuje
odstranění původního native pure-virtual pádu na Qt5.6, pouze datovou izolaci.

Telefonní potvrzení 96: Michal opakovaně otestoval původní reprodukci a návraty
z různých playlistů i nabídek bez pádu. Konkrétní opravu schválil na Jolle.

## Lokální menu skladby – 97

Společné TrackActions má domluvené pořadí s Informacemi jako první položkou,
stejnou výšku viditelných řádků a rozbalení více interpretů přímo uvnitř nabídky.
Jeden interpret se otevře rovnou; nahraní interpreti zachovávají vlastní cestu.
Význam akcí odpovídá desktopovému Main.qml; SFOS rozložení je záměrně jiné.
Odebrání dál volá stávající signály a odpočet, přesuny zachovávají přesný index
výskytu. Automatické Qt testy ověřují pořadí, podmínky, signály i výběr;
telefonní ověření 97 čeká. Oprava pádu z 96 zůstává zachována.

## Diagnostika detailu interpreta – 98

97 menu a rozbalení interpretů na Jolle přijaty. Bruno Mars/G Sony se však
nenačtou ani přímým otevřením, zatímco Gaga/HISPA fungují; webové YTM Bruna
otevře. 98 přidává pouze bezpečné konzolové fáze načítání API, metadata a
číslované dávky skladeb včetně původu výjimky. Žádný fallback ani změna
funkčnosti: příčina čeká na záznam z telefonu. 3 Way bez odkazu je oddělený
případ; z absence položky menu nelze potvrdit, co přesně vrátilo YTM.

99: první telefonní log 98 lokalizoval KeyError do get_artist → nav:144,
ještě před skladbami. Doplněna očekávaná cesta klíčů a volající parser, bez
obsahu odpovědi. Konkrétní příčina/opravný zásah stále nepotvrzené.

## Oprava karuselu interpreta – 100

99 telefonní log určil header chybějící v musicCarouselShelfRenderer. SFOS
artist_compat filtruje jen bezejmenné karusely před kategoriovým parserem
lokální kopie klienta/parseru; ostatní metadata a chyby zachovává. Čtyři
regresní testy používají skutečné přibalené ytmusicapi. Oprava na Jolle čeká;
desktop se stejným problémem se upraví až po ověření SFOS, dosud nezměněn.

Telefonní potvrzení 100: Michal opravu otestoval a schválil. Bruno/G Sony se
načtou s dostupnými alby/singly; chybějící sekce skladeb sama o sobě není
selhání stránky. Desktopový přenos stále čeká.

## Menu knihovních skladeb a názvosloví – 101

Pulldown Skladeb má odsouhlasené pořadí Výstup/Obnovit/Vybrat vše/Vybrat skladby/
Řadit/Náhodně/Přejít a stejné mezery mezi viditelnými položkami. Akce kolekcí
nyní jmenují playlist, album, mix či konkrétní obsah, včetně správně skloňovaných
českých vět. Jde pouze o SFOS uspořádání/texty, ne změnu funkční parity.
Qt testy ověřují pořadí, mezery a překlady; Michal 101 na Jolle ověřil a schválil.

## Nabídka alba ze seznamu – 102

Knihovní Alba: pulldown Obnovit/Výstup/Řadit/Přejít se stejnými mezerami.
Pravé ⋯ na řádku alba otevírá úplnou nabídku bez vstupu do detailu; stejné
pro nahraná alba, se zachováním jejich odlišných možností. Titulkové ⋯ detailu
alba odstraněno podle vzoru playlistů. Backendové akce, návrat ke zdroji a
odpočet odebrání zachované; cílené Qt testy pokrývají požadavky a signály.
Telefonní potvrzení 102 zatím čeká.

103: 102 na Jolle funkční, commit odložen do kontroly 103. Upřesněné pořadí
Alb je Výstup/Obnovit/Řadit/Přejít. Detail alba/nahraného alba má stejné mezery
i při výběrových akcích. Jde o vzhled a pořadí, funkce z 102 zachovány.

103 Michal na Jolle ověřil a schválil společné uložení 102–103. Diagnostiku
zachovat během provozních testů a zkontrolovat její rozsah při závěrečné RC revizi.

104: sjednocen pulldown seznamu Interpretů a detailu interpreta (také nahraného):
Výstup/Obnovit/ostatní akce, stejné mezery v běžném i výběrovém režimu.
Funkčnost a sekce beze změny; telefonní ověření čeká.

105: nabídka veřejného interpreta přesunuta pod pravé ⋯ v seznamu Interpretů,
také na dlouhé podržení. Mix/shuffle/odběry/info/odkazy zachovány; původní
MPLA identita a odpočet odhlášení také. Titulkové tlačítko v detailu veřejného
interpreta odstraněno. Nahrané interprety tento krok nepřesouvá. 104 schválena,
105 čeká na Jollu a následný společný commit.

Telefonní potvrzení 105: Michal funkčnost ověřil a schválil společný commit
104–105. Automatická sada: 536 testů, QML syntaxe a git diff --check prošly.

106: sjednoceny pouze mezery pulldownu seznamu Mixy pro vás a otevřených
dynamických mixů (včetně výběru skladeb). Žádná změna přehrávání/doplňování.
Michal 106 na telefonu ověřil a schválil.

107: nahlášeno selhání detailu nahraného interpreta, Obnovit nepomáhá. Doplněna
bezpečná diagnostika get_library_upload_artist/normalizace/volitelného mixu/řazení
a přihlášené session. Příčina a oprava zatím nepotvrzené, čeká se na telefonní
log. Běžný veřejný interpret používá jinou cestu.

108 upřesnění: screenshot ukazuje selhání seznamu upload_artists, nikoli detailu
interpreta; desktopových 225 jsou interpreti. Přidány počty dávky/součtu a bezpečné
strukturní diagnostiky této kategorie i počet zobrazených interpretů v hlavičce.
Chyba/neúplnost se nepotlačuje. Porovnání s desktopem a příčina čekají na Jollu.

109: telefonní log 108 doložil 225 interpretů v pěti dávkách a KeyError contents
v šestém existujícím shelfu. Doplněna upstream smlouva contents/items/prázdný
konec pro upload_artists, bez pevného limitu nebo potlačení skutečných chyb.
Regresní testy chrání alternativní obsah, serverové chyby i strict režim.
Telefonní ověření 109 úspěšné: 225 interpretů, šestá prázdná dávka normálně končí.

110: pojmenované počty ve všech načítaných seznamech SFOS, včetně skutečných
typů smíšeného hledání/fronty, alb/singlů interpreta, videí profilu a epizod
podcastu. Desktopové významy průběžného/dokončeného počtu zachovány; nativní
SFOS stručné popisky se liší. Stávající dostupnost/délka se neztrácí.
Michal ověřil počty v načítaných seznamech na telefonu a schválil 110.
Všech 550 automatických testů, kontrola QML a překladů prošly.

111: úprava SFOS Výstupů – ořez viewportu při zachování výřezu, skrytí
vlastního cíle v pulldownu, jednotné mezery Obnovit/Přejít na. Michal potvrdil
telefonní kontrolu 111; všech 551 testů a kontrola QML prošly. Řízení zvuku
a Cast se nemění.

112: start bez ověřeného účtu přejde na Účet až po kontrole uložené session;
platná session ponechá Knihovnu. Ověřený login se vrací přímo do Knihovny
(podle desktopového úspěšného přihlášení), bez mezikroku na Účtu a s čekáním
na dokončení nativních přechodů. Ověřování/retry/volné Hledání zachováno.
Michal potvrdil funkčnost 112 na telefonu; 557 testů a kontrola QML prošly.

113: nativní O aplikaci a krátká CZ/EN nápověda pro testování RC1, přesné
číslo RPM sestavení zachováno. Odkazy/identita podle desktopového About;
GitHub vede na autorovy projekty, protože SFOS URL zatím není potvrzena.
Obsah ovládání odpovídá SFOS. Michal schválil obě stránky v 113 na telefonu a zahajuje testování RC1
při běžném používání; 557 testů, QML a překlady prošly.

1.0.0-1: příprava stabilního vydání na Michalovu žádost; bez změn přehrávání
a dalších funkčních smluv. O aplikaci a Nápověda bez RC, skutečný projekt/Issues,
veřejné README CZ/EN a licenční přehled přibalených komponent. Telefonní test
nového RPM prošel; připraveno k publikaci.
