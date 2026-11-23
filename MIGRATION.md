# FelisMusic pro Sailfish OS

## Rozpracováno 2026-11-23 – rychlé hodnocení ve Frontě

Michal schválil zadání v2 a závazný GIMP návrh: jediný řádek hlasitost,
like, předchozí, Play/Pause, další, Stop, dislike. Přidány dva monochromní SVG
symboly, nativní IconButton a responsivní mezery/šířky; ostatní ovládání zachováno.
Backend.toggleCurrentSongRating zachytí prostou kopii právě hrané skladby,
přepne aktivní like/dislike na INDIFFERENT a použije dosavadní rateSong.
Ověřeno v přibaleném ytmusicapi 1.12.3: INDIFFERENT volá like/removelike.

Žádné optimistické přepisování stavu: až potvrzený výsledek použije existující
applySongRatings, které aktualizuje cache, metadata právě hrané skladby,
všechny její výskyty ve Frontě a srdíčka. Zápis blokuje další rating požadavky;
opožděná odpověď je vázána na request/videoId. UNKNOWN není nehodnoceno:
ručičky jsou do ověření neaktivní, používá se stávající čtení při změně skladby,
bez nového periodického dotazování. U epizod/neschváleného účtu se nehodnotí.
Při chybě se zachová předchozí stav, zpráva je v existujícím prostoru Fronty;
nezdařené čtení lze opakovat přes původní Informace o skladbě.

563 testů prošlo, včetně všech šesti přechodů, duplicitních srdíček,
přeskočení skladby během zápisu, chyby, blokování kliknutí, Qt vazeb a šířek
360/480/930/1600. Kontrola QML a překladů prošla. Cover, SystemPlayer/MPRIS,
TrackInfoPage a Python API beze změn.

Plný SDK build v tomto Worku nedostal přístup k Docker socketu. Testovací RPM
v dist/queue-rating bylo sestaveno rpmbuild z původního ověřeného ARM64 RPM:
shodná binárka, Python/vendor payload, požadavky a provides; přesně šest
změněných souborů: Backend.qml, TransportControls.qml, QueuePage.qml,
thumb-up.svg, thumb-down.svg a český QM. Kontrola RPM digestů i shody souborů
se zdroji prošla. Původní RPM je uchováno jako original-1.0.0-1.aarch64.rpm.
Tento přebalený balíček má původní verzi. Michal sestavil 1.0.0-2 přímo přes SDK
a na Jolle ověřil funkčnost hodnocení. Pro 1.0.0-3 jsou obě ručičky o 22 %
menší uvnitř původní plochy SVG. Rozložení i dotykové plochy zůstávají stejné.
Kontrola vzhledu na Jolle předchází commitu, tagu a publikaci.


## Vydání 1.0.0-1 – příprava stabilní verze

Na Michalovu žádost po bezproblémovém běžném používání a schválení 114 měníme
verzi na 1.0.0-1. Odstraněno RC1 z O aplikaci i Nápovědy a jejich překladů;
O aplikaci odkazuje přímo na potvrzený veřejný repozitář
https://github.com/MiPal666/FelisMusic-SFOS a jeho Issues. Identita aplikace
cz.feliscatus/felismusic zůstává, uložená data se záměrně nemažou. Michal ověřil upgrade a zachované přihlášení na telefonu.

README nově slouží uživatelům, doplněno README.cs.md, CHANGELOG.md, COPYRIGHT,
THIRD_PARTY.md a manifest verzí/hashů připraveného vendor payloadu. Původní
README je zachováno v docs/DEVELOPMENT_HISTORY.md. Stávající úplný text GPLv3
v LICENSE zůstává; označení GPL-3.0-or-later je stejné jako dosud. Závislosti
mají vlastní licenční soubory, které install_vendor zachovává v RPM.
RPM nově přibaluje i veřejné README/changelog/přehled komponent a copyright.

Funkční logika přehrávání, přihlášení, knihovny ani logování se nemění.
Automatické ověření: 557 regresních testů, QML, 575 dokončených překladů
a ověření stabilních popisků v QM, parsování RPM spec (1.0.0-1), relativní
odkazy veřejných dokumentů i shoda dependency manifestu s vendor prošly.
Pokus o build v tomto Worku skončil na nepřístupném Docker socketu SDK;
Michal následně RPM sestavil, nainstaloval a schválil: číslo verze, odkazy
v O aplikaci i zachované přihlášení jsou v pořádku.
GitHub repozitář byl jen přečten; žádný push, tag nebo release nebyl proveden.

## Sestavení 0.1.0-114 – české texty hledání

Chybějící položky v překladovém kontextu SearchPage byly příčinou anglického
placeholderu. Doplněno Hledat v YouTube Music, Hledaný text a Žádné výsledky
nenalezeny. QML ani funkční logika se nemění. Michal nehlásí další funkční
problémy po běžném používání RC1. Mute na coveru upřesnil jako omyl, dlouhé
názvy zatím ponecháváme bez zásahu/rolování. Michal nainstaloval a zkontroloval 114 na telefonu, překlady schválil.
Souhlasil také s ponecháním současného zobrazení dlouhých názvů.

## Sestavení 0.1.0-113 – O aplikaci a nápověda RC1

O aplikaci: ikona, FelisMusic, označení RC1, přesné číslo sestavení fcmVersion,
autor Michal Kasík (MiPal666), licence GPL-3.0-or-later, tlačítka Nápověda
a autorovy projekty na GitHubu a krátké poděkování použitým technologiím.
Samostatná URL SFOS repozitáře nebyla v checkoutu ani připojeném vyhledávání
potvrzena, proto se nevymýšlí odkaz na projekt/issues ani neodkazuje na chyby desktopu.
Označení RC1 zatím nemění RPM verzi ani nevytváří release/tag.

Nápověda nahradila provizorní text osmi stručnými částmi: přihlášení,
navigace/nabídky, přehrávání/fronta, playlisty/výběr, hledání/nahrané, mixy,
výstupy/Cast a postup při potížích včetně užitečných údajů pro hlášení.
Text vychází ze současných akcí SFOS; ověřeno chování spodní lišty, reproduktoru,
fronty a přihlášení. Obě stránky mají bezpečné okraje podle orientace a clip,
spodní přehrávač zůstává dostupný. Obsah přeložen do češtiny, anglické zdroje.
Diagnostické logy zůstávají nyní beze změny. Všech 557 regresních testů,
kontrola QML, sestavení 571 dokončených překladů a git diff --check prošly.
Michal schválil O aplikaci a Nápovědu v 113 na telefonu; začíná testování
RC1 při skutečném používání.

## Sestavení 0.1.0-112 – přihlášení při startu a návrat do Knihovny

Po dokončení úvodní kontroly uložené session se při nepřihlášeném stavu
automaticky otevře Účet. Platná session ponechá Knihovnu bez návštěvy Účtu.
Úspěch přihlášení plánuje návrat ke stávajícímu kořeni Knihovna; čeká na
ready bridge, konec accountBusy a dokončení přechodů pageStack. LoginPage
zastaví/vyprázdní WebView a označí dokončení, ale sama již neprovádí pop,
aby nevznikl souběh dvou změn zásobníku ani mezikrok na Účtu.

Startovní přesměrování je jednorázové, takže nepřihlášený uživatel může dál
přejít do Hledání. Zrušení Google přihlášení vrací na Účet obvyklým krokem zpět.
Průběžná chyba ověřování nemění stránku a zachovává stávající opakované pokusy
a ovládání přihlášení; jen ověřený loginSucceeded spouští návrat do Knihovny.
Desktop po úspěchu také zavírá login a volí hlavní knihovnu (Main.qml).
Michal potvrdil funkčnost 112 na telefonu. Všech 557 automatických testů
a kontrola QML prošly.

## Sestavení 0.1.0-111 – horní okraj a menu Výstupů

OutputsPage má nyní clip:true stejně jako stránky seznamů, se zachováním
bezpečných okrajů výřezu ve všech orientacích. Pulldown se tak nemá vykreslovat
do horního odsazení. BrowseMenu skrývá vlastní cíl Zvukový výstup na stránce
outputs; zůstává Obnovit a Přejít na… s jednotnou mezerou, bez úvodní mezery.
Jinde položka Zvukový výstup zůstává. Michal potvrdil vizuální kontrolu i pulldown na telefonu v 111.
Všech 551 testů a kontrola QML prošly.

## Sestavení 0.1.0-110 – pojmenované počty načtených seznamů

Společné ListCount/ListCounts přidává počty playlistů, skladeb, alb, interpretů,
mixů, profilů, podcastů a nahraných sekcí; hledání i fronta rozlišují skutečné
typy řádků. Detail alba/playlistu zachovává počet dostupných skladeb a délku;
sekce interpreta pojmenovávají alba/singly, profil videa/playlisty a podcast epizody.
Počet mají také cílové playlisty při ukládání a zvukové výstupy včetně telefonu.
Statické navigační a akční nabídky se nepočítají. Průběžný/neúplný stav používá
„Načteno…“, souhrn se nezdvojuje s průběžnou hláškou.

Smíšené seznamy se agregují imperativně po změně počtu řádků; do bindingu jdou
jen prostá čísla, žádné ListModel.get objekty. Změny nezasahují do stránkování
ani do serverových celkových počtů. Testy na Qt5 ověřují překlady všech typů,
průběžné/dokončené stavy, smíšený obsah, clear/replace/remove a dostupné skladby.
Michal ověřil počty v načítaných seznamech na telefonu a schválil 110.
Všech 550 automatických testů, kontrola QML a překladů prošly.

## Sestavení 0.1.0-109 – správný konec seznamu nahraných interpretů

Telefonní 108: dávky 25+50+50+50+50 daly 225 parsovaných i zobrazených
interpretů. Šestá odpověď měla continuationContents.musicShelfContinuation,
neobsahovala serverový error, ale _next_page:212 vyvolal KeyError při povinném
čtení contents. Tedy žádný další interpret ještě nebyl z této dávky zpracován.
Číslo 225 odpovídá desktopu; aplikace nemá pevný limit 225 interpretů.

Upstream get_continuation_contents hledá contents, potom items, jinak vrací
prázdnou dávku; get_continuations na ní ukončí načítání. 109 přebírá tuto smlouvu
jen pro běžný seznam upload_artists: chybějící contents dovolí alternativní
items, a pokud obsah chybí celý/je prázdný, skutečná prázdná dávka ukončí
pokračování. Neodhaduje konec podle počtu. Původní povinný blok pokračování
zůstává; error odpověď, chybějící blok, neplatný datový typ nebo strict režim
nejsou vydávány za úspěch. Ostatní kategorie se nemění.

Regresní test kopíruje posloupnost 25+4×50 a šestý prázdný shelf: zachová 225,
vydá konečné more=false a nevypíše falešnou chybu. Další ověřuje alternativní
items s opravdovým dalším interpretem, serverovou chybu/malformed/null, strict
režim; dřívější test chybějícího celého continuation bloku dál musí selhat.
Fixture přesné tělo telefonu nezachycuje; log dokládá chybějící contents,
nikoli všechny další klíče. Oprava pokrývá obě upstream podporované možnosti.
Všech 547 testů a git diff --check prošly. Telefonní potvrzení 109: Michal ověřil bez chyby; 225 interpretů a šestá
prázdná dávka zakončená more=false, request.ready.
Počet na stránce i diagnostiku z 108 ponecháváme.

## Sestavení 0.1.0-108 – počet a stránkování seznamu nahraných interpretů

Screenshot upřesnil původní hlášení: chyba nastává na Nahrané → sekce Interpreti,
ne v detailu jednoho interpreta. Desktopových 225 jsou interpreti, nikoli skladby.
Diagnostika 107 sledovala nesprávnou cestu detailu, proto na tomto seznamu mlčela.
Její existující záznamy zůstávají, nová diagnostika cílí na category=upload_artists.

Desktop backend používá get_library_upload_artists(limit=None). SFOS zachovává
postupné načítání přes LibraryCollectionPages. Upstream při absenci
continuationContents další čtení ukončí, SFOS tuto odpověď dosud odmítá. Bez
telefonní odpovědi nepovažujeme tento rozdíl za prokázanou příčinu a neoznačujeme
neúplný seznam za kompletní. Žádná výjimka ani hláška se v 108 nepotlačuje.

108 přidává request diagnostiku a upload.artists.page/batch/response/items:
číslo dávky, počet a součet parsovaných položek, počet skutečně předaných položek
po odstranění opakování mezi dávkami, příznak pokračování a bezpečné booleany
struktury odpovědi (error/context/continuation/expected shelf/actions). Nikdy
neobsahují token pokračování, tělo odpovědi, názvy interpretů ani přihlášení.
Při selhání další dávky se vypíše dosažený součet a původ chyby. Prefix zůstává
FelisMusic Artist, tedy stejný grep z telefonu.

CatalogPage navíc po načtení nebo chybě ukazuje v této sekci „Načteno interpretů:
N“ přímo z rows.count. Během načítání zůstává dosavadní průběžný počet. Číslo
neoznačuje úplnost — varování o neúplném seznamu při chybě zůstává viditelné.

Regresní fixture se skutečným parserem ověřuje 200+25 interpretů, úspěšný konec
se součtem 225, chybu třetí dávky s dosaženými 225 bez falešného úspěchu,
počty po odstranění opakování mezi stránkami a omezení diagnostiky na správnou
kategorii. Všech 543 testů, QML syntaxe a git diff --check prošly.
Telefonní log/porovnání s 225 zatím čeká. Po instalaci 108 otevřít
Nahrané → Interpreti, nikoli konkrétního interpreta.

## Sestavení 0.1.0-107 – diagnostika nahraného interpreta

Michal potvrdil stránky Mixy pro vás, Profily, Podcasty a Nahrané; v Nahraných
ale detail interpreta končí chybou načtení seznamu, Obnovit nepomáhá. Dosavadní
Artist diagnostika pokrývala jen veřejné interprety, proto nezanechávala záznam.
Desktop i SFOS používají get_library_upload_artist; tato privátní cesta má
jiný parser než get_artist a oprava bezejmenného karuselu se jí netýká.

107 rozšíří request diagnostiku i na upload_artist, při zachování povinné
přihlášené session. search_details vypíše fáze upload.artist (API a jeho vnitřní
stránkování), upload.normalize (převod rolí), upload.radio (volitelná metadata),
upload.sort a upload.batch. Stejný prefix FelisMusic Artist a stejné bezpečné
omezení výpisu: typ chyby, modul/řádek, cesta očekávaných klíčů; žádný obsah
odpovědi, názvy skladeb, výjimková zpráva ani přihlášení. Chyba volitelného rádia
je dál nezávislá na úspěšném načtení skladeb. Před zpracováním a po něm se ověří
zrušení operace. Žádná oprava parseru naslepo, příčina čeká na telefonní log.

Spuštění na Jolle po instalaci 107:

```bash
sailjail /usr/bin/harbour-felismusic 2>&1 | grep 'FelisMusic Artist'
```

Otevřít Nahrané → Interpreti → selhávající interpret a poslat výstup. Testy
ověřují oddělení API/normalizace, přesnou chybějící cestu, nezávislé volitelné
metadata a autentizovanou cestu controlleru. Telefonní záznam 107 zatím čeká.

## Sestavení 0.1.0-106 – mezery v pulldownu mixů

Michal schválil stránky Mixy pro vás a mixů, požádal pouze sjednocení mezer.
CatalogPage category=mixes nyní používá uniformSpacing. PlaylistPage ho zapíná
pro dynamické mixy (!finitePlaylist), včetně vlastního mixu. Mezi každými dvěma
viditelnými akcemi je Theme.paddingLarge; neaktivní/skryté skupiny neponechávají
prázdné mezery. Platí i pro výběr skladeb a jeho akce nad načtenou částí mixu.
Pořadí, přehrávání, doplňování mixu a funkce se nemění. Michal 106 na Jolle
ověřil a schválil. Prošlo 17 testů společného menu, QML syntaxe a git diff --check.

## Sestavení 0.1.0-105 – nabídka interpreta ze seznamu

104 Michal ověřil a schválil; git až po tomto navazujícím kroku.
Knihovní interpreti mají pravé ⋯ a dlouhé podržení pro ArtistCollectionMenu,
bez vstupu do detailu. Klepnutí na řádek dál otevře detail; tlačítko nabídky
z titulku veřejného interpreta je odstraněno. Sjednocení nahraných interpretů
se v tomto kroku neprovádí: jejich samostatná nabídka a upload mix zůstávají.

Nabídka vytvoří prostou kopii cíle a načte obsah existujícím loadContent;
MPLAUC drží sekci library, ostatní songs. Postupné odpovědi se akumulují jako
prosté objekty, mix/shuffle se povolí až po úplném čtení stejně jako původní
ContentPage. Staré requesty/odpovědi jsou odmítnuty. Veřejný shuffle používá
načtené skladby; MPLA shuffle dál startArtistShuffle s původním ID. Mix používá
radioId a původ interpreta. Asynchronní start otevře frontu jen pro odpovídající
požadavek a aktivní stránku, nikoli po přechodu jinam či opakovaném signálu.

Zachovány informace, veřejné odkazy, přihlášení/odhlášení odběru a DelayedAction
pro odhlášení. Ověřené změny odběru nepřepíše opožděné počáteční čtení; odpovědi
se párují podle browseId nebo subscription channelId stejně jako v ContentPage.
Neověřený stav odběru panel ukáže, čtení chyby nabídne nové otevření.
Interpret bez skladeb není sám o sobě chyba: shuffle není dostupný, mix může být
s platným radioId dostupný. Kategoriový parser a oprava karuselů ze 100 neměněny.

Desktop Main.qml collectionMenu používá odpovídající artist shuffle/radio a
subscription akce; SFOS se drží jejich významu a vlastního rozložení. Šest
cílených testů produkčního QML pokrývá metadata/requesty, mix/shuffle, přechod
na frontu, sekci knihovny, odběry, chyby a prázdné skladby. Nativní zobrazení a
gesta 105 Michal na Jolle ověřil a schválil společný commit 104–105.
Všech 536 testů, QML syntaxe a git diff --check prošly.

## Sestavení 0.1.0-104 – pulldown seznamu a detailu interpretů

Po Michalově revizi seznam Interpretů používá stejné mezery a pořadí jako Alba:
Zvukový výstup, Obnovit, Řadit podle…, Přejít na…. Detail interpreta má také
nejprve Výstup a Obnovit, ostatní akce včetně řazení následují. Stejné mezery
platí pro všechny viditelné položky i při výběru skladeb, rovněž v detailu
nahraného interpreta sdílejícím ContentPage. Skryté akce nevytvářejí mezery.

Změna používá pouze existující refreshBeforeSort a uniformSpacing; nemění
řazení dat, sekce interpreta, přehrávání ani lokální nabídky. Qt testy společné
nabídky a alb ověřují příslušné pořadí/mezery a dosavadní chování. Telefonní
kontrola 104 dokončena: Michal funkčnost potvrdil, commit odložen do kontroly
následujícího přesunu nabídek interpretů.

## Sestavení 0.1.0-103 – sjednocení pulldownu alb

Michal potvrdil funkčnost 102 včetně nabídek v seznamu alb, commit zatím odložil.
Nově upřesnil zásadu: shora vždy nejprve Zvukový výstup, potom Obnovit (pokud
existuje) a až poté ostatní volby. V knihovních Albech je tedy Výstup/Obnovit/
Řadit/Přejít. Dočasný refreshBeforeOutputs a horní duplicitní položka Obnovit
z 102 jsou odstraněny; seznam Alb používá existující refreshBeforeSort.

Otevřené album i nahrané album nyní nastavují uniformSpacing: všechny mezery
mezi viditelnými položkami jsou Theme.paddingLarge, také Vybrat skladby/Vybrat
vše a akce během výběru. Mezery dál počítají pouze prosté logické příznaky,
skryté položky a první položka nemají prázdnou mezeru. Ostatní funkce alba se
nemění. Pravidlo pro další designové revize je zapsáno v AGENTS.md.

Aktualizovaný Qt test kontroluje pořadí Alb i stejné mezery v detailu s běžnými
a výběrovými akcemi. Michal 103 na Jolle ověřil a schválil společný commit
102–103. Prošlo 22 cílených Qt testů a QML syntaxe (102 měla celou sadu
530 testů). Diagnostické logy zatím zůstávají pro provozní testy; před RC
zkontrolovat omezení průběžných zpráv při zachování stručné diagnostiky chyb.

## Sestavení 0.1.0-102 – nabídky přímo v seznamu Alb

101 Michal ověřil a schválil. dist/verified-library-song-menus.patch obsahuje
pouze tuto schválenou verzi pro oddělený commit, včetně nového CollectionLabels.js;
nezahrnuje rozpracovanou 102. Git zůstává v prostředí asistenta jen pro čtení.

Pulldown knihovních Alb: Obnovit, Zvukový výstup, Řadit podle…, Přejít na….
Mezery mezi všemi viditelnými položkami jsou stejné. Společné BrowseMenu má
volitelný refreshBeforeOutputs/uniformSpacing; jiné stránky si drží své pořadí.

V řádcích alb (také nahraných alb v témže CatalogPage) jsou nyní ⋯ úplně vpravo.
Klepnutí otevře AlbumCollectionMenu přímo nad seznamem, dlouhé podržení totéž.
Běžné klepnutí na řádek dál otevře obsah alba. Tlačítko u názvu uvnitř detailu
alba je odstraněno, stejně jako dříve u playlistů. Titulek využije uvolněné místo.

Nabídka vytvoří prostou kopii vybraného řádku, načte existující obsah alba přes
loadContent a drží samostatné prosté pole skladeb. Nepoužívá skrytou Page ani
živé objekty ListModel.get. Načítání/failure jsou viditelné; akce vyžadující
skladby jsou do úplného načtení vypnuté. Staré odpovědi jsou odmítnuty podle
requestu i aktuálního backend requestu. Nové otevření uzavře předchozí čtečku.
Při zavření stránky se panel zavře, při destrukci closeBrowseView uvolní zdroj.

Mix, shuffle, přehrát jako další, přidat na konec, uložit do playlistu, informace,
odkazy a knihovna používají stávající význam a backend jako ContentPage/desktopový
collectionMenu. Návrat ke zdroji uchová konkrétní album a jeho typ. Odebrání z
knihovny dál používá DelayedAction s vlastníkem stránky a stejným odpočtem;
neověřená změna se zobrazí v panelu, neoznačí se falešně za úspěch. Nahraná
alba nenabízejí katalogové přidání/odebrání knihovny.

Qt testy produkční nabídky ověřují pořadí a mezery, kopii cíle a requesty,
odmítnutí staré odpovědi, akční parametry/původ, ověřené změny knihovny, chyby,
nahraná alba a zavření při odchodu. Všech 530 testů, QML syntaxe a
git diff --check prošly. Nativní vzhled/gesta 102 čekají na Jollu.

## Sestavení 0.1.0-101 – menu knihovních Skladeb a konkrétní názvy akcí

Telefonní potvrzení: Michal ověřil 101 a schválil ji.

Domluvené pořadí pulldownu Skladeb shora: Zvukový výstup, Obnovit, Vybrat vše,
Vybrat skladby, Řadit podle…, Přehrát skladby náhodně, Přejít na….
CatalogPage nastavuje songLibraryLayout jen pro knihovní kategorii songs.
BrowseMenu sdílí pořadí výběrových voleb s Oblíbenými, ale pro Skladby používá
stejnou mezeru mezi každými dvěma viditelnými položkami. Skryté akce nezanechají
mezery, první položka nemá mezeru před sebou. Platí i během výběru skladeb.
Podmínky se dál počítají z čistých actionLayout dat, ne z vedlejších MenuItem.
Obsah stránky a logika akcí se nemění.

CollectionLabels.js poskytuje celé přeložené fráze podle obsahu: playlist,
album (včetně nahraného), mix, skladby interpreta, podcast, videa profilu
nebo seznam skladeb. Nahrazuje obecné „kolekce“ ve společném pulldownu i panelu
akcí kolekce. Vlastníci panelů předávají skutečný typ; akční klíče, oprávnění,
načítání a odpočty zůstávají. Čeština překládá celé věty, nikoli skládání
podstatného jména s předložkami (album/alba, playlist/playlistu).

Qt testy pokrývají pořadí a mezery běžných/výběrových Skladeb, signál shuffle,
shodu textů v pulldownu/panelu pro všechny podporované typy a skutečné české
překlady přes zkompilovaný QM. Všech 525 testů, QML syntaxe a git diff --check prošly.
Nativní vzhled 101 Michal ověřil a schválil.
Desktop ani další funkce se v tomto kroku neupravují.

## Sestavení 0.1.0-100 – karusel bez záhlaví nesmí shodit interpreta

Telefonní potvrzení: Michal otestoval 100 a opravu schválil. Bruno Mars/G Sony
se načtou; jejich dostupné sekce podle pozorování YTM tvoří alba a singly,
nikoli seznam skladeb. Menu a rozbalení více interpretů přijaty už v 97.

Telefonní log 99 určil chybějící header v cestě
musicCarouselShelfRenderer → header → musicCarouselShelfBasicHeaderRenderer
→ title → runs → 0. Přibalený ytmusicapi 1.12.3 parse_channel_contents čte tuto
cestu povinně pro každý karusel při hledání pojmenovaných kategorií. Jeden
karusel bez záhlaví tak shodí get_artist, i když skladby a ostatní sekce existují.
Michal potvrdil stejné selhání na desktopu; ten zatím zůstává beze změn.

artist_compat.get_artist používá mělkou kopii klienta i parseru a před kategoriovým
parserem vynechá pouze musicCarouselShelfRenderer bez klíče header. Nepřepisuje
sdílenou instanci ani třídy knihovny, nemění původní odpověď a neopakuje síťový
požadavek. Karusel bez názvu nelze stávajícím parserem zařadit do alb/singlů;
jeho obsah nevydáváme za jinou kategorii. Pojmenované sekce, jejich browseId/params,
skladby, shuffle/radio a subscription metadata se zachovávají. Jiné chyby se
nepotlačují. Adaptér používá detail i čtení podkladů pro ovládání odběru interpreta.
Přeskočení je viditelné jako artist.untitled_carousels s počtem v konzoli.

Regresní fixture používá skutečné get_artist a Parser z runtime.zip: původní
API na vloženém bezejmenném karuselu vyvolá přesný KeyError, adaptér vrátí skladby,
alba a metadata. Testy ověřují nezměněný původní klient/parser/odpověď, shodu
běžné stránky, propad jiné vady a následné zobrazení/seřazení skladeb.
Fixture napodobuje doloženou chybějící cestu; není zachycenou celou odpovědí
Bruna. Telefonní potvrzení opravy je zaznamenáno výše. Diagnostika zůstává zapnutá.
Ověření: všech 522 automatických testů a git diff --check prošly.

Desktopová oprava je další samostatný úkol po ověření SFOS; nic v desktopovém
checkoutu v tomto kroku neupraveno.

## Sestavení 0.1.0-99 – přesná cesta chybějícího pole interpreta

První záznam 98 z telefonu: artist.failed / KeyError na
ytmusicapi.navigation.nav:144 (artist_id UCZn4r7heNOPY-C43YIywnVA).
Selhalo už get_artist, nikoli následné načítání skladeb. Není tím ještě určená
konkrétní chybějící položka ani skutečná struktura odpovědi. 99 doplní caller
(modul/funkce/řádek před nav), lookup_path (očekávaná cesta klíčů parseru)
a missing_key. Čte jen tyto proměnné z rámce ytmusicapi.navigation.nav;
root/obsah odpovědi ani text výjimky se nevypisuje. Hodnoty jsou omezené
na krátké identifikátory a nezáporné indexy; žádné URL/payloady.

Stejný příkaz bez --line-buffered: BusyBox grep na telefonu tuto GNU volbu
nepodporuje. Znovu otevřít nefunkčního interpreta a porovnat s Gagou.
Automatické testy používají skutečný nav z přibaleného ytmusicapi a ověřují
cestu/caller i nepřítomnost tajné hodnoty odpovědi. Oprava načítání zatím
neprovedena; čekáme na konkrétní cestu z telefonu.

## Sestavení 0.1.0-98 – cílená diagnostika interpretů

97 Michal na Jolle ověřil: pořadí, mezery a rozbalení více interpretů přijaty.
Bruno Mars a G Sony ale selžou při načítání detailu i mimo lokální nabídku;
Lady Gaga a HISPA fungují. Webové YTM Bruna otevře. To neurčuje, zda selhává
API/parser nebo následné stránkování skladeb. 3 Way bez odkazu na interpreta
zůstává samostatný případ bez potvrzení původu chybějícího ID.

98 mění pouze diagnostiku načítání, bez záložních cest a potlačení chyb.
Konzole s prefixem FelisMusic Artist rozliší request (včetně otevření session),
content, artist (get_artist), metadata a songs.page s číslem dávky. songs.batch
přidá počet položek a příznak pokračování. failed obsahuje typ výjimky a poslední
modul/funkci/řádek, nikdy text výjimky, tělo odpovědi, cookies, URL ani tokeny.
Bezpečné artist_id a section umožní rozlišit jednotlivé pokusy. cancelled není
selhání. Původní výjimka pokračuje do stejné obsluhy chyby v aplikaci.

Po instalaci spustit níže, otevřít nejprve Gaga, potom Bruno Mars a G Sony:

```bash
sailjail /usr/bin/harbour-felismusic 2>&1 | grep 'FelisMusic Artist'
```

Celá sada 515 testů prošla; samostatný finální běh všech šesti diagnostických
testů prošel také (navíc test selhání session se zachováním content_error).
Diagnostické testy rozlišují chybu API, metadata a druhé dávky, zachování první
dávky, zrušení a filtrování citlivých údajů. Telefonní záznam 98 zatím čeká;
příčina chyb Bruna/G Sony není dosud určena ani opravena.

## Sestavení 0.1.0-97 – společné menu skladeb a interpreti bez další stránky

TrackActions je společné pro playlisty/mixy, frontu, knihovní seznamy, historii,
Oblíbené, hledání a detail kolekcí včetně Nahraných. Nové pořadí: Informace,
album, interpret, mix, odebrat z playlistu, přidat do playlistu, oba přesuny
v playlistu, přehrát jako další, přidat na konec fronty, oba přesuny ve frontě,
odebrat z fronty, návrat ke zdroji, kopírovat/otevřít odkaz. Použitelnost akcí,
ochrany a signály pro existující odpočet odebrání se nemění.

Všechny viditelné položky mají stejnou nativní výšku Theme.itemSizeSmall;
ruční nerovnoměrné mezery jsou odstraněny, skryté položky mají nulovou výšku.
Podmínky nepoužívají odkazy na sousední MenuItem ani živé řádky ListModelu.

Více interpretů rozbalí jména přímo pod volbou interpreta, další klepnutí je
sbalí. Repeater vkládá MenuItem přímo do nativního sloupce ContextMenu, protože
Silica aktivuje přímé potomky. Rozbalení nabídku nezavírá, provedení běžné akce
či výběr interpreta ji zavře. Zavření či změna skladby výběr sbalí. Jediný
interpret se otevírá přímo; rozlišení nahraného interpreta zůstává zachované.
Desktop Main.qml má odpovídající přímé otevření / výběr více interpretů;
SFOS používá rozbalení uvnitř své lokální nabídky.

Ověření: všech 510 automatických testů prošlo, včetně tří nových Qt testů
produkčního TrackActions. QML syntaxe a git diff --check prošly.
Qt testy s tenkými náhradami ovládacích
prvků ověřují pořadí, stejné výšky, podmíněné položky, původní parametry/signály,
zavírání a výběr interpretů. Gesta a přesné vykreslení nativní Silicy musí
potvrdit Michal na Jolle; telefonní test 97 zatím čeká.

## Sestavení 0.1.0-96 – oddělení zobrazení od živých ListModel řádků

Telefonní ověření: Michal opakovaně prošel původní reprodukci, otevírání různých
playlistů, návraty a nabídky. V 96 nezaznamenal žádný další pád a opravu schválil.
Oprava tohoto konkrétního pádu je tím ověřena na Jolle, nejen host testy.

95 na Jolle stále padá, nyní Michal reprodukuje Playlisty → otevřít playlist →
zpět, bez otevření pulldownu. Nový stack má stejnou cestu jako 94; mezery
nebyly řešením pádu. GDB zůstal zastavený a po instalaci Qt declarative symbolů
rozlišil ModelNodeMetaObject::initialize/updateValues při odpojování guardů
QQmlBinding během zániku QQuickColumn / QQuickListView. Další výpis určil
m_elementIndex=16 a notifikovanou roli duration. To neurčuje vadnou skladbu;
řádek modelu je inicializován až během rušení jeho odběratele.

Konkrétní nalezená chyba aplikace: playlistSnapshot() vracel přímo QObject
obaly playlistResults.get(i). Souhrn (nativní Label), SourceFocus, dostupnost
akcí a výběrové pomocné výrazy je používaly v reaktivních vazbách. Snapshot
byl tedy pouze pole živých modelových řádků. Qt při rušení guardů může vytvořit
jejich dynamický metaobjekt a oznámit změnu do již rušené vazby – odpovídá
předloženému stacku. Samotný stack neurčil URL/řádek konkrétního QML výrazu.

Backend nyní vlastní playlistViewItems – prosté objekty se zkopírovanými rolemi.
refreshPlaylistViewItems čte get() pouze imperativně po dávce append, po ověřeném
odebrání a změně pořadí. Všechny tři cesty clear cache rovnou vyprázdní.
playlistSnapshot() vrací oddělené pole této cache a nevolá get(). Souhrn,
lokátor a podmínky dostupnosti čtou stejná prostá data. canMovePlaylistSong
ověřuje setVideoId také z cache; samotné provedení přesunu zůstává imperativní.
Zachovány všechny role, zejména playlistVideoId a setVideoId pro rozlišení
duplicit, i přehrávaná fronta nezávislá na úpravách zdroje. Rating cache je
nadále samostatná. Nevzniká kopírování celé kolekce při každém append jednotlivé
skladby – kopie se vytvoří jednou po dávce.

Ověření: 507 testů a 3 QML syntax kontroly. Nový test zakáže model.get po
vytvoření snapshotu: zobrazení/snapshot musí dál fungovat; přímá změna modelového
řádku nesmí změnit starou kopii. Další ověřuje append, přesun, ověřené odstranění
přesného výskytu, potlačení již odebraného výskytu v další dávce a odmítnutí
neplatného pořadí. Skutečný Qt test souhrnu používá cache a ověřuje přepočet
průběžného stavu, součtu délek, odstranění a serverového fallbacku délky.

96 je konkrétní oprava úniku živých modelových objektů do zobrazení, ale nativní
pure-virtual pád může uzavřít až test na Jolle. Host Qt je novější než cílová
5.6.3; testy netvrdí reprodukci jejího pádu. GDB lze po uchování výpisů ukončit
pro instalaci 96. Cast a vzhled se v tomto sestavení nemění.

## Sestavení 0.1.0-95 – odstranění vazeb mezi položkami pulldownu

94 na telefonu stále padá. Michal zúžil reprodukci na Playlisty → otevřít
playlist → vytáhnout pulldown bez výběru → zpět. Cast ani přehrávání nejsou
nutné. GDB správně zastavil hlavní vlákno na __cxa_pure_virtual. Backtrace:
QQmlNotifier::emitNotify / QMetaObject::activate / QQmlOpenMetaObject::setValue /
QObjectData::dynamicMetaObject / QQmlJavaScriptExpression::clearGuards /
QQmlBinding destructory / QQmlData::destroyed / QObject destructory / Silica.
Jde o notifikaci během rušení QML vazeb a nativních prvků stránky. Konkrétní
QML výraz či přesný nativní objekt výpis bez dalších symbolů neurčuje.
Předchozí ochrana timeru záhlaví v 94 tedy pád neodstranila.

Prověřen místní SDK kód Silica PullDownMenu/MenuItem/PulleyMenuBase. Pulley
obsahovou Column při zavření skrývá, při rušení také provádí přepolohování.
BrowseMenu dosud držel pole QObject referencí actionItems a každá mezera
procházela visible/actionGroup předchozích živých MenuItem. Tím vytvářel
síť reaktivních vazeb mezi nativními potomky. Navíc effective visible klesne
při skrytí rodiče i u logicky dostupné akce.

95 tento mechanismus nahrazuje actionLayout tvořeným pouze booleany a názvy
skupin. Dostupnost se odvozuje z příznaků menu; MenuItem.visible a gapBefore
čtou stejné prosté hodnoty. Mezery nečtou vlastnosti sousedních položek a menu
nedrží jejich pole referencí. Zachováno pořadí, texty, enabled, obsluhy a mezery
mezi viditelnými skupinami. Jde o cílené odstranění nalezeného nebezpečného vzoru
odpovídajícího oblasti pádu, nikoli o důkaz konkrétního viníka v nativním Qt5.
Definitivní opravu musí potvrdit nová reprodukce na telefonu.

Michal také upřesnil umístění ⋯: v seznamu Playlisty na pravém konci řádku,
stejně jako u skladeb. Obal a začátek názvu se vrací na společné levé zarovnání.
Předchozí umístění mezi obalem a názvem bylo nedorozumění, ne schválený návrh.

Ověření: 505 testů. Nové Qt5 testy ověřují nezávislost mezer na skrytí předka
a 40 cyklů schování/odebrání potomků menu před jeho zrušením, také zachování
výpočtu po odstranění potomků. Nativní Silica na hostu není emulována a původní
pure-virtual pád zde nebyl reprodukován. Dvě změněné QML prošly qmllint.
95 čeká na telefonní test; 94 ani 93 nejsou schválené. Překlady a backend beze změny.

## Sestavení 0.1.0-94 – opravy dosahu záhlaví, řazení a nabídky playlistů

Michal při testu 93 zjistil nefunkční řazení seznamu Playlisty a upřesnil,
že ⋯ chce vedle obalů přímo v seznamu playlistů, nikoli u názvu otevřeného
playlistu. Současně opakovaně zachytil pád při návratu až na úvodní stránku:
Playlist → přehrávání → Cast → zpět → jiný playlist → místní menu skladby →
zpět až na Knihovnu. Log má ReferenceError collectionSummary a pak
pure virtual method called / terminate called without an active exception.
Cast v tomto výpisu úspěšně potvrdil načtení; log neprokazuje Cast jako příčinu.

Prokázaná chyba 93: id uvnitř ListView.header není dostupné v obsluze mimo
komponentový kontext záhlaví. Sort handler volal přímo sortChoice.open(),
panel odkazoval přímo na collectionSummary.text. Záhlaví nyní explicitně
poskytuje openSort/closeSort a summaryText, používané přes list.headerItem.
Informace detailu se nevyhodnocují přes rušené záhlaví neaktivní stránky.

Podle obecného pokynu je řazení z pulldown v LibraryPage, CatalogPage (včetně
Oblíbených, skladeb/alb/interpreta v knihovně) a ContentPage rozbalováno pomocí
InlineChoice pod nadpisem, bez stránky SectionChoicePage. Formuláře a plné
obsahové stránky nejsou pouhé nabídky a zůstávají samostatnými stránkami.
Volby ve Hledání a navigační panel byly již rozbalovací/panelové.

Nabídka celého playlistu se přesunula k obalu v seznamu Playlisty. Tečky nebo
podržení řádku otevřou PlaylistCollectionMenu nad touto stránkou, bez otevření
PlaylistPage. Zvolený ListModel řádek se kopíruje. Původní playlist reader
načte potřebná data; čekání/chyba jsou vidět v panelu. Akce vyžadující celou
kolekci jsou do úplného načtení neaktivní. Otevření nemění přehrávanou frontu.
Požadavek i ID se ověřují proti aktuálnímu readeru; stale data nesmí provést
akci. Znovu použité edit/delete/library/save/play obsluhy zachovávají původní
kontroly vlastnictví a odpočty. ⋯ u názvu otevřeného playlistu odstraněno.

Ochrana životního cyklu: StableListHeader odložené polohování zastaví již při
deaktivaci stránky, znovu ověří aktivitu při spuštění a zastaví timer při rušení.
Otevřená místní menu se zavírají při Deactivating před odstraněním stránky;
rozbalené řazení se při opuštění zavře. Tato ochrana odstraňuje rizikový přístup
k rušenému view, ale nenahrazuje zásobník nativního pádu. Na hostu se původní
pure-virtual pád neprokázal; nelze jej zatím označit za definitivně vysvětlený
ani opravený. Je nutné zopakovat Michalův přesný postup na Jolle. Pokud pád
přetrvá, je potřeba nativní backtrace, nikoli další kosmetické pokusy.

Ověření: 503 testů; nový test používá skutečné záhlaví LibraryPage a vyvolává
řazení přes headerItem. Test menu playlistů ověřuje čekání, kopii cíle,
nezměněnou frontu, celou kolekci i odmítnutí zastaralého requestu. Qt5 test
ověřuje zrušení pending header timeru a 40 cyklů vytvoření/rušení záhlaví při
změnách sdíleného modelu. Devět QML prošlo qmllint, 468 překladů lrelease6.
Nativní Silica a pád Jolly těmito host testy nejsou simulovány. 94 čeká na
telefonní test; 93 nebyla schválena a nesmí být v dokumentaci označena za ověřenou.

## Sestavení 0.1.0-93 – viditelné nabídky a kratší pulldown kolekcí

Michal schválil viditelné ⋯ u položek s místní nabídkou, nabídku celé kolekce
u názvu a úpravu řazení knihovních playlistů. Porovnána odpovídající nabídka
collectionContextMenu v aktuálním desktop/Main.qml; význam a původní SFOS
obsluhy akcí jsou zachované, nové je jejich umístění.

Na otevřeném playlistu i detailu alba/interpreta/profilu/podcastu se akce celé
kolekce přesouvají z pulldown pod ⋯ u názvu. Posuvný CollectionActionPanel
zachovává mix/náhodné spuštění, zařazení celé kolekce, uložení do playlistu,
informace, odkazy, knihovní akci i editaci/smazání podle původní dostupnosti.
Akce zavře panel před spuštěním původního handleru; odpočty a request/ownership
kontroly se nemění. Panel zabírá nejvýše 80 % bezpečné plochy ve všech orientacích,
nezavádí novou stránku a zavře se i při opuštění stránky či zapnutí výběru.
Pulldown obsahuje ovládání stránky a výběru; dávkové akce zůstávají v pulldown.

⋯ jsou na řádcích s existujícím TrackActions/CollectionActions v playlistu,
frontě, katalogu, hledání a detailu kolekce. Klepnutí volá nativní openMenu(),
podržení zůstává. Text ponechává místo pro samostatný dotykový cíl. Při výběru
skladeb tečky mizí a zůstává značka výběru. Běžná editační/ComboBox menu tímto
nejsou přestavována. Tlačítko má přístupný český název Další akce.

V seznamu Playlisty je Obnovit před Řadit podle…; volba řazení otevírá stávající
InlineChoice v záhlaví bez přidání stránky a bez druhého viditelného tlačítka.
Zachovaná výchozí výška ValueButton u ostatních InlineChoice. Knihovní playlisty
a otevřený playlist nově používají stejný bezpečný viewport podle výřezu.

Ověření: 499 testů, z toho skutečné Qt5 testy nabídky a jejích signálů,
zakázaných akcí, limitu panelu v orientacích, pořadí menu, programového otevření
InlineChoice a skutečného klepnutí na ⋯ bez kliknutí na rodičovský řádek.
Deset dotčených QML prošlo qmllint; 467 českých překladů prošlo lrelease6.
Nativní gesta a vzhled na Jolle čekají na test 93. Michal potvrdil 92 na telefonu.
Cast ani backend přehrávání se v 93 nemění.

## Sestavení 0.1.0-92 – decentní zvýraznění režimů přehrávání

Michal schválil označování aktivního Náhodně a Opakovat pouze zvýrazněnou
barvou ikony a textu (Theme.highlightColor, v jeho ambienci světle modrá).
Trvalý modrý obdélník odstraněn; běžná krátká odezva při stisku zůstává.
Vypnuté režimy mají Theme.secondaryColor. Opakování jedné skladby zachovává
samostatnou ikonu a popisek. Přepínání ani význam režimů se nemění.
Ověření: qmllint; vizuální test na Jolle čeká. 91 Michal schválil na telefonu.

## Sestavení 0.1.0-91 – záhlaví seznamů a menu Oblíbené hudby

Michal schválil domluvené změny s mixem před náhodným spuštěním. Menu pouze
v Oblíbené hudbě má pořadí Zvukový výstup / Obnovit / Vybrat vše / Vybrat skladby /
Řadit podle… / Spustit mix Oblíbené hudby / Přehrát Oblíbené náhodně / Přejít na… .
Skryté akce nevytvářejí mezery; rozestupy dále odpovídají společnému pravidlu
pro sousední viditelné skupiny. Režim výběru zachovává dávkové akce a dostupnost.
Ostatním kolekcím se pořadí menu nemění.

ListView při změně výšky záhlaví ukotvuje řádky, takže rostoucí hláška načítání
může vytlačit titul nad horní okraj. Společný StableListHeader po změně výšky
srovná začátek pouze tehdy, pokud uživatel byl nahoře a právě neposouvá seznam.
Při čtení níže ponechá standardní ukotvení řádků. Použito v katalogu (včetně
Oblíbených), playlistech, detailech kolekcí, knihovních playlistech, hledání
a frontě. Zachováno postupné načítání i přehrávání již dostupných skladeb.

Ověření: 495 testů; skutečné Qt5 ListView ověřuje růst/zmenšení záhlaví nahoře
i zachování posunuté pozice. Test menu ověřuje pořadí, mix/shuffle signály a
mezery také v režimu výběru; osm dotčených QML souborů prošlo qmllint.
Nativní vykreslení a gesta na Jolle čekají na Michalův test sestavení 91.

Test 90 na telefonu: Michal zopakoval dohrání playlistu, čekání a spuštění
dalšího na zachovaném Castu. Přehrávání pokračovalo; log obsahuje úspěšné LOAD
potvrzení, také přímé selhání a záložní extrakci bez unexpected_stream_host.
Jeden průchod nevylučuje další občasné chyby. Konzolová diagnostika zůstává.
Cast se v 91 nemění.

## Sestavení 0.1.0-90 – oprava odmítnutého Cast fallback streamu

Michal zachytil během běžící 89 po dohrání playlistu a delší nečinnosti:
stream.credentials_ready → stream.direct_failed DirectAudioError →
stream.ytdlp_extracted → StreamResolutionError unexpected_stream_host.
Nový playlist se na stále zvoleném Castu nespustil. Tento výpis prokazuje, že
záložní extrakce proběhla, ale SFOS adresu odmítl vlastní podmínkou domény.
Neprokazuje expiraci cookies/URL ani nečinnost jako příčinu. Přesný hostname
nebyl vypsán a pro odstranění nesprávného předpokladu není potřebný.

Znovu porovnán aktuální desktop get_audio_stream/get_yt_dlp_audio_stream:
po důvěryhodné YouTube extrakci nevyžaduje googlevideo suffix. SFOS nyní stejně
akceptuje výslednou adresu z yt-dlp pro předem validované videoId, bez předpokladu
jedné CDN. Nejde o povolení adres z formuláře/uživatelského vstupu. Zachovány
HTTPS, neprázdný hostname, platná syntaxe/port, odmítnutí userinfo a řídicích
znaků/mezer. Podepsané URL se nepřepisuje a neposílají se s ním přihlašovací
hlavičky. Cast nadále musí potvrdit přesný obsah, ACK, session a stav. Anonymní
přímá cesta a její užší host pravidla se nemění.

Před opravou selhal nový integrační test skutečného resolve_stream přes
CastManager až k testovacímu receiveru s unexpected_stream_host; po opravě
projde a zachová pozici/pauzu. Další test simuluje konec fronty/Stop, zachovaný
přijímač a nový playlist s přímým selháním a URL z jiné HTTPS CDN. Dále ověřeny
credentials do yt-dlp, download=False, beze změny podepsané URL a bez úniku
soukromého tokenu v logu. Negativní testy nadále odmítají vadná URL.

Ověření: 493 testů. Jde o konkrétní opravu příčiny zachycené diagnostikou,
ne důkaz odstranění všech historických timeoutů. Skutečné odeslání této nové
fallback adresy přijímači musí potvrdit test 90 na Jolle; diagnostika zůstává.
Výpis z dosud běžící aplikace je zachovaný; před instalací 90 lze aplikaci zavřít.

Nedokončený design Oblíbené hudby se v 90 nemění. Domluvené pořadí menu čekající
na schválení: Zvukový výstup / Obnovit / Vybrat vše / Vybrat skladby / Řadit podle… /
Přehrát Oblíbené náhodně / Spustit mix Oblíbené hudby / Přejít na… . Prověřit také
nadpis posouvaný hláškou postupného načítání na všech dotčených stránkách.

## Sestavení 0.1.0-89 – společný vzhled a navigační panel

Michal přijal vodoznak 87 a výslovně schválil rozšíření na všechny stránky,
vyčištění společných pulldown menu a nahrazení Přejít na… panelem. Potvrdil také,
že při nereprodukovatelné Cast chybě pokračujeme v designu a diagnostiku sbírá
běžným spouštěním z konzole. Cast zůstává nevyřešený; jeho cesta se zde nemění.

PageWatermark sdílí stejné logo, umístění a krytí 7 % na všech 21 nativních
stránkách, včetně nativního dokončení přihlášení. Na Knihovně zachová původní
výpočet s výškou spodní lišty. Formulář Google je dál vlastní obsah WebView,
žádné logo se nevkládá do jeho stránky. Cover si zachovává obal/logo podle skladby.

BrowseMenu již neobsahuje verzi ani Účet. Verze zůstává v O aplikaci, přístup
k Účtu na hlavní stránce. Outputs byl v jiném překladovém kontextu, chybějící
BrowseMenu překlad je doplněn a skutečný QTranslator vrací Zvukový výstup.
Všechny existující akce a jejich enabled/visible podmínky zůstávají zachované.
Původní jednotlivé výrazy pro mezery nahradilo pravidlo podle předchozí viditelné
akce: uvnitř skupiny paddingMedium, mezi skupinami paddingLarge, před první
ani skrytou položkou žádná mezera. Hlavní menu má stejné běžné rozestupy.

navigate("navigation") otevírá jeden společný NavigationPanel nad aktuální
stránkou. Nepřidává stránku do pageStack, neobnovuje/neresetuje její seznam ani
neruší výběr pouhým otevřením/zavřením. Zachovává 12 cílů plus Knihovnu, dva
sloupce, bílé SVG a zvýraznění aktuální hlavní sekce. Posuvný grid omezuje panel
na 80 % bezpečné plochy a respektuje výřez ve všech orientacích. Volba dostupného
cíle zavře panel a použije stávající navigaci. Nedostupné osobní cíle zůstávají
neaktivní. Zavřít lze také tlačítkem či klepnutím mimo panel. Navigace/panel zvuku
se vzájemně zavírají; při otevření se skryje klávesnice. Starší NavigationPage
zůstává ve zdrojích, ale běžný Přejít na… k němu už nevede.

Ověření: 490 testů; Qt5 spouští skutečný BrowseMenu/NavigationPanel s tenkými
náhradami ovládacích prvků Silica. Ověřeny dynamické mezery pro různé kombinace
viditelnosti, nedostupné cíle, zavření a opakované otevření; původní navigační
testy nově ověřují nezměněný zásobník při otevření panelu a zachované přímé cesty.
Starý test konkrétního zdrojového výrazu pro mezeru nahrazen tímto Qt ověřením.
41 QML syntakticky prošlo, 466 překladů zkompilováno, BrowseMenu/NavigationPanel
překlady ověřeny skutečným QTranslator. Posouzení vzhledu, dotykových gest,
scrollování a výřezu na Jolle je další Michalův test 89.

## Sestavení 0.1.0-88 – určení původu Cast ValueError

Michal po přijetí designu 87 znovu zachytil nefunkční Cast všech výstupů kromě
telefonu. Výpis obsahuje select.connected a stream.failed/select.failed s
ValueError, cancelled=false. Zařízení tedy naváže spojení, chyba vzniká před
LOAD při získání streamu. Michal výslovně schválil přerušit design a řešit Cast.

Přečteny aktuální desktop get_audio_stream/get_yt_dlp_audio_stream, direct resolver
a test_direct_cast.py. Desktop fallback pouze vyžaduje vrácené URL; SFOS navíc
vyžaduje HTTPS a googlevideo host. Rozdíl je kandidát na vysvětlení, nikoli
potvrzená příčina. ValueError může vzniknout také v yt-dlp či při přípravě cookies;
bez přesnějšího údaje nelze poctivě rozhodnout ani povolit libovolné adresy.

resolve_stream nyní rozlišuje pevné důvody invalid_video_id, missing_stream_url,
invalid_stream_url, unsupported_stream_scheme, unexpected_stream_host. Stejné
platné URL nadále prochází stejnými pravidly. Nové milníky vyznačí přípravu
credentials, pád anonymní cesty a začátek/dokončení yt-dlp extrakce.
record_failure přidá poslední modul/funkci/řádek zdrojového kódu. Nezapisuje text
výjimky, traceback s lokálními proměnnými, URL, cookies ani jména skladeb. Důvod
je omezený výčtem, origin musí mít tvar module.function:line bez cest či URL.

Ověření: 489 testů; nové regrese ověřují jednotlivé důvody validace a bezpečný
původ obecné ValueError při potlačení soukromé zprávy výjimky. Celé Cast/QML,
audio, session a ostatní regrese prošly. 88 je zpřesnění diagnostiky, ne prokázaná
oprava příčiny. Další nezbytný krok: na telefonu zachytit stejnou chybu při
`sailjail /usr/bin/harbour-felismusic 2>&1 | grep 'FelisMusic Cast'` a podle reason/
origin provést konkrétní opravu. Není správné označit chybu jako vyřešenou.

Design hlavní stránky 87 Michal potvrdil jako hotový; při tomto kroku se nemění.

## Sestavení 0.1.0-87 – první návrh vzhledu hlavní stránky

Michal stanovil designový režim screenshot → společná dohoda → výslovné „můžeš“.
Po schválení upravena jen hlavní Knihovna a její nová provizorní Nápověda.
Pulldown je shora O aplikaci / Nápověda / Účet / Zvukový výstup. Duplicitní
přístup k výstupu přes přehrávač je výslovně chtěný. Skupina těchto čtyř položek
nemá skryté podmíněné oddělovače; ostatní pulldown nabídky se nepřestavují.

Dvanáct odkazů hlavního rozcestníku má původní pořadí a dostupnost. Písmo je
Theme.fontSizeMedium × 1.2, řádky nejméně Theme.itemSizeSmall × 1.2 a zároveň
respektují výšku textu. Jednoduché bílé SVG mají společný rozměr a tloušťku čáry,
text začíná ve stejném sloupci. Každá položka má vlastní ikonu (fronta, srdce,
playlist, noty, disk, interpreti, mix, profil, podcast, nahrané, historie, lupa).
Nezávisí na emoji ani dostupnosti konkrétní ikony systémového tématu.

Za obsahem je statický, neklepatelný vodoznak stávajícího loga vpravo uprostřed,
82 % šířky s omezením podle výšky, opacity 0.07. Tím zůstává vidět systémová
Ambience. Je to pokus určený k posouzení na Jolle; pokud ruší, Michal ho může
odmítnout a odstraníme jej. Jméno vlevo, titulek Knihovna vpravo a spodní přehrávač
se nemění. Při menší výšce/větším systémovém písmu zůstává stránka posuvná.

Nápověda má zatím jen text Tady připravujeme nápovědu. Je dostupná před
přihlášením i inicializací a nevymaže předchozí stránku; má obvyklý návrat,
společné menu a spodní lištu. Celá nápověda se doplní později.

Ověření přiměřené změně: 16 navigačních testů, včetně nového testu dostupnosti
Nápovědy před loginem, zachování zásobníku a opakovaného otevření bez duplicit.
Qt5 syntaxe dotčených QML prošla, všech 12 SVG bylo vykresleno QtSvg,
462 českých překladů zkompilováno. Žádný nový test jen na kopii pixelových
konstant; celý přehrávací suite se pro tuto vzhledovou změnu neopakuje.
Michalův telefonní test 87 a posouzení loga/velikosti textu zatím čekají.

## Sestavení 0.1.0-86 – samostatný přihlašovací tok

Michal přijal odlišnosti shuffle/cache, nezávislé fronty po úpravě playlistu,
živého návratu ke zdroji a ručního retry dynamického mixu jako přijatelné.
Před designem výslovně požaduje upravit matoucí přihlašování s celým YTM webem.
Přečten aktuální desktop LoginCandidate, backend open/start/finish/cancelLogin,
_launch_command, YTM_LOGIN_URL a test_login.py. Desktop aktuálně otevírá /library
v izolovaném browser profilu; netvrdíme, že sám používá Google-only stránku.
Přebíráme staged verify/publish a izolaci, mobilní navigaci přizpůsobujeme.

LoginPage začíná přímo na Google ServiceLogin pro službu YouTube s návratem
na kořen music.youtube.com. Při návratu schová WebView a zavolá jeho stop(),
aby uživatel nepřecházel do webové aplikace a nečekal na její úplné načtení.
Google formuláře ani druhý faktor se nečtou a nevkládá se do nich JavaScript.
Návratový URL je pouze podnět k ověření, nikdy důkaz přihlášení. HTTPS/host se
kontroluje přesně; podvržené subdomény, userinfo, query URL ani HTTP nestačí.

Nativní obrazovka ověřuje po dvou sekundách nejvýše 12 pokusů (busy nepočítá
za nový pokus), umožňuje nové ověření a návrat na Google. Return to Google zruší
původní backend request před novou navigací. Po login_ready dojde stejně jako
dřív k vyčištění WebView a návratu do aplikace. SessionStore/backend nejsou
měněné: pouze vlastní profil, ověřený účet a knihovna přes API, atomické uložení,
zrušení a ignorování pozdního výsledku. Přihlášení se nepublikuje podle adresy.

Ověření: 485 testů; šest nových testů spouští produkční QML funkce (první start,
odklad do inicializace enginu, return/hide/stop, nepřátelské URL, busy/completed,
retry bez načtení YTM a cancel před návratem na Google). QML syntaxe a 459
hotových českých překladů prošly. Skutečné Google přesměrování, zapsání cookies
Geckem po zastavení a přetrvání účtu vyžadují Michalův test 86 na Jolle;
automatické testy je nepředstírají. Pro test odhlásit účet, znovu se přihlásit,
pak restartovat a ověřit zachování účtu i přístup do knihovny.

Michal 86 otestoval a přijal podobu nového přihlášení jako velmi pěknou.
Podrobný rozsah testu restartu/perzistence samostatně neuvedl. Pořadí stránek
před přihlášením a po něm chce doladit později; nyní výslovně žádá žádné další
změny chování a uložení tohoto stavu do Gitu.

## Sestavení 0.1.0-85 – diagnostika neúspěšného Cast LOAD

Michal hlásí, že v 84 nejde přejít z hrajícího telefonu na reproduktor ani skupinu:
po timeoutu se zachová původní výstup. S prázdnou frontou zvolení Castu uspěje,
ale následné spuštění skladby timeoutuje. Rozlišujeme tedy připojení od načtení
média; příčina audio timeoutu není dosud potvrzená. Změna Object.assign v 84
nezasahovala do Python stream/LOAD cesty. Žádná další spekulativní změna timeoutů
nebo podmínek úspěšného načtení zde neproběhla.

Do stderr přidány krátké záznamy FelisMusic Cast: select.connect/connected,
stream.begin/ready/failed, load.begin/state/confirmed/timeout, fallback.begin/ready
a fáze selhání. Záznamy obsahují pouze explicitně povolené hodnoty: typ výjimky,
booleany ACK/accepted/content_matches/has_session/direct/cancelled a normalizované
stavy protokolu. Neobsahují text výjimky, URL, videoId, názvy skladeb/přijímačů,
IP, cookies ani payloady. Existující ochrana proti výpisu pychromecast URL zůstává.

Na telefonu zavřít běžící aplikaci a po instalaci spustit:
`sailjail /usr/bin/harbour-felismusic 2>&1 | grep 'FelisMusic Cast'`
Zkusit jeden timeout, předat tento výpis. Odliší problém získání URL, odeslání,
ACK přijímače a skutečného stavu média. 85 je diagnostické sestavení; odstranění
příčiny vyžaduje tato skutečná data z telefonu.

Ověření: 479 testů; nový test kontroluje, že log zachytí potvrzený stav a nevypíše
soukromou URL/token/title. Python syntaxe a diff kontrola prošly.

Michal následně potvrdil 85 na Jolle: všechna vyzkoušená přepnutí mezi různými
výstupy prošla bez zobrazené chyby. Timeout se při tomto testu nepodařilo
reprodukovat, jeho původní příčina zůstává nepotvrzená. 85 změnilo diagnostiku,
ne přehrávací algoritmus; úspěch testu se nevydává za prokázanou opravu timeoutu.
Ověřený blok 82–85 lze uložit společně. Další krok je Michalův průchod ovládáním
a designem; teprve po jeho návrzích UI úpravy a závěrečná RC kontrola.

## Sestavení 0.1.0-84 – stav Castu na starším JS a překlad chyby

Michal potvrdil ovládání 83 jako odpovídající představě, ale při přepínání se dál
objevuje anglická obecná chyba operace. Jednorázové problémy přijímače Pracovna
zatím považuje za samostatné pozorování, příčina není ověřená.

cast_status během přepínání/staré generace kopíroval zachovaný stav přes
Object.assign. Tento novější JS built-in nemusí být dostupný na telefonu.
Nový regresní test spouští skutečný registerHandlers v kontextu bez Object.assign:
před opravou TypeError, po kopii přes Object.keys zachová pozici/stav a aktualizuje
jen volume/mute bez výjimky. Oprava konkrétní nekompatibility není zatím důkazem,
že známe celý původ Michalovy chyby; potřebuje ověření 84 na telefonu.

Český překlad obecné chyby byl chybně vložen do kontextu PlaybackBar namísto
Backend. Přesunut a ověřen skutečným QTranslator nad zkompilovaným QM: Backend
nyní vrací českou větu. Při vložení do staršího XML se nesmí předpokládat odsazení
uzavíracího context; původní kontext Backend má jiné formátování.

Ověření: 478 testů; syntaktická kontrola dotčeného QML a 455 hotových překladů.
Zamykací obrazovka: SFOS určuje své ovládání; vlastní posuvník aplikace ani
přesměrování fyzických tlačítek na Cast podle Michalova přání nepřidáváme.

## Sestavení 0.1.0-83 – rychlé ovládání zvuku

Michal přijal zkoušené funkce 82 na Jolle: jednou se nepodařilo přepnout do
Pracovny, další pokus bez restartu aplikace/přijímače uspěl. Příčina nepotvrzena,
dál pozorovat. Fyzická tlačítka telefonu podle jeho testu hlasitost Castu neřídí.

České Outputs je nyní všude Zvukový výstup. Stránka obsahuje společnou spodní
PlaybackBar s návratem klepnutím na skladbu do Fronty. SoundButton v této liště
a TransportControls Fronty otevře společný QuickSoundPanel nad aktuální stránkou:
aktuální výstup je odkaz na jeho výběr, slider hlasitosti, mute a Zavřít.
Dlouhé podržení SoundButton přepíná mute rovnou. Panel zavře také klepnutí mimo
něj, navigace a otevření panelu schová klávesnici hledání. Tím je rychlé ovládání
dostupné i na hlavní stránce. Instalované vlastní SVG nevyžadují existenci
konkrétní theme ikony reproduktoru.

Cover má stále dvě systémové akce: Play/Pause a při Castu mute/unmute namísto
Stop. Při lokálním přehrávání zůstane druhou akcí Stop. Nepřidáváme nepodporovanou
třetí CoverAction. Odkaz: oficiální Sailfish Code Walkthrough / Application Cover.

Hláška Application connection failed neoznačovala specificky síť/YTM; vychází
z obecného Python.onError, který zahrnuje i výjimku jedné Python operace.
Bez tracebacku nelze určit původ konkrétní Michalovy chyby. Pro již inicializovanou
aplikaci nyní zní Jedna z operací aplikace selhala. Zkus akci zopakovat.
Po 12 sekundách se skryje pouze tato nezměněná zpráva, nikoli pozdější chyba
jiné operace. Při chybě inicializace zůstává původní pokyn restartovat.
Nejde o prokázanou opravu příčiny jednorázové výjimky.

Ověření: 477 testů; Qt5 načítá celý Backend se skutečným QtMultimedia a testuje
novou chybovou zprávu i to, že timer nepřepíše novější chybu. QML syntaxe a český
katalog ověřeny. Nový rychlý panel, spodní lišta a cover čekají na Michalův test
83; předchozí potvrzení 82 je nenahrazuje.

## Sestavení 0.1.0-82 – Cast, výstupy a hlasitost

Navazuje na Michalem potvrzené 81 a commit 6f32323. Přeneseny kontrakty
cast_discovery.py / cast_output.py / cast_streams a handoff z desktopu;
přečteny testy Cast discovery, switch/return, příkazů, přímého resolveru a prefetch.
Nové SFOS moduly cast_discovery/cast_transport/cast a QML OutputControl jsou
oddělené od lokálního QtMultimedia; fronta a původ skladeb zůstávají společné.

Výstupy jsou v hlavním i společném pulldown menu. Opt-in discovery zveřejňuje
pouze metadata audio přijímačů/skupin; připojení vznikne až po výběru. Přepnutí
zachová pozici/pauzu, skupina se zastaví před samostatným spuštěním člena.
Načtení vyžaduje ACK, přesný content_id a odpovídající stav/session. Odmítnutý
DirectCastURL má autentizovaný yt-dlp fallback; skutečný fallback URL/MIME se
uchová pro konec skladby a obnovu. Připravuje se URL následníka, nikoli celý soubor.

Stop i nové přehrání ruší staré generace. Příkazy jsou sériové a mimo UI;
opožděný seek/volume/load/connection-loss nesmí ovlivnit novější generaci/výstup.
Chyba cíle zastaví dotčený cíl před obnovou zdroje; nepotvrzený Stop cíle
nedovolí automaticky znovu rozehrát druhý výstup. Ztráta spojení je latched,
nepřepíná automaticky na reproduktor telefonu. Stejný výstup lze explicitně
znovu vybrat. Stop ponechá volbu výstupu, další start aplikace je lokální.
Při ukončení se cleanup řadí za rozpracované LOAD, aby pozdní ACK nezanechal
hudbu běžet až po dříve odeslaném STOP.

Návrat na telefon stahuje lokální skladbu, zatímco Cast může hrát dál. Po přípravě
potvrdí pauzu přijímače, předá soubor nativnímu Audio a čeká na dekodér/seekable.
Teprve pak se dokončí přepnutí a zastaví/odpojí Cast. Chyba lokální přípravy
ponechá Cast; chyba dekodéru uvolní soubor a může obnovit původní poslech.
Při návratu ze ztraceného/stopped výstupu se telefon sám nerozehraje.
Prázdný Cast lze vrátit lokálně bez vymyšleného videoId nebo stahování.

Lokálně slider/mute mění gain/mute této aplikace; systémová hlasitost SFOS
zůstává další vrstvou. Na Castu mění skutečný receiver volume/mute. Amber.Mpris
publikuje aktuální hlasitost a VolumeRequested směruje na stejnou funkci.
Fyzická tlačítka hlasitosti Jolly nejsou globálně přesměrovaná; jejich předávání
přes systém/MPRIS musí ověřit Michal na telefonu. Žádný zásah do PulseAudio/OHM.

Build skript kontroluje manifest a doplní PyChromecast 14.1.1, zeroconf 0.154.0,
protobuf 6.33.5, casttube 0.2.1 a ifaddr 0.2.0. zeroconf je ověřený source tarball
s čistými Python soubory a COPYING, protobuf univerzální wheel. Hostitelské ELF
se do Python payloadu nedostanou; Deno dál zůstává ARM64. Změna již existující
verze obnoví celý bundle, aby nezůstaly staré soubory/duplicitní ZIP položky.
RPM build manifest také kontroluje, takže starý vendor obsah neprojde potichu.

Ověření: 477 automatických testů; 36 QML syntakticky v Qt5;
450 dokončených překladů. Skutečný Qt5 spouští OutputControl a MPRIS s testovacími
hráči: předání stavu, chybové a staré callbacky, volume/mute, návrat i výpadek.
Python testuje ACK/fallback, rušení load/preparation, sériové příkazy, skupinu →
člen, bezpečné zotavení, pozdní ztrátu starého spojení a cleanup při shutdown.
Node ověřuje konec/opakování Castu bez lokální URI ve stejné frontě.
Izolovaný Python bez site-packages importoval všechny nové závislosti ze stage;
protobuf skutečně 6.33.5 s Python implementací (nikoli hostitelské 7.x).
SDK/RPM a skutečná zařízení tím nejsou otestována; scénáře pro Jollu jsou v README.

Po ověření tohoto bloku následuje Michalův průchod ovládáním/designem a následné
úpravy, pak závěrečná kontrola RC. Poznámka k prvnímu přihlášení/celému webu YTM
zůstává odložená a zachovaná v DESKTOP_PARITY.md; přihlašování se zde nemění.

## Sestavení 0.1.0-81 – návrat ke zdroji skladby

Michal potvrdil 80, commit `7a26c09`, a schválil realizaci návratu z Fronty
s praktickým testem na telefonu. Přečteny desktop._make_origin /
restorePlayingSource a test_source_marker.py. Desktop obnovuje úplné historické
snapshoty; SFOS používá zachovaný živý seznam nebo nové načtení stejných parametrů.
Tento rozdíl se nepovažuje za plnou shodu historického grafu původu.

Fronta má v nabídce konkrétní skladby Přejít ke zdroji; Info má stejnou akci jako
tlačítko, pokud je původ známý. Menu zachytí cíl při otevření, takže následné
přesunutí řádku nepřesměruje akci na jiný výskyt. Akce čte originJson dané položky,
nikoli queueSourceId celé fronty. Spodní přehrávací lišta dál otevírá Frontu.

Origin.js validuje destinaci, rozlišuje playlist, detail/sekci interpreta,
Nahrané/knihovní skladby/Oblíbené/Historii a hledání s původním dotazem,
rozsahem a filtrem. Existující odpovídající stránka se znovu použije; jinak se
otevře nová se stejným řazením a sekcí. Backend uloženého playlistu lze použít
i bez původní stránky: originReuse ponechá přesný request/cursor a znovu si
přivlastní čtečku. Pokud už data původního dynamického mixu nemáme, provede se
běžné načtení a zobrazí upozornění, že nový mix se může lišit.

Queue.withOrigin nyní ukládá videoId a přesný setVideoId výskytu playlistu
před zjednodušením playback snapshotu. Přenos jedné skladby z playlistové
nabídky zachovává tyto vstupní role stejně jako hromadný výběr. Starý index se
nepoužívá jako náhrada identity. Chybějící konkrétní playlistový výskyt se
nezamění za jinou kopii stejného videa. Jinde se dohledává podle videoId;
více shod lze rozlišit dostupnými metadaty, jinak zůstanou bez falešného označení.

SourceFocus reaguje na načítání, vyčká na odpovídající model a přesune jej
k nalezenému řádku s krátkým zvýrazněním. Nevolá play/startQueue/stop ani nic
nemění v poslechu. Již načtený prefix lze použít i při chybě další dávky.
Nenalezený/nejednoznačný výskyt oznámí zprávou. Generovaná doporučení nevyvolávají
nekonečné stahování při hledání. Ručně stránkovaný profil může automaticky
pokračovat nejvýše pěti dávkami; poté nabídne pokračovat stávajícím Načíst další.
Po chybě načtení zůstane cíl připravený pro nové načtení. Ruční změna zdrojové
sekce/řazení se neplete s čekajícím návratem díky porovnání kontextu.

Ověření: 443 testů. Node spouští produkční původ/navigaci/handlery a ověřuje
identitu duplicit, chybějící výskyt, záměnu pořadí, původ ručně přidané položky,
parametry hledání, odmítnutí neznámého kontextu, zachování queue/current/pozice
i přesného requestu zachovaného playlistu. Skutečný Qt 5 spouští SourceFocus:
postupné dávky, zvýraznění, metadata shod, chybu/retry, odlišný kontext,
generovaný zdroj a limit ručního načítání. Syntaxe všech 34 QML, git diff --check
a český katalog (428 dokončených překladů) v pořádku. Michal potvrdil 81
jako funkční na Jolle; připraveno ke commitu. Cast/hlasitost zůstávají na konec.

## Sestavení 0.1.0-80 – obal skladby v Lipstick coveru

Michal potvrdil 79, commit `97ebe78`. Na jeho žádost cover používá obal vybrané
skladby při přehrávání, pauze i po Stop; při spuštění bez skladby a jako fallback
naše stávající logo. Desktopový přehrávač používá playerThumbnail se zobrazením
jen při Image.Ready; Lipstick layout je vlastní mobilní provedení. Ověřeno také,
že Backend.stop běžně zachovává currentSong, zatímco clearQueue jej vyprázdní.

CoverPage má čtvercový obal, kompaktní název aplikace, nejvýše dva řádky názvu
skladby a jednořádkového interpreta. Logo vyplní plochu při prázdné URL, během
asynchronního načítání a při Image.Error. Samostatný obrázek alba se ukazuje jen
ve stavu Ready; původní obal nezůstává jako zástupce nové skladby. Přepnutí na
další platný obal obnoví jeho zobrazení. Logo používá PreserveAspectFit, alba
PreserveAspectCrop. Rozměry respektují prostor nad systémovým coverActionArea;
Play/Pause a Stop zůstávají beze změny.

Používá se existující icons/172x172/harbour-felismusic.png, nově instalovaná i
vedle CoverPage.qml, bez duplikování zdrojového PNG nebo závislosti na internetu.
UI nevyžaduje nové překlady. MPRIS/zamykací obrazovka a Cast se tím nemění.

Ověření: 435 automatických testů a syntaxe CoverPage.qml. Nový Qt 5 test drží
produkční image/layout bindings, nativní obálky CoverBackground/Label/akce pro
host nahrazuje Item/Text. Skutečné Qt Image zkouší idle/logo, platný obal,
metadata zachovaná v nehracím stavu, chybějící URL, neexistující soubor/Error,
obnovení platného obrázku a vyprázdnění výběru. U tří rozměrů ověřuje čtverec,
text na nejvýše dvou řádcích a prostor obsahu nad ovládáním. Nejde o skutečný
test Lipstick compositoru nebo gest na Jolle. Kontrola instalace ověřuje lokální
logo ve správné qmake skupině. Michal potvrdil sestavení 80 jako funkční
na Jolle; připraveno ke commitu.

## Sestavení 0.1.0-79 – souhrny kolekcí

Po automaticky ověřené 78 Michal požádal o Souhrny kolekcí; Cast a hlasitost
přesunul na konec funkčních bloků. Nové pořadí je v DESKTOP_PARITY.md.
Přečteny desktop._collection_header / detailHeaderSummary, hlavička Main.qml
a test_collection_headers.py. Souhrny používají již načtená data, bez nových API
požadavků pouze kvůli hlavičce nebo Informacím.

Alba, Nahraná alba a playlisty přenášejí autora/interprety, validní rok,
serverový trackCount, délku kolekce, vlastní obal a popis. Neplatné boolean/
textové počty se nepovažují za nulu; chybějící metadata se nevymýšlejí.
Typed výsledky hledání a knihovní alba předávají stejný malý summaryJson
pro Informace i bez otevření/stažení skladeb. Modely zachovávají jednotné role.

CollectionSummary pod názvem detailu uvádí autora/rok, načtený počet při
stránkování a dokončený počet po dočtení. Nedostupné řádky SFOS na rozdíl od
části desktopových seznamů zachovává, proto explicitně rozlišuje počet
přehratelných skladeb z celkového počtu. Délka se spočítá až pro dokončený
seznam, ze všech přehratelných výskytů s kladnou známou délkou, včetně duplicit.
Pokud chybí byť jedna délka, ponechá se pouze skutečná serverová délka kolekce
nebo se údaj vynechá. Součet dostupných skladeb je tak označen. Mix ukazuje jen
načtený počet, bez předstírané konečné délky/počtu. Interpret/profil/podcast
ukazuje počet aktuální sekce; popis a další metadata pouze pokud je API dodá.

Informace v pulldown detailu otevřou zachycený souhrn, obal a popis kolekce.
Informace z řádku hledání/knihovny používají dostupná metadata, ne falešný nulový
počet. Texty jsou plain text, zalamují se a neberou prostor dlouhým popisem na
samotné stránce skladeb. Profilové cache zachovávají hlavičku příslušné sekce.
Odebrání výskytů playlistu upraví známý celkový počet a zneplatní starou
serverovou délku; souhrn přepočítá zbývající skladby. Přesun nemění součet.
Mezery před/za Informacemi respektují již zobrazené skupiny a nevzniká dvojitá
mezera za přehrávacími akcemi interpreta.

Automatické ověření: 433 testů, včetně pravidel metadat, částečného/dokončeného
seznamu, neznámé délky, nedostupných položek, duplicit, Nahraných, hledání,
přepočtu po odebrání a stavů mezer v menu. Reálné Qt 5 ověřuje produkční
souhrnné vazby/JS nad ListModel (Silica Label v host testu nahrazuje Qt Text),
nikoli fyzické rozložení na telefonu. Syntaxe 33 QML/Python a kompilace českého
katalogu (420 dokončených překladů) v pořádku. Michal potvrdil sestavení 79
jako funkční na Jolle; připraveno ke commitu. Cast ani hlasitost nejsou součástí 79.

## Sestavení 0.1.0-78 – výběr po neúspěšném odebrání z playlistu

Michal potvrdil 76–77, commit `64831b4`, a výslovně zadal testování tohoto
chybového scénáře pouze automaticky. Žádná další telefonní simulace Wi-Fi
nebo skutečné mazání jeho playlistů nejsou k ověření požadované.

Porovnáno desktopové _remove_detail_playlist_items a zpracování výsledku
playlist_remove_item: výběr se ruší až po úspěchu, při chybě zůstává. Příčina
v SFOS byla v selectionReady: zahrnovala removal.pending a při jeho nastavení
okamžitě volala clearSongSelection. Stav platnosti výběru nyní nezávisí na
čekajícím odebrání; čekání blokuje pouze selectionActionsReady. Zásah je malý,
bez změny API zápisu, menu nebo jejich mezer.

Čtecí chyba zachová řádky, označené výskyty a možnost zkusit odebrání znovu.
Nejasný výsledek zápisu také zachová řádky a výběr, ale další odebrání/přesun
blokují dosavadní ochrany až do Obnovit. Neprobíhá automatické opakování zápisu;
timeout totiž neříká, zda server změnu provedl. Obnovit může změnit pořadí,
proto zneplatní staré indexy výběru. Úspěšné odebrání nebo potvrzené chybění
položek výběr vymaže strukturální změnou modelu, jako dosud.

Zrušení výběru uživatelem se při pozdější chybě nevrací. Obnovení, jiný request,
změna účtu či struktury modelu nadále ruší neplatný výběr. Opožděný výsledek
jiného požadavku/playlistu jej nezmění. Rozehrané audio zůstává nedotčené.

Ověření: test_playlist_removal_failure.py simuluje čtecí timeout bez zápisu,
serverový STATUS_FAILED a timeout před i po provedení změny; kontroluje jeden
zápis a sanitizovaný výsledek. Skutečný Qt 5 s ListModel a produkčními funkcemi,
vazbami a signály ověřuje pending/read_error/uncertain/úspěch, stale výsledek,
Obnovit, zrušení výběru a odhlášení. Nejde jen o model napsaný podle implementace.
Celkem 422 testů; syntaxe PlaylistPage.qml a git diff --check v pořádku.
Sestavení RPM 78 zde nebylo provedeno; chybové scénáře jsou automaticky ověřené,
nikoli vydávané za Michalův telefonní test.

## Sestavení 0.1.0-77 – oprava hodnocení Nahraných

Michal při testu 76 upozornil, že desktop dovoluje hodnocení Nahraných.
Opětovně ověřeny backend.playerCanRate a _playlist_song_supported, který
výslovně přijímá upload_song i pro rateTrackFrom. Zákaz v 76 byl chybný,
nikoli desktopové omezení. Hodnocení nesmí záviset na librarySupported.

Backend.ratingFor/loadRating/rateSong nyní přijímají upload_song; Informace
mají samostatné ratingSupported pro tlačítka LIKE/DISLIKE/INDIFFERENT.
Omezení změn knihovny a veřejných odkazů Nahraných zůstávají samostatná.
Dohledání neznámého stavu používá autentizovaný watch probe přes videoId;
serverové chyby zůstávají UNKNOWN/retry jako u veřejné skladby.

Automatická regrese ověřuje upload lookup a všechny tři potvrzené zápisy,
nezávislost tlačítek hodnocení na knihovně i zbylé nepodporované typy.
Prošlo všech 417 testů, syntaxe dotčených QML a git diff --check.
Michal potvrdil 76 i opravu 77 jako funkční na Jolle. Připraveno ke
společnému commitu v jeho terminálu.

## Sestavení 0.1.0-76 – hodnocení a Oblíbené

Michal potvrdil 75, commit `dbc439d`, a požádal o samostatný blok hodnocení
a Oblíbených. Zachování výběru při neúspěšném odebrání z playlistu zatím
zůstává dalším samostatným úkolem.

Neznámé hodnocení hrající skladby se dohledává na pozadí přes autentizované
get_watch_playlist(videoId,limit=1), stejně jako desktopové
ensure_song_like_status / _resolve_rating_async. Otevřené Informace mohou
nezávisle dohledat jinou skladbu; její požadavek nezruší čtení hrající skladby.
Známý stav z načtených dat či potvrzeného zápisu se znovu nestahuje.
Info ukazuje probíhající/nezdařené zjišťování a nabízí opakování po chybě.
V 76 byly chybně vyloučeny i Nahrané; opraveno v 77. Explicitní epizody
zůstávají mimo hodnocení.

Odchylka od desktopu je úmyslná: síťová chyba, nenalezený přesný videoId
nebo neznámý stav ponechá UNKNOWN, nepředstírá INDIFFERENT. Vrácený správný
řádek bez likeStatus znamená INDIFFERENT, stejně jako desktop. Čtení neblokuje
audio; každý požadavek má vlastní klient/lane, starý účet se při importu/odhlášení
invaliduje. Pozdní výsledek čtení nesmí přepsat novější zápis stejné skladby.

Potvrzené hodnocení aktualizuje session cache pro všechny seznamy/Info,
raw role všech duplicit ve frontě, snapshot i currentSong. Zachová identitu
výskytů, pořadí, původ, výběr a pozici audia. Nepotvrzený zápis nechá předchozí
stav. SFOS zůstává u explicitních akcí v Informacích; desktopové optimistické
přepínání tlačítek v horním přehrávači se sem nekopíruje.

Oblíbené se obnoví po potvrzené změně hodnocení a při novém vstupu přes
navigaci, i když stránka zůstala v zásobníku. Návrat obyčejným pop z Info nebo
ukládání sám nevyvolává nové načtení/nezahodí rozpracovaný výběr. Samotné
zjištění hodnocení neobnovuje Oblíbené: má oddělenou revizi od zápisu a nezpůsobí
smyčku stahování. Čerstvá dávka Oblíbených aktualizuje známé stavy (i změny
provedené mimo aplikaci), ale dávka objednaná před novým místním zápisem ho
nesmí přepsat. Obnovený seznam nemění obsah již rozehrané fronty.

Ověření: 416 automatických testů, včetně souběžných čtení, ochrany zápisu,
chyb/retry, odhlášení, externí změny a navigace. Skutečný Qt 5 ověřuje automatické
spuštění čtení změnou currentSong, aktualizaci srdíčka/ListModel duplicit a absenci
rekurzivního dotazování. Syntaxe všech 32 QML a Pythonu v pořádku, překlady
411 dokončených. Michal potvrdil 76 i navazující opravu 77 na Jolle.

## Sestavení 0.1.0-75 – jednoduché sdílení veřejných odkazů

Michal potvrdil 74 jako funkční a uložil commit `68f8e72`. Na jeho žádost
nyní pokračujeme jednoduchým Sdílením před blokem hodnocení/Oblíbených.

Z desktopového public_links.py a test_public_links.py přenesena pravidla
kanonických odkazů: song/video → watch?v, album/single/ep → browse/MPRE,
artist (včetně knihovního MPLAUC aliasu) → channel/UC, běžný playlist
PL/OLAK5uy (včetně VL aliasu) → playlist?list. Neprovádí se žádné API čtení.
Nahrané, privátní entity, osobní mixy, LM/LL/SE a nepodporované typy
profil/podcast/episode nemají tyto akce, stejně jako desktop.
Playlistový odkaz nemění jeho viditelnost ani přístupová práva.

Kopírovat odkaz / Otevřít odkaz v prohlížeči jsou ve společných nabídkách
skladeb/kolekcí, v pulldown detailu alba/interpreta/playlistu a v Informacích.
Během výběru skladeb se odkaz celé kolekce nenabízí. Kontextová nabídka
zachytí odkaz při otevření, aby pozdější změna modelu nezaměnila entitu.
Sdílení funguje i bez připojení/načtených skladeb; přehrávání a účet nemění.
Používá nativní Silica Clipboard.text a Qt.openUrlExternally. Kopírování
potvrdí krátká zpráva, selhání prohlížeče/schránky se nehlásí jako úspěch.
Zpráva je ve středu orientovaného contentItem, mimo výřez a bez trvalé lišty.

Validace cíle i před skutečnou akcí povoluje pouze kanonické HTTPS URL
music.youtube.com, známé cesty/ID a délku do 512 znaků. Další parametry,
fragment, cizí host nebo koncový newline neprojdou. JS validace odpovídá
Python fullmatch, ne volnějšímu JS dolaru před koncovým newline.

Ověření: 404 testů, syntaxe všech 32 QML, české překlady (408 dokončených).
SDK zdroje potvrzují Clipboard singleton, ContextMenu.active a orientovaný
ApplicationWindow.contentItem. Michal sestavení 75 otestoval a potvrdil jako
funkční na Jolle. Připraveno ke commitu v jeho terminálu. Žádné systémové sdílecí menu
ani přijímání odkazů do aplikace se v tomto bloku nepřidává.

## Sestavení 0.1.0-74 – fronta a doplňování zdrojů

Michal přijal 73; Git baseline `2a168d9`. Dohodnuté pořadí dalších bloků
je uložené v DESKTOP_PARITY.md. Tato změna řeší pouze frontu/zdroje;
hodnocení, neúspěšné zápisy, sdílení, Cast a konečné úpravy UI následují zvlášť.

Ruční vložení jedné skladby, výběru nebo celé kolekce již neodpojuje
postupně načítaný playlist, katalog/knihovnu ani obsah interpreta/alba.
Dynamický mix pokračuje stejným WatchPages cursorem i po ručním vložení;
výskyty a duplicity z tohoto zdroje se zachovávají. Běžné rádio nadále
odstraňuje duplicitní doporučení vůči celé aktuální frontě. Přesun/odebrání
invaliduje rozpracovaný rádiový výsledek, stejně jako vložení, a umožní nový
požadavek nad upravenou frontou. Samotná úprava nespustí pozastavené audio.

Zánik zdrojové stránky nepřeruší ještě používanou čtečku. Její vazbu si drží
fronta; výměna/vyprázdnění fronty ji uvolní a opožděná dávka se ignoruje.
Opravené rušení konečného mixu Nahraných cílí na skutečný upload_mix request,
nikoli nesouvisející playlist. Stop ponechává frontu a brání automatickému
rozběhnutí po pozdějším dokončení dávky, jako dosud.

Každý výskyt nese malé neměnné originJson se zdrojovou navigací a původním
indexem. Index pokračování se počítá nezávisle na ručních úpravách fronty;
hledání ho uchová před odfiltrováním kolekcí. Přesuny, kopie a duplicity si
původ ponechají. Doporučení/generované mixy mají index -1. Jde o základ
pozdějšího návratu ke zdroji, nikoli již hotové UI nebo plný desktopový graf
snapshotů. Celý seznam se nekopíruje do každé skladby; velikost zůstává lineární.
Přesná historická podoba změněného zdroje se zatím neobnovuje.

Ověření: 398 automatických testů, syntaxe všech 32 QML a samostatná zkouška
skutečného Qt 5 ListModel (kopie rolí včetně setVideoId a zachování původu).
Testy simulují čekající dávky bez nutnosti vypínat Wi-Fi: ruční vložení,
přesun/odebrání, zavření stránky, záměnu fronty, zastavení, duplicity,
opožděný rádiový výsledek a správný úklid upload_mix. Michal sestavení 74
otestoval a potvrdil jako funkční na Jolle. Připraveno ke commitu v jeho terminálu.

## Sestavení 0.1.0-73 – pořadí Nahraných a výchozí Alba

Michal potvrdil 72 jako funkční. Na jeho žádost se sekce Nahraných nabízejí
v pořadí Alba → Interpreti → Skladby a nově otevřené Nahrané začínají Alby.
Opětovný návrat na již otevřenou stránku zachovává její stav jako dosud.
Michal potvrdil opravu 73 jako funkční na Jolle. Prošlo 14 navigačních testů
a kontrola syntaxe dotčených QML souborů. Blok 72 má 391 úspěšných testů;
společný commit 72–73 provede Michal v terminálu.

## Sestavení 0.1.0-72 – knihovní Profily a Podcasty

Michal přijal 71 včetně hledání v Nahraných; commit `efc9f11`. Na jeho žádost
je navazující blok Profilů a Podcastů společný. Obě položky rozcestníku/Přejít
na jsou nyní aktivní pro přihlášený účet a otevírají své CatalogPage seznamy.
Karty mají Otevřít/Informace, prázdné a chybové stavy a postupné načítání.
Nové řazení používá nativní InlineChoice s bezpečným viewportem z 66/71.
Starší výběry v ostatních seznamech se hromadně nemigrují.

Reference: Desktop loadLibrarySection(channels/podcasts), profiles.py,
selectProfileSection/loadMoreProfile a test_profiles.py/test_podcast_details.py.
Profily načítají přesný serverem vydaný filtr a params z knihovní landing
stránky; nejde o get_library_artists/get_library_channels. Původní kompletní
load_library_profiles je kompatibilní obálka nad novým generátorem stránek.
Typy a validační pravidla z desktopu zůstávají, opakovaný cursor/neznamý
renderer je chyba, nikoli prázdný úspěch. Načtené karty lze otevírat ihned.
Výchozí pořadí YTM, A–Z/Z–A místně casefold(title,subtitle); setříděný
načtený prefix se nahrazuje po dávkách, bez duplicitních profilových ID.

Detail profilu navazuje na hotové Videa/Playlisty. Přepínání sekcí nyní
uchovává načtené řádky, request, cursor, možnost další dávky i stav opakování
po chybě. Zaparkované čtečky přežijí přepnutí sekce i vnořený playlist;
Obnovit a zánik stránky je uvolní. Během požadavku je přepnutí sekce neaktivní,
stejně jako desktop. Další část je ruční, nikoli automatické stažení celého
videoarchivu. Přehrání používá kopii načtené části. Výběr/Vybrat vše pracuje
s právě načtenými videi; uložení celé načtené videočásti do playlistu je nyní
přímo v nabídce. Playlist na profilu se nejdřív otevře a používá běžné akce.

Podcasty používají vlastní get_library_podcasts a grid continuations se stejným
body/order. Uložené epizody SE, Nové epizody RDPN a běžný MPSP podcast se
normalizují jako podcastové kolekce, nikoli hudební playlisty. Zachováváme
položky skutečně vrácené YTM. Detail rozlišuje get_saved_episodes(limit=None),
get_episodes_playlist(RDPN) a get_podcast(id,limit=None); SE/RDPN vyžadují
osobní API bez anonymního fallbacku. Prázdná sbírka epizod je platný výsledek.
Přehrávání, fronta, výběr a Info navazují na blok 68. Podporované ukládání
závisí na skutečném typu řádku; generické řádky zůstávají stejně jako desktop
song, explicitní episode se nenabízí pro hudební playlist/katalogový mix.

Rozsah desktopového GUI zahrnuje čtení knihovních podcastů a epizod; nebyly
nalezeny připojené akce změny odběrů profilů/podcastů nebo ukládání/odebírání
jednotlivých epizod. Dřívější poznámka o chybějící správě odběrů není důkazem
hotové desktopové funkce. Takové nové zapisovací akce se v tomto bloku
nevymýšlejí od nuly; sdílení veřejných odkazů zůstává samostatný blok.

Automatické ověření: 391 testů včetně reálného parseru knihovních podcastů,
serverem vydaného profilu/params, postupného načítání, přesných endpointů
SE/RDPN/podcastu, autentizace, řazení, cache/retry a úklidu profilových čteček.
Reálný Qt ListModel ověřuje přepnutí sekcí bez opakovaného načtení. Syntaxe
všech 32 QML, Python a kompilace českých překladů prošly. Michal potvrdil
sestavení 72 jako funkční na Jolle.

## Sestavení 0.1.0-71 – celá sekce Nahrané

Michal potvrdil zkoušené funkce 70 a uložil commit `06312a6`. Následující
společný blok zapojuje Nahrané na hlavním rozcestníku i v Přejít na.
Dostupnost vyžaduje účet. Jeden CatalogPage s identitou felismusic-uploads
přepíná Skladby/Alba/Interprety nativními InlineChoice; další nabídka vybírá
serverové řazení Nově přidané/A–Z/Z–A. Viewport respektuje výřez ve všech
orientacích. Návrat přes Přejít na zachová právě otevřenou sekci.

Reference: desktop loadLibrarySection/upload_songs, UploadSongPages,
load_upload_album, startUploadArtistMix, shuffleUploadSongs a testy
upload_song_pages/order/actions/navigation/shuffle/artist_mix.
UploadSongPages je převzatý z desktopu, první veřejný parser volá limit=0
na kopii klienta, pokračování používá stejný body/order a přesný cursor.
Seznamy alb/interpretů používají odpovídající privátní API a jejich původní
parser s pokračováním. Načtené části jsou hned použitelné; skladbové výskyty
se nededuplikují, karty kolekcí ano. Chyba další části zachová načtené řádky.

Nahrané skladby mají přehrávání, menu skladby, Informace/rating, výběr,
Vybrat vše, vložení jednotlivě/výběrem/celým seznamem jako další nebo na konec,
uložení do existujícího/nového playlistu a místní náhodné spuštění. Hromadné
akce vyžadují dokončené načtení. Typ upload_song a privátní album/artist ID
přežijí frontu i Info. Alba a interpreti otevírají existující privátní detaily,
včetně obalů, návazných odkazů, hromadných akcí a řazení skladeb interpreta.
Metadata radioId z karty interpreta se předají detailu bez dalšího stahování
seznamu interpretů; při vstupu z hledání/odkazu zůstává záložní přesné dohledání.
Nahrané nepřebírají katalogový mix skladby nebo zápis do online knihovny.

Mix nahraného interpreta používá přesně vydané privátní radioId a konečný
WatchPages(shuffle=False, limit=None), nikoli RDAMPL/radio první skladby.
První použitelná část založí frontu, zbytek se přidává průběžně. Duplicity,
serverové pořadí, upload typ, metadata a ručně vložené položky zůstávají.
Nespouští se katalogový refill; při přirozeném konci skončí. Nová fronta má
shuffle i repeat vypnuté. Původní poslech se do prvního úspěšného výsledku
nemění. Stop/odchod před prvním výsledkem jej invaliduje. Po spuštění Stop
ponechá načítání fronty, ale nesmí obnovit poslech; stejně jako desktop.
Vazba na průběžný zdroj Nahraných přežije ruční vložení do fronty i v hlavním
seznamu skladeb. Nové přehrávání čtečku uvolní; pozdní chyby/dávky cizího
požadavku se ignorují. Chyba pokračování ponechá načtenou část a upozornění.

Automatické ověření: 378 testů, včetně převzatých skutečných parserových
regresí, privátní autentizace, přesných endpointů/cursorů, duplicit, navigace,
reálné Qt geometrie výřezu a JS toku prvního načtení/appendu/ručního vložení/
ukončení/chyby. Syntaxe všech 32 QML, Python a kompilace českého katalogu
prošly. Michal sestavení 71 přijal jako funkční na Jolle, včetně hledání
v Nahraných. Upozornil na specifické chování YTM a obtížné rozlišení chyb
od funkcí či dat, které server u nahrávek vůbec nenabízí. Nejde o potvrzení
každé volitelné větve API. Známé omezení místního SDK se znovu neřeší;
commit provede Michal v terminálu.

## Sestavení 0.1.0-70 – mix interpreta/Oblíbených a přímé náhodné spuštění

Michal potvrdil celé 69 a uložil commit `9dc9f39`. Na jeho žádost je tento
navazující blok společný, bez dělení na jednotlivé akce/buildy.

Reference: desktop `startArtistPlayback`, `startLikedPlayback`,
`shuffleLibrarySongs`, `core.artist_action_queue` a testy
`test_artist_playback.py`, `test_liked_playback.py`, `test_collection_radio.py`.
Mix interpreta používá vydané `radioId` beze změny přes watch playlist ID,
limit 100, bez parametru radio stejně jako desktop. Nevytváří RDAMPL prefix
ani rádio první skladby. Mix Oblíbené hudby používá autentizované RDAMPLLL
s radio=True; chybějící přihlášení nesmí přejít na anonymní API.

Pulldown interpreta nabízí Přehrát interpreta náhodně / Spustit mix interpreta
ve všech sekcích včetně knihovní. Metadata drží radioId odděleně od dostupnosti
skladeb: interpret s prázdným seznamem může mít platný mix. Náhodné přehrání
vychází z veřejných skladeb interpreta, i při spuštění z knihovní části,
Alb nebo Singlů. Aktuální kompletní veřejné Skladby se zamíchají místně;
z ostatních sekcí se veřejný seznam načte na pozadí, se stejnou volbou řazení
skladeb. SFOS načítá sekce na požádání, na rozdíl od desktopové sdílené cache.
Případné nedokončené načítání neposkytne částečný náhodný seznam.

Oblíbené mají Přehrát Oblíbené náhodně / Spustit mix Oblíbené hudby; knihovní
Skladby mají Přehrát skladby náhodně. Tyto náhodné akce pracují s dokončeným
načteným seznamem bez nového API požadavku a zachovávají všechny duplicitní
výskyty. Nedostupné řádky se nepřehrávají. Během načítání/chyby/výběru skladeb
nejsou nové akce dostupné; profil, podcast, historie a nahraný interpret
nepřebírají veřejné akce interpreta. Samostatné akce nahraných zbývají.

Původní audio/fronta/repeat zůstávají do úspěšného výsledku. Nová náhodná
fronta nastaví shuffle a vypne repeat; nový mix vypne shuffle i repeat.
Mix naváže na stávající automatické doplňování rádia a deduplikaci doporučení.
Stop, nové přehrání/úprava fronty a opuštění nebo obnovení zdrojové stránky
invalidují čekající výsledek. Nový request nesmí zrušit stará stránka.
Do Fronty se po asynchronní akci přechází teprve po úspěchu; chyba ponechá
původní poslech a ukáže krátkou zprávu. Podmíněné mezery oddělují nové akce
a skupiny bez zbytků při jejich skrytí.

Automatické ověření: 361 testů, včetně přesných endpointů/ID, autentizace,
veřejného seznamu z MPLAUC, zachování duplicit, selhání částečného načítání,
zrušení pozdního výsledku, resetu režimů, automatického refillu a reálného Qt
signálu pro jednorázový přechod do Fronty. QML/Python syntaxe a český překlad
prošly. Michal sestavení 70 nainstaloval na Jollu a potvrdil, že funkce,
které zkoušel, fungují. Konkrétní rozsah testů nerozepsal; nejde o potvrzení
všech hraničních stavů. Známé omezení SDK v tomto prostředí se znovu neřeší.
Commit 70 bude proveden Michalem v jeho terminálu.

## Sestavení 0.1.0-69 – nativní nabídka sekcí interpreta

Michal hlásí 68 jinak v pořádku a požaduje upravit sekce interpreta na trase
Hledat → Knihovna → Interpret → Otevřít interpreta. ContentPage nahrazuje
stránkový výběr společným InlineChoice z Hledání. Nabídka se rozbaluje pod
volbou, neotevírá novou stránku a viewport rezervuje výřez ve všech orientacích.
Stejný ovladač sdílí profil (Videa/Playlisty). Význam a API sekcí zůstávají;
řazení a jiné starší výběry se nyní nemigrují. Geometrický Qt test ověřuje
SearchPage i ContentPage ve všech čtyřech orientacích. Prošlo 344 testů,
kontrola syntaxe ContentPage a kompilace českého překladu. Michal potvrdil
celé sestavení 69 jako funkční na Jolle, včetně celého bloku Hledání z 68.

## Sestavení 0.1.0-68 – celé Hledání v jednom bloku

Michal potvrdil 67 a požádal dokončit celou sekci místo jednoho filtru na build.
Commit 67 je `421eb1f`; celý blok 68 Michal následně ověřil v sestavení 69.

Katalog nabízí Vše, Skladby, Videa, Alba, Interprety, Playlisty, Profily,
Podcasty a Epizody. Knihovna nabízí Vše/Skladby/Alba/Interprety; Nahrané
hledají bez typu. Volby se řídí desktopovým `search(mode, scope)` a limit je 20.
Soukromé rozsahy vyžadují účet a nikdy nespadají do anonymního katalogu.
Převzatý `search_adapter.py` respektuje serverem zvolenou záložku Knihovny
bez změny sdíleného klienta a zachovává veřejný parser i continuations.

Smíšené výsledky mají jednotné role, označení typu a odpovídající detail.
Dlouhé podržení skladby/videa/nahrané skladby/epizody nabízí TrackActions;
kolekce mají Otevřít/Informace a po otevření příslušné akce detailu. Informace
kolekce zobrazují metadata z výsledku, ne nový požadavek na plný souhrn.
Výběr jednotlivých skladeb i Vybrat vše označí pouze přehratelné řádky,
zachová duplicitní výskyty i pořadí. Klepnutí na audio nyní tvoří frontu
ze všech přehratelných výsledků od zvoleného výskytu, jako desktop.
Nový dotaz/rozsah, změna účtu a opožděné odpovědi nesmějí obnovit starý výběr.

Nové návazné větve: soukromé nahrané album a interpret (jejich vlastní API,
obálky a privátní odkazy); profil s oddělenými videi/playlisty; podcast a epizody
včetně odlišení SE, RDPN a běžného podcastu. Profily používají přesný desktopový
parser a ruční pokračování přes Načíst další. Při chybě další stránky zůstane
původní kurzor i načtené řádky, tlačítko nabídne nový pokus. Zaparkovaná čtečka
přežije vnořený detail a zruší se při zániku stránky nebo Obnovit. Přehrání
profilu používá kopii načtené části, neváže frontu na další ruční pokračování.

Typ skladby přežije kopii fronty i Informace: nahrané a explicitní epizody
nenabízejí katalogový mix ani zápis do katalogové knihovny; explicitní epizody
se neukládají do hudebního playlistu. Stejně jako desktop ponecháváme generické
řádky bez resultType z podcastového API jako běžné skladby. Rating zůstává
řízen videoId. Veřejné sdílení je samostatný zbývající blok, tímto není dokončeno.

Vzor z 66 je vyčleněn do InlineChoice.qml: dvě nativní nabídky se vzájemně
zavírají, rozbalují se dolů a celý viewport respektuje výřez JP2026. Starší
výběrové stránky se hromadně nemigrují. Profily/Podcasty/Nahrané na hlavním
rozcestníku zatím zůstávají neaktivní – tento blok dokončuje jejich hledání
a detaily, nikoli vstupní knihovní sekce nebo správu odběrů podcastů.

Automatické ověření: celá sada 343 testů, reálný Qt ListModel se smíšenými
rolemi a nezávislou kopií fronty, všechny kombinace filtrů/rozsahů, soukromá
autentizace, opožděné odpovědi, navigace, výběr výskytů, endpointy detailů,
ruční cursor/retry/úklid, převzaté regresní testy parsování knihovny/profilů
/nahraných odkazů. Syntaxe všech 32 QML souborů a český překlad prošly.
SDK build zde nelze dokončit: docker.sock permission denied, následně SDK
zkouší nedostupný VirtualBox. Pokus byl ukončen; oprávnění se neměnila.
Michal následně sestavil a otestoval celý blok v 69 a potvrdil jeho funkčnost.

## Sestavení 0.1.0-67 – katalogové hledání videí

Nabídka hledání přidává pátý typ Videa. API používá filtr videos stejně
jako desktop a limit 20. Výsledky jsou přehratelné audio položky s typem
video, obalem a odkazy na interprety. Neplatné ID a nedostupné položky
se vyřadí. Přehrává se zvuk videa, nepřidává se obrazový přehrávač.

Výsledky mají stejné TrackActions jako skladby v hledání, včetně Informací,
přidání do playlistu, fronty a mixu. Lze je jednotlivě označovat i Vybrat vše.
Výběr je dostupný jen pro odpovídající dokončený typ výsledků; změna
filtru či nové hledání jej ruší. Alba a interpreti nadále otevírají detail.

Michal ověřil nabídku 66. Vzor ValueButton/ContextMenu se zvětšujícím
hostitelem a bezpečným viewportem je zapsán v AGENTS.md. Ostatní výběrové
stránky sjednotíme při závěrečné kontrole. Stav 66 pro commit je uchován
v dist/verified-search-menu-66.patch. Michal potvrdil sestavení 67 jako funkční na Jolle.
Hledat vše a další typy/scopes zůstávají součástí následujících bloků.

## Sestavení 0.1.0-66 – nativní rozbalení typu hledání mimo výřez

Michal ověřil 65, ale požádal o nativní nabídku bez přechodu na jinou stránku.
Hledání proto používá ValueButton a ContextMenu, které se rozbalí pod
ovládacím prvkem. Hostitel roste o výšku nabídky, takže se menu nekotví
nad volbu jako původní ComboBox. Zůstáváme u veřejných prvků Silicy,
bez úprav jejich soukromého controlleru. Text dotazu i logika filtrů zůstávají.

Viewport výsledků má bezpečné okraje z Screen.topCutout podle orientace;
clip omezuje kreslení na bezpečnou oblast. Otevření zavře klávesnici a vrátí
hlavičku na začátek seznamu. Při menší ploše lze nabídku posouvat spolu
s obsahem. Podobný výpočet horního odstupu je v FelisTTRSS/WebBrowser.qml.

Cílený Qt test ověřuje skutečné vazby okrajů a výšky hostitele pro všechny
čtyři orientace. Test nenahrazuje vykreslení nativní Silicy na JP2026.
Michal potvrdil sestavení 66 jako funkční a přehlednější na JP2026.
Ověřený vzor je zaznamenán také v AGENTS.md; starší výběrové stránky
se budou sjednocovat až při závěrečné kontrole UI.

## Sestavení 0.1.0-65 – volba typu hledání mimo výřez displeje

Michal ověřil funkce hledání 64, ale první položka Skladby v rozbalovacím
ComboBoxu zasahovala pod výřez JP2026. Typ se nyní vybírá přes tlačítko
Hledat: … ▾ na samostatné stránce SectionChoicePage, stejně jako sekce
interpreta. Stránka má běžnou hlavičku a posuvný seznam čtyř voleb.
Playlisty zůstávají bez přihlášení neaktivní, ostatní výběry sekcí a řazení
se nemění. Změna typu nezahajuje nový dotaz a zachovává text hledání.
Původní výsledky zůstávají označeny svým skutečným typem až do dalšího hledání.
Rozložení opravy 65 čeká na ověření na Jolle.

## Sestavení 0.1.0-64 – hledání alb a interpretů

Pokračuje původní plán po ověřených blocích 62 a 63. Hledání má nyní
čtyři typy: Skladby, Playlisty, Alba a Interpreti. Nové typy používají
katalogové API filtry albums/artists, limit 20, stejný význam jako desktopové
search(mode, scope=catalog). Řádky se normalizují do existujících typů
album/artist a validují se jejich browse ID. Klepnutí otevře ContentPage.

Kolekce mají samostatný model a nezobrazují výběr skladeb ani TrackActions.
Výsledky mají vlastní označení typu, dotaz a zvolený filtr nejsou zaměněny
za typ právě zobrazených výsledků. Nový požadavek invaliduje starý; pozdní
výsledek nesmí přepsat aktuální typ. Přihlášení/odhlášení čistí i nový model.

Skladby a Playlisty zachovávají dosavadní chování. Hledání videí, profilů,
podcastů/epizod a rozsahy knihovna/Nahrané jsou další bloky, nejsou tímto
sestavením označeny jako hotové. Sestavení 64 čeká na ověření na Jolle.

## Sestavení 0.1.0-63 – řazení sekcí interpreta a návrat k původnímu plánu

Pokračujeme plným dohodnutým plánem DESKTOP_PARITY.md. Zúžení rozsahu RC
nebylo s Michalem domluveno a bylo odstraněno. Rozpracovaný stav MPRIS 62
je uchován v dist/checkpoint-mpris-62.patch a je také součástí 63.
Michal výslovně potvrdil funkčnost obou bloků 62 i 63 na Jolle.

Skladby interpreta (veřejné i knihovní) mají Výchozí YTM, A–Z a Z–A.
Alba a singly navíc Nejnovější a Nejstarší. Pořadí odpovídá desktopovým
setArtistOrder/_artist_sorted_items: Unicode casefold názvu a podtitulu,
stabilní shody, při řazení rokem neznámé datum vždy na konci. Volby
se pamatují podle sekce, knihovní/veřejné skladby sdílejí volbu skladeb.

Řazení je místní po dokončení načítání. Duplicity skladeb zůstávají
samostatnými výskyty, původní pořadí se obnoví bez dalšího čtení. Přepnutí
sekce nadále používá stávající SFOS načítání, volba řazení se zachová.
Změna ruší výběr skladeb a vrací seznam na začátek; frontu nepřerovnává.

Na Jolle ověřit skladby včetně knihovní sekce a alba/singly, návrat na
Výchozí YTM a zachování volby mezi sekcemi; roky bez hodnoty mají být
poslední. Michal potvrdil řazení sestavení 63 na Jolle.

## Sestavení 0.1.0-62 – systémové ovládání MPRIS

Navazuje na Michalem ověřené sestavení 61. Používá nativní Amber.Mpris
1.0 ze SFOS SDK a přidává RPM závislost amber-qml-plugin-mpris.
Existující oprávnění Audio pokrývá systémové ovládání médií; další
oprávnění pro práci s Bluetooth hardwarem se nepřidává.

SystemPlayer je navázán na jediný Backend. Publikuje název, interpreta,
album, obal, délku a stav, obsluhuje Play/Pause/PlayPause/Stop/Next/Previous
a Seek/SetPosition. Play a Pause jsou idempotentní. Pause při přípravě
nebo čekání zastaví požadavek, aby se hudba sama později nerozběhla.
Jednotlivé výskyty dostávají různé D-Bus object paths, zastaralý SetPosition
se ignoruje. Amber používá milisekundy a převod MPRIS jednotek zajišťuje
modul. Lokální seek oznamuje stejný signál jako systémový.

Tento blok nepřidává dálkové ovládání hlasitosti, shuffle/repeat, Raise
ani Quit. Vylepšení coveru zůstává samostatným úkolem. Lokální test používá
skutečný QQmlEngine s náhradou Amber transportu; není to test skutečné
D-Bus komunikace, Sailjailu, zamčené obrazovky ani sluchátek.

Test na JP2026: spustit skladbu, zamknout displej, ověřit název/interpreta,
obal a Play/Pause/Next/Previous; změnit skladbu v aplikaci a ověřit aktualizaci.
Ověřit pauzu a pokračování při minimalizaci i tlačítky Bluetooth sluchátek.
Stop a prázdná fronta nesmějí zobrazovat aktivní přehrávání. Při čekání na
skladbu zkusit Pause a ověřit, že se později samovolně nespustí. Běh ověřit
z běžného spouštěče se Sailjailem, nikoli jen mimo sandbox.

Referenční zdroje: desktop/felismusic_gui/mpris.py a tests/test_mpris.py;
SDK Amber/Mpris/plugins.qmltypes;
https://sailfishos.org/develop/docs/amber-qml-plugin-mpris/qml-amber-mpris-mprisplayer.html/
https://sailfishos.org/develop/docs/amber-qml-plugin-mpris/qml-amber-mpris-mprismetadata.html/
https://github.com/sailfishos/sailjail-permissions/blob/master/README.md
Michal potvrdil funkčnost MPRIS ze sestavení 62 při ověřování 63 na Jolle.

## Sestavení 0.1.0-61 – místní řazení Oblíbené hudby

Oblíbená hudba podporuje Výchozí YTM, A–Z a Z–A. Stejně jako desktopové
sortLiked se řazení zpřístupní až po úplném načtení a dále nevyžaduje
síťový požadavek. Python připraví stabilní pořadí výskytů podle casefold
názvu a podtitulu, QML zachovává původní snapshot pro návrat na YTM.
Nové načtení nejdříve zobrazuje serverové dávky; zvolený abecední režim
se použije až na kompletní výsledek. Při chybě zůstane dostupná načtená
část a řazení je zablokované. Změna ruší výběr, nikoli přehrávání.

Michal ověřil 60. Michal potvrdil sestavení 61 jako funkční na Jolle.

## Sestavení 0.1.0-60 – řazení seznamu playlistů

Playlisty mají volby Výchozí YTM, A–Z a Z–A v nabídce Řadit podle.
Výchozí pořadí zůstává serverové; abecední řazení je lokální s Unicode
casefold stejně jako desktop. Při shodných názvech SFOS ponechá pořadí
YTM, zatímco desktop používá ještě podtitulek. Změna řazení obnoví seznam.

Na rozdíl od desktopového dokončeného seznamu zachovává SFOS postupné
načítání: každá dávka přeskupí dosavadní položky, již načtené lze otevřít.
Nově vytvořené playlisty dosud nepotvrzené seznamem serveru zůstávají
nahoře, aby nezmizely při zpoždění YTM. Potvrzené smazané položky se
nevracejí. Obsah playlistů ani přehrávaná fronta se nemění.
Michal potvrdil sestavení 60 jako funkční na Jolle.

## Sestavení 0.1.0-59 – řazení knihovních skladeb, alb a interpretů

Michal ověřil rozcestník 58 na Jolle, včetně rezervy místa; grafika
zůstává jednoduchá. Stav byl uchován v dist/verified-navigation-58.patch.

První blok řazení přidává do pulldown menu knihovních Skladeb, Alb
a Interpretů volbu Nedávno přidané, A–Z a Z–A podle desktopového
libraryOrderValues/loadLibrarySection. Seznam je řazen YTM, parametry
se zachovávají i pro pokračování. Změna zruší výběr, vrátí seznam
na začátek a spustí nový požadavek; rozehraná fronta se nepřerovnává.
Řazení během načítání není dostupné. Playlisty, Oblíbená hudba a detail
interpreta zůstávají pro další bloky, mají jiné desktopové mechanismy.
Michal potvrdil sestavení 59 jako funkční na Jolle.

## Sestavení 0.1.0-58 – hlavní rozcestník a přímé přechody

Michal potvrdil sestavení 57 jako funkční na Jolle. Stav 57 byl před změnami
uložen do dist/verified-selection-remorse-57.patch pro samostatný commit.

Knihovna je nyní rozcestník v pořadí Fronta, Oblíbená hudba, Playlisty,
Skladby, Alba, Interpreti, Mixy pro vás, Profily, Podcasty, Nahrané,
Historie, Hledat. Budoucí tři sekce jsou viditelné a neaktivní. Frontu
lze otevřít i prázdnou. Řádky mají kompaktní výšku, stránka je posuvná.
Hlavní pulldown obsahuje pouze Účet a O aplikaci s úplným číslem buildu.

Přejít na nabízí stejné pořadí a návrat do Knihovny. Nová sekce nahradí
mezilehlé stránky nad kořenovou Knihovnou; existující sekce se znovu použije.
Ovládání je záměrně jiné než desktopový postranní panel. Nabídka přímého
přechodu je také ve formulářích playlistů a ve výběru sekce interpreta.
Automatické testy ověřují pořadí, dostupnost a omezení růstu zásobníku;
rozložení a přechody na skutečném telefonu čekají na ověření.

## Sestavení 0.1.0-57 – dostupný výběr všeho a rušení destruktivních akcí

Vybrat vše je přímo v nabídce seznamu nad Přejít na, i před zapnutím
výběrového režimu. Akce sama zapne výběr. Sestavení 56 Michal neuzavřel
jako funkční, položku v nabídce nenašel.

Pětisekundový RemorsePopup odkládá odebrání z fronty, vyprázdnění fronty,
smazání playlistu, odebrání skladby/alba/playlistu z knihovny, zrušení
odběru interpreta, vymazání hodnocení i odhlášení. Opuštění stránky
odpočet ruší. Při změně zdrojové fronty se odložené odebrání neprovede,
aby nezasáhlo jiný výskyt. Původní odpočet odebrání skladeb z playlistu
zůstává. Kontrola nejistého výsledku smazání je pouze čtení a nečeká.
Jde o mobilní ochranu navíc oproti desktopu. Čeká na ověření na Jolle.

## Sestavení 0.1.0-56 – vybrat vše

Režim výběru má v horní nabídce akci Vybrat vše oddělenou mezerou
od akcí pro frontu. Funguje ve všech seznamech s multivýběrem, zachovává
jednotlivé výskyty a pořadí a přeskakuje nepřehratelné řádky. U mixů
a fronty označí právě načtené skladby. Změna struktury seznamu výběr
nadále ruší. U konečných kolekcí je nutné dokončit načítání.

Sestavení 55 Michal ověřil na Jolle a zapsal commitem 7a1770d.
Sestavení 56 zatím čeká na test na telefonu.

## Sestavení 0.1.0-55 – výběr v mixech a frontě

Výběr lze zapnout v načteném náhledu dynamického mixu i přímo ve frontě.
Horní nabídka dovoluje označené výskyty uložit do playlistu nebo vložit
do fronty. Výběr fronty respektuje zobrazené pořadí včetně shuffle.

Při změně struktury seznamu se výběr zruší podle pravidel desktopu.
Změna hodnocení jej zachová. Během výběru ve frontě se pozastaví
automatické posouvání na právě hrající skladbu. Vložení do stávající
fronty používá dosavadní pravidla ruční úpravy, včetně odpojení jejího
průběžně načítaného zdroje.

## Sestavení 0.1.0-54 – dostupnost nabídky výběru v hledání

Stav filtru hledání patří stránce. Nabídka výběru a její dostupnost
tak používají stav dostupný i mimo komponentu hlavičky seznamu.

Michal ověřil výběr ve výsledcích hledání na Jolle.

## Sestavení 0.1.0-53 – výběr ve výsledcích hledání

Výsledky hledání skladeb podporují výběr více výskytů a společné uložení
do playlistu nebo vložení do fronty v pořadí výsledků. Nové hledání,
přepnutí typu hledání nebo odhlášení výběr zruší.

## Sestavení 0.1.0-52 – výběr v knihovně, oblíbených a historii

Knihovní Skladby, Oblíbená hudba a Historie podporují výběr více výskytů
a společné uložení do playlistu nebo vložení do fronty. Akce jsou v horní
nabídce. Obnovení seznamu, změna kategorie nebo odhlášení výběr zruší.

Michal ověřil výběr a hromadné akce na Jolle.

## Sestavení 0.1.0-51 – výběr skladeb interpreta

Výběr více skladeb je dostupný i v sekcích skladeb interpreta, včetně
sekce V knihovně. Po dokončení načítání lze označené výskyty uložit
do playlistu nebo vložit do fronty v pořadí seznamu. Změna sekce výběr zruší.

Michal ověřil výběr a hromadné akce interpreta na Jolle.

## Sestavení 0.1.0-50 – výběr skladeb z alba

Na kompletně načteném albu přibyla možnost Vybrat skladby. Označené
výskyty lze z horní nabídky vložit do fronty nebo uložit do playlistu
v pořadí alba. Změna obsahu, obnovení nebo odhlášení výběr zruší.

Michal ověřil výběr a hromadné akce alba na Jolle.

## Sestavení 0.1.0-49 – společná nabídka akcí výběru

Uložení vybraných skladeb do playlistu se přesunulo do horní nabídky
k vložení do fronty a odebrání. Mezi akcemi jsou rozestupy. Spodní lišta
obsahuje počet označených a tlačítko Zrušit výběr.

Michal ověřil sjednocenou nabídku na Jolle.

## Sestavení 0.1.0-48 – odebrání vybraných skladeb z playlistu

Ve vlastním playlistu lze odebrat více vybraných výskytů jedním zápisem.
Odpočet lze zrušit. Aplikace před zápisem ověří vlastnictví a ID všech
dosud přítomných výskytů. Po potvrzení odebrání zachová přehrávanou frontu
jako samostatnou kopii. Při nejistém výsledku nabídne obnovení playlistu.

Michal ověřil hromadné odebrání na Jolle.

## Sestavení 0.1.0-47 – rozestup v nabídce výběru

Mezi vložením vybraných skladeb jako dalších a vložením na konec fronty
přibyl rozestup.

Michal ověřil rozestup na Jolle.

## Sestavení 0.1.0-46 – vybrané skladby do fronty

V režimu výběru lze označené skladby z horní nabídky vložit za právě hrající
skladbu nebo na konec fronty. Skupina zachová pořadí zdrojového playlistu.
V běžné nabídce playlistu přibyla mezera mezi výběrem skladeb a uložením
celého playlistu.

Michal ověřil vložení do fronty na Jolle.

## Sestavení 0.1.0-45 – výběr více skladeb v playlistu

V horní nabídce kompletně načteného konečného playlistu lze zapnout
výběr skladeb. Klepnutí přepíná jednotlivé výskyty. Spodní lišta ukazuje
počet vybraných a otevře formulář pro uložení v pořadí playlistu.

Michal ověřil výběr a uložení na Jolle.

## Sestavení 0.1.0-44 – uložení celé kolekce do playlistu

Horní nabídka načteného alba nebo konečného playlistu nabízí uložení do
existujícího či nového playlistu v pořadí zdroje. Výchozí režim vynechá
duplicity. V existujícím playlistu je lze povolit. Ověření kontroluje
počet výskytů každé přidávané skladby a lze ho zopakovat bez zápisu.

Michal ověřil uložení kolekce na Jolle.

## Sestavení 0.1.0-43 – smazání playlistu

V horní nabídce vlastního playlistu přibyla volba Smazat playlist a
samostatné potvrzení s názvem. Před zápisem se ověří název a vlastnictví.
Nejednoznačný výsledek lze ověřit čtením. Po potvrzeném smazání se detail
zavře a položka zmizí z knihovny i výsledků hledání.

Michal ověřil smazání na Jolle.

## Sestavení 0.1.0-42 – změna pořadí playlistu

V nabídce skladby ve vlastním playlistu lze posunout konkrétní výskyt o
jednu pozici. Před zápisem aplikace znovu ověří vlastnictví a sousední
výskyty. Potvrzené pořadí se použije i při zpožděné odpovědi na obnovení.
Rozehraná fronta zůstává samostatnou kopií.

Michal ověřil přesuny v playlistu na Jolle.

## Sestavení 0.1.0-41 – odebrání skladby z playlistu

Nabídka skladby ve vlastním playlistu umožňuje odebrat konkrétní výskyt.
Před zápisem lze akci zrušit v odpočtu Sailfish. Aplikace ověří vlastnictví
i identitu položky. Potvrzené odebrání se promítne do detailu i při zpožděném
obnovení. Rozehraná fronta na SFOS zůstává samostatnou kopií.

Michal ověřil odebrání na Jolle.

## Sestavení 0.1.0-40 – úprava údajů playlistu

Horní nabídka vlastního playlistu umožňuje změnit název, popis a
viditelnost. Formulář se předvyplní z detailu, před zápisem se ověří
vlastnictví. Potvrzený název se promítne do detailu i knihovny.

Michal ověřil úpravu na Jolle.

## Sestavení 0.1.0-39 – otevření nového playlistu

Po vytvoření playlistu ze skladby se otevře jeho detail. Tlačítko Zpět
vede na původní stránku se skladbou. Pokud služba skladbu ještě nezobrazuje,
lze obsah znovu načíst volbou Obnovit v detailu.

Michal ověřil přechod na Jolle.

## Sestavení 0.1.0-38 – nový playlist se skladbou

Z nabídky skladby lze založit playlist přímo s vybranou skladbou. Vytvoření
proběhne jedním zápisem a obsah lze znovu ověřit samostatným čtením.
V nabídce skladby přibyla mezera před otevřením alba.

Michal ověřil vytvoření playlistu se skladbou na Jolle.

## Sestavení 0.1.0-37 – skladba do vlastního playlistu

Nabídka skladby otevře výběr existujícího vlastního playlistu. Před zápisem
se znovu ověří vlastnictví. Druhý výskyt se přidá po zapnutí duplicit.
Po potvrzení zápisu lze při zpoždění zopakovat ověření obsahu.

Michal ověřil přidání na Jolle.

## Sestavení 0.1.0-36 – nový prázdný playlist

Knihovna → Playlisty nabízí vytvoření prázdného playlistu a výběr
viditelnosti. Potvrzený playlist je vidět hned po získání jeho ID a v přehledu
vydrží, i když ho YouTube Music zařadí se zpožděním. Nepotvrzený výsledek
zamkne odeslání v aktuálním formuláři a obnoví seznam ke kontrole.
Mezi přesunem dolů a odebráním z fronty přibyla mezera.

Michal ověřil vytvoření i volbu viditelnosti na Jolle.

## Sestavení 0.1.0-35 – odebírání z fronty

Nabídka skladby odebere konkrétní výskyt z fronty. Hrající či pozastavený
výskyt se označí a odebere po dohrání, přechodu na jinou skladbu nebo
zastavení. Při čekání na pokračování zůstává označený řádek ukazatelem,
od kterého přehrávač najde první další skladbu. Mezi přesuny nahoru a dolů
přibyla mezera.

Michal ověřil odebírání na Jolle.

## Sestavení 0.1.0-34 – přesuny ve frontě

V nabídce skladby ve frontě je přesun nahoru a dolů. Přesouvá se konkrétní
výskyt a přehrávač pokračuje na stejné pozici. Přednačtení sleduje nové
pořadí. Při zapnutém náhodném přehrávání se upravuje náhodná posloupnost.

Michal ověřil přesuny na Jolle.

## Sestavení 0.1.0-33 – odběry interpretů

Přihlášený uživatel může v horní nabídce detailu interpreta zapnout nebo
zrušit odběr. Zápis míří na kanál z hlavičky interpreta. Při zpožděné odezvě
se opakuje jen ověřovací čtení podle časování z desktopu. Čekání končí při
změně účtu nebo ukončení aplikace. Přehled Knihovna → Interpreti se obnoví.

Michal ověřil odběry na Jolle.

## Sestavení 0.1.0-32 – cizí playlisty v knihovně

Hledání má volbu Playlisty pro otevření cizího playlistu z katalogu. Horní
nabídka detailu používá výslovné ovládání z jeho hlavičky. Aplikace ověří
identitu, vlastnictví a stav před zápisem a stav po zápisu. Po změně se
obnoví přehled Knihovna → Playlisty.

Michal ověřil uložení cizího playlistu na Jolle.

## Sestavení 0.1.0-31 – alba v knihovně

Horní nabídka detailu alba nabízí přidání a odebrání alba pro přihlášený účet.
Stav vychází z ovládacího prvku v hlavičce alba. Před zápisem aplikace znovu
ověří cíl i stav a po zápisu ověří výsledek. Knihovna → Alba se při návratu
načte z YouTube Music. Album se může v přehledu dál zobrazovat kvůli uloženým
jednotlivým skladbám.

Michal potvrdil funkčnost na Jolle.

## Sestavení 0.1.0-30 – skladby v knihovně

Michal ověřil srdíčka ze sestavení 29 na telefonu. V Informacích o skladbě
přibylo přidání a odebrání z knihovny. Aplikace zjistí stav ze skladby ve watch
playlistu, případně z odpovídající skladby na albu. Před zápisem načte čerstvý
stav a použije příslušný feedback token. Po zápisu stav znovu ověří. Stránka
Knihovna → Skladby se při návratu aktualizuje, a to i po neověřeném zápisu.

Prošlo 229 offline testů a kontrola QML a českých překladů. Michal potvrdil
funkčnost na telefonu.


## Sestavení 0.1.0-29 – značka oblíbené skladby

V seznamech skladeb a ve frontě má kladně hodnocená skladba vedle názvu
malé srdíčko. Značka reaguje na potvrzené změny hodnocení během relace.
Ovládání hodnocení je na stránce Informace.


## Sestavení 0.1.0-28 – hodnocení skladby

Stránka Informace nabízí přihlášenému uživateli kladné a záporné hodnocení
a jeho zrušení. Zápis běží na pozadí s uloženou relací. Výsledek se přiřadí
podle ID skladby a čísla požadavku. Zobrazení se aktualizuje po úspěšné odpovědi
a Oblíbená hudba se obnoví při nejbližším zobrazení. Při chybě zůstává zobrazené
předchozí hodnocení. U skladeb s chybějícím hodnocením se zobrazí stav
Nezjištěno, dokud aplikace nedostane hodnocení ze seznamu nebo z vlastního zápisu.

Prošlo 226 offline testů a kontrola QML a českých překladů.
Michal ověřil hodnocení na telefonu.


## Sestavení 0.1.0-27 – akce alba a playlistu

Michal schválil pokračování po automatickém ověření chybové větve 26.
Detail alba a konečného playlistu nabízí po úspěšném načtení čtyři akce v horním
menu. Náhodně používá místní kopii kolekce s původními indexy a zachová opakované
výskyty. Mix předává `RDAMPL` zdroj sestavený z playlist ID, u alba získaného
z `audioPlaylistId`. Neúspěšný požadavek ponechá stávající frontu.

Vložení kolekce přeskočí nedostupné skladby a přidá zbytek v původním pořadí
jako jeden blok. Běžící audio a režimy přehrávání pokračují, prázdná fronta
se připraví na ruční spuštění. Fronta používá dosavadní pravidla pro ruční úpravy,
včetně odpojení průběžně načítaného zdroje při vložení.

Prošlo 223 offline testů a kontrola syntaxe upravených QML souborů.
Michal ověřil akce alba a playlistu na telefonu.


## Sestavení 0.1.0-26: automatické pokračování mixu, ruční zásah jen po chybě

Michal přijal Historii a Mixy pro vás z 25 jako funkční. Schválil odstranění
rušivého tlačítka běžného dočítání a žádnou náhradu v pulldownu. Historii včetně
současného get_history ponecháváme beze změny.

PlaylistPage má pouze informaci o automatickém pokračování. QueuePage ukáže
Zkusit načíst další skladby až po problému. U generovaného mixu se zachová živý
API reader a poslední platný continuation cursor; ruční retry tedy neopakuje
úvodní get_watch_playlist a nenahrazuje frontu. WatchPages nastavuje request
phase před každým pokusem. Stejně jako Desktop se za retryable považuje selhání
ve fázi request, nikoli rozbitý parser/odpověď nebo opakovaný token. Tyto trvalé
chyby dál ponechávají prefix a odkazují na Obnovit.

Dynamický generátor po retryable chybě vydá bezpečný error event a pozastaví se
na controllerovém request_more. Backend podrží vazbu, označí dostupné retry a
zastaví nové automatické pokusy do ručního zopakování. Úspěch připojí pouze
novou dávku, vymaže hlášku a obnoví původní automatické pokračování. Čekající
poslech může pokračovat; pokud uživatel stiskl Stop, doplnění neobnoví audio.
Zrušení, změna fronty, odhlášení a shutdown dál ukončí starý reader.

Stejná podmíněná frontová akce při problému skladbového rádia vynuluje jeho
refill retry deadline a použije existující maybeRefill, bez nové fronty. Jeho
původní 30s automatické opakování zůstává. Čekání bez právě běžícího požadavku
po chybě nepředstírá aktivní síťový busy spinner.

Ověření: 219 offline testů včetně skutečného watch parseru, timeout/retry se
stejným tokenem, odmítnutí parse/token chyby, pozastavení readeru po chybě,
QML ručního retry, ochrany po Stop a skladbového rádia. Syntaxe změněných QML,
instalační seznam Python modulů a české hlášky ověřeny. SDK a telefonní test 26
zůstávají na Michalovi. RPM Release 26; další plánovaný blok jsou akce kolekcí.


## Sestavení 0.1.0-25: Historie a Mixy pro vás

Po Michalově přijetí 24 a porovnání s desktopem schválen další krok: doplnit
hlavní destinace Historie a Mixy pro vás. Finální přeuspořádání hlavní stránky a
pulldownu zůstává odložené až po vyzkoušení funkčního celku.

CatalogPage přidává osobní kategorie history/mixes a sdílenou navigaci se
samostatnými objectName. Historie čte get_history a normalizuje skladby bez
odstranění opakovaných poslechových výskytů. Personalizované mixy přebírají
Desktop loadMixes: get_home(limit=20), ID RDTMAK, dedup ID, žádné hledání podle
lokalizovaného názvu sekce. Karty mají obal a otevřou existující PlaylistPage.
Oba osobní zdroje vyžadují přihlášení, podporují Obnovit a oddělují prázdný stav
od chyby. Skladby Historie i obsahu mixu mají stávající TrackActions.

Z Desktop paging.py převzat WatchPages s přesnými next/Radio continuation
parametry, prvním get_watch_playlist(limit=0) na kopii klienta a shuffle=False.
RD identifikátory včetně VLRD používají generovaný watch stream; běžné playlisty
pokračují původními PlaylistPages. Zachovává se serverové pořadí a výskyty,
opakovaný token či porušená odpověď vyvolá bezpečnou chybu. Po nejvýše třech
úvodních blocích bez přehratelného preview a s pokračováním se čtení ukončí
chybou, jako v desktopovém úvodním hledání.

Controller drží autentizovaný stream/cursor po první části a další blok čte
pouze na request_more. Čekající pracovní vlákno kontroluje zrušení; nepřipnutý
starý stream se při novém požadavku probudí a ukončí, připnutý stream hrající
fronty pokračuje nezávisle na aktuálním prohlížení. Fronta požádá o pokračování
při nejvýše pěti zbývajících hratelných skladbách; lze jej vyžádat i tlačítkem
Načíst další skladby v detailu. UI odděluje dostupné pokračování od právě
probíhajícího HTTP načítání, nevydává idle dynamický preview za trvale busy.
Stop zamezí pozdnímu autoplay i novým automatickým požadavkům. Další stránka
se připne ke správné frontě bez restartu audia. Opuštěný dříve připnutý stream
s již neexistujícím aktuálním playlistovým pohledem se při změně fronty ruší.

Odchylka vůči Desktop dynamic mix: chyba pokračování zatím nepoužívá jeho
30sekundové automatické retry; ponechá prefix a zobrazí pokyn k Obnovit.
Předchozí skladbové rádio má svůj původní retry a nedotčenou normalizaci.
Cover Play/Pause nyní respektuje také čekání na pokračování seznamu.

Ověření: 212 offline testů včetně přibalených watch parserů, klasifikace zdrojů,
History/home normalizace, čekání a zrušení streamů, osobní autentizace,
navigace a skutečných QML funkcí pro on-demand doplňování a Stop. Syntaxe
změněných QML a české pokrytí hlášek prošly. SDK build ani nové osobní stránky
na telefonu v tomto prostředí neověřeny. RPM Release 25; scénáře jsou v README.


## Sestavení 0.1.0-24: postupné načítání seznamů podle desktopu

Michal potvrdil funkčnost buildu 23. Požádal o chování desktopu: první část
seznamu ukázat hned, už načtené skladby umožnit přehrát a viditelně dočítat zbytek.

Nový `python/felismusic/paging.py` přebírá PlaylistPages, LibrarySongPages a
LibraryArtistSongPages z desktopu. Používá parsery přibaleného ytmusicapi 1.12.3,
první dotaz s limit=0 na mělké kopii klienta a přesné pokračovací tokeny.
Kopie nepřepisuje sdílený klient/session. LibraryCollectionPages obdobně obsluhuje
přehled playlistů/alb/interpreta. Opakované tokeny jsou chyba, prázdná mezistránka
s tokenem není konec. Zrušení se kontroluje před další stránkou i při HTTP dotazu.

Controller odesílá jednotlivé dávky se stavem `more`. Každý browse požadavek má
samostatný rušitelný token; právě přehrávaný neúplný zdroj se připne a přežije
nový browse ve stejné kategorii. Nepřipnuté starší požadavky se ruší. Ukončená
vlákna uklízejí tokeny, logout/shutdown potlačuje i pozdní připnuté výsledky.

Backend připojí zbytek zdroje k vytvořené frontě. Zachová pořadí i duplicity,
metadata, nedostupné řádky, index aktuální skladby a shuffle historii. Dávky se
připojují bez restartu audia a bez přestavění dosavadních řádků fronty. Po dohrání
prefixu lze čekat na další hratelný řádek; Stop toto čekání zruší. Repeat-all
neobalí neúplný prefix; repeat-one zachovává dosavadní chování. Nová fronta, mix
nebo ruční přidání skladby odpojí předchozí zdroj. Načítání osobních seznamů
nezapisuje nic do YTM. Při chybě pokračování zůstává prefix a výslovná hláška,
Obnovit opakuje načítání od začátku.

CatalogPage/ContentPage mají dávkové doplňování vlastních modelů. Odejití ze
zdrojové stránky při zahájení přehrávání nepřeruší připnutou frontu. Signály
stránek se párují podle request ID i při souběžném prohlížení jiného seznamu.
PlaylistPage/LibraryPage doplňují globální modely. Nativní UI ukazuje počet
načtených položek, dočítání a možnost přehrát už načtenou část. Překlady doplněny.
Album detail je jeden API dotaz; vydání alba/singly interpreta zatím zachovávají
původní úplné čtení. Mix/radio a audio prefetch se nemění.

Ověření: 190 offline testů včetně skutečných přibalených parserů a QML JS;
syntaxe změněných QML a pokrytí českými překlady. Michal následně potvrdil
postupné načítání ve 24 jako funkční na telefonu a výrazně příjemnější při
používání. Nejde o samostatné potvrzení každého okrajového scénáře. SDK nebyl
spouštěn v tomto prostředí. RPM Release 24; telefonní scénáře jsou v README.

Po referenčním průchodu desktopu vzniklo `DESKTOP_PARITY.md`: srovnání aktuální
SFOS 24 a desktopové 1.0.1 podle zapojeného kódu, včetně částečných shod a
chybějících funkcí. Jde o dokumentační krok bez dalšího buildu.


## Sestavení 0.1.0-23: knihovní Skladby a Oblíbená hudba

Michal schválil další funkční krok. Součástí tohoto buildu je předem připravené
odstranění přímého Hledat ze společného pulldownu; Hledat je pouze v Přejít na… .
Kvůli samotnému odstranění položky nebylo děláno zvláštní RPM.

Hlavní Knihovna doplňuje Skladby mezi Playlisty a Alba. Přejít na… doplňuje
Oblíbenou hudbu mezi Knihovnu a Frontu. Oba seznamy obsluhuje rozšířený
CatalogPage s vlastním modelem a snapshotem pro přehrání od vybraného řádku.
Skladby čte get_library_songs(limit=None), Oblíbená hudba get_liked_songs(limit=None)
a její tracks (API je autentizovaný playlist LM). Nejde o záměnu těchto dvou
zdrojů. Celé načítání přes session zachovává rušení před dalšími HTTP dotazy.
Není zaveden limit 25/100; pořadí, duplicity, chybějící metadata a nedostupné
řádky se zachovávají stejně jako u playlistu. Chybějící likeStatus v oblíbeném
seznamu se odvozuje jako LIKE z jeho členství, bez zápisu do služby nebo úpravy
původního API objektu. Hodnocení stále není editovatelné.

Krátké klepnutí vytvoří novou frontu od vybrané položky a otevře ji; režimy se
resetují podle dohody. Podržení má společné TrackActions (Jako další, Na konec,
album/interpret podle dostupných ID, Informace, Mix). Covery a navigace se
přenášejí přes stejnou normalizaci. Obnovit načte seznam znovu, prázdné zdroje
mají vlastní stav, chyba není vydávána za úspěšný prázdný seznam. Načtení ani
přepnutí nezmění hrající queue a uložené lokální modely jiných browse stránek.

Oblíbená hudba má hlavní route/tag liked, aby šel opakovaný návrat na existující
stránku bez růstu stacku a se zachováním scrollu. Osobní seznamy vyžadují ready
ověřený účet, nikdy se nenahrazují anonymní odpovědí. Fronta/vlastní data se
nenačítají ani nemažou pouhým vstupem do osobního seznamu. Historie a Mixy pro vás
zůstávají dalším krokem; nejsou přidány nefunkční odkazy ani zápisové operace.

Release 23. Upraveny browsing.py/controller.py, CatalogPage/MainPage/
NavigationPage, ApplicationWindow route, již připravený BrowseMenu, spec a
překlady. Prošlo 166 testů, syntaxe všech QML a pokrytí českých textů.
Nové testy: přesné osobní endpointy s limit=None, zachování duplicit a metadat,
prázdný seznam, LIKE bez mutace raw dat, chybový stav bez anonymní náhrady,
pozdní knihovní odpověď po volbě oblíbených, autorizace a opakovaná navigace
se zachováním stavu. SDK build a oba skutečné osobní seznamy na Jolle čekají.

## Potvrzení 0.1.0-22 a drobnost připravená pro další funkční build

Michal potvrdil ostatní změny 22 jako v pořádku, ale nechce dvojí Hledat:
jednou přímo v pulldownu a jednou v Přejít na…. Má zůstat pouze v Přejít na… .
Výslovně nechce kvůli tomu samostatný build, oprava se přibalí k další funkci.

Z BrowseMenu odstraněn přímý vstup Hledat. Ve zdrojích tak společné pořadí
shora tvoří verze, Účet, případné akce stránky a Přejít na… jako první odspodu.
NavigationPage nadále obsahuje Hledat, Knihovnu a Frontu. Syntaxe BrowseMenu
ověřena; Release zůstává 22 a nebylo vyžádáno sestavení. Změna zatím není
telefonicky ověřená; musí být zahrnutá a popsaná v příštím funkčním buildu.
Další navržený krok podle dosavadního plánu: knihovní Skladby a Oblíbená hudba,
poté Historie a Mixy pro vás. Nové funkce v tomto kroku neimplementovány.

## Sestavení 0.1.0-22: pořadí pulldownu a společný Účet

Michal upřesnil navigační návrh: Přejít na… má být nejbližší položka odspodu,
nad ním Hledat. Samostatná Fronta v pulldownu je zbytečná, protože je v Přejít na.
Přihlášení a odhlášení chce pod jediným Účtem nahoře pod verzí. Nejde o telefonní
potvrzení celé 21; je to navazující úprava rozložení.

BrowseMenu nyní definuje celé pořadí shora: verze, Účet, případné akce stránky
(Vyprázdnit frontu / Obnovit), Hledat, Přejít na…. Stránkové akce jsou předávané
přes showRefresh/refreshEnabled/refreshRequested a showClearQueue, aby nemohly
připojením dalších menu children odsunout Přejít na z poslední pozice.
Fronta zůstává v rozcestníku a v dolní liště. Verze i Účet jsou jednotně dostupné
na browse stránkách. Přejít na zůstává nejbližší výběr i při Obnovit/vyprázdnění.

Nová AccountPage ukazuje stav/jméno účtu, kontrolu a případnou chybu. Nepřihlášený
má tlačítko Přihlásit se do dosavadního vlastního WebView; přihlášený Odhlásit se
a zavřít do stejné dříve ověřené logout operace. Návrat z úspěšného přihlášení
je na nativní stránku Účet. Samotné otevření Účtu nic neodhlašuje a nepřerušuje
hudbu. Account má vlastní route/tag a stejně jako hlavní sekce používá již
existující stránku. Rozcestník ho nezobrazuje jako hlavní obsahovou sekci.

Release 22. Upraveny BrowseMenu, MainPage, stránkové konfigurace menu, App route,
nová AccountPage, .pro, spec a překlady. test_navigation přidává otevření a
opakované použití Účtu bez zásahu do fronty. Syntaxe všech QML a pokrytí českých
textů ověřeny. Finální sada má 158 testů. SDK build, pořadí pohybem pulldownu
a přihlášení/odhlášení přes novou stránku ještě čekají na Jollu.

## Sestavení 0.1.0-21: jednotné vstupy do hlavních sekcí

Michal schválil další krok sjednocení mobilní navigace podle zaznamenaného návrhu.
Tento build implementuje navigační základ, nepředstírá chybějící obsah:
NavigationPage nabízí Hledat, Knihovnu a Frontu. Oblíbená hudba, Historie a Mixy
pro vás přibudou až s reálným napojením. Knihovna zůstává první stránkou.

BrowseMenu je společný pulldown s Přejít na…, Hledat a Fronta ve stejném pořadí.
Používají jej hlavní knihovna, seznam playlistů, playlist, hledání, přehledy
alb/interpreta, obsah alba/interpreta, výběr interpreta, informace a fronta.
Vlastní akce stránek (Obnovit, Vyprázdnit frontu, přihlášení/odhlášení, verze)
zůstávají za společnými vstupy. Přímý vstup právě otevřené sekce je zakázán,
Fronta je dostupná při neprázdném seznamu i po Stop, hledání po ready a mimo
ověřování účtu. Krátký výběr sekce a přihlašovací WebView tento browse menu
nedostávají: nejde o běžné prohlížení hudby.

Backend pouze emituje navigateRequested; ApplicationWindow spravuje UI stack.
Main/Search/Queue/Navigation mají jednoznačné objectName. Přejít na už otevřenou
hlavní sekci provede pop na tutéž instanci, zachová její obsah/pozici a odstraní
stránky nad ní. Opakovaný vstup do aktuální sekce nic nepřidává. Nový cíl z
NavigationPage nahrazuje navigační rozcestník, aby při zpětném gestu nepřekážel;
nový cíl přímo z browse menu se běžně přidá nad zdrojovou stránku. Dolní lišta
používá stejný centrální vstup do Fronty a nevytváří kopii při pouhém návratu.

Spuštění skladby a vytvoření mixu ze zdrojových seznamů ponechává dosavadní
push fronty: zpětné gesto má vrátit právě tento zdroj, i když dřívější fronta
existovala hlouběji ve stacku. Deduplikace se týká vstupů hlavní navigace a
mini lišty, nikoli odstranění zdrojové historie při každém novém přehrání.
Přehrávání, přednačítání, radio refill a API se tímto buildem nemění.

Release 21. Nové BrowseMenu.qml a NavigationPage.qml, upravené browse stránky,
PlaybackBar.qml, ApplicationWindow/Backend, .pro, spec a překlady. Prošlo 157
testů a syntaxe všech QML i kontrola českých textů. Nový test_navigation.py
spouští skutečnou navigate funkci s modelem stacku: návrat do stejné knihovny/
hledání včetně stavu, nahrazení rozcestníku novým cílem, zvýraznění zdroje,
opakované vstupy bez růstu stacku, zakázaný/neznámý cíl bez zásahu.
API find/pop/push/replace ověřeno v cílovém Silica PageStack. SDK build a
přehlednost/skutečné návraty na Jolle zatím čekají.

## Ověřená 0.1.0-20 a návrh jednotného mobilního ovládání

Michal potvrdil nový výběr sekce jako v pořádku a přehlednější; řešení přijímá,
přestože nahrazuje problematické inline menu jiným ovládáním. Verze 20 je tím
telefonicky ověřená v rozsahu tohoto výběru. Dále dodal desktopové screenshoty
navigace a knihovny a žádá nezapomenout na jednotné, intuitivní ovládání se stejným
funkčním rozsahem. Nechce kopii desktopového GUI. V tomto kroku jen plánujeme,
žádná nová implementace ani RPM build.

Následující rozložení je návrh k dalšímu vývoji; ne hotová/schválená změna celé
navigace. Dřívější dohoda o Knihovně jako první stránce zůstává platná.

| Desktopová oblast | Navržená podoba SFOS |
| --- | --- |
| Hledat, Knihovna, Oblíbená hudba, Historie, Mixy pro vás, Fronta | Společná navigační stránka Přejít na… dostupná konzistentně z prohlížení; Hledat a Fronta zůstanou rychle dostupné |
| Knihovna: Playlisty, Skladby, Alba, Interpreti, Profily, Podcasty, Nahrané | Viditelné položky knihovny, zaváděné po skutečném napojení funkcí; první stránkou nadále Knihovna |
| Řadit podle | Zřetelné tlačítko se samostatným výběrem, který respektuje výřez; stejný význam řazení napříč seznamy |
| Akce nad celým playlistem/albem/interpretem | Konzistentní pulldown: přehrát/náhodně/mix/celý seznam do fronty a příslušné změny knihovny či playlistu podle práv |
| Akce jednotlivé skladby nebo položky | Podržení, jednotný slovník a pořadí akcí; zobrazovat pouze podporované akce |
| Výstupy, Účet, Info | Společné pomocné vstupy; Výstupy až s podporou odpovídajících zařízení, účet a informace bez zabírání místa v obsahu |
| Přehrávání při prohlížení | Jednotná dolní lišta s přístupem k frontě, stejné ovládání a chování návratu |

Rozlišovat Mixy pro vás (osobní doporučené seznamy z hlavní navigace) a Spustit
mix (rádio podle zvoleného obsahu). Přenést také knihovní Skladby, Profily,
Podcasty a vlastní Nahrané, které na SFOS zatím chybí. Řazení, hodnocení,
členství v knihovně/odběry, vytváření/úpravy/smazání playlistů, hromadné operace,
editace fronty a kolektivní přehrání/mix zůstávají v seznamu parity s desktopem.
MPRIS/BT a Cast nejsou touto UI diskusí zrušené ani hotové.

Doporučený další postup: nejprve sjednotit vstupy do hlavních sekcí a jejich
názvy; následně připojovat chybějící obsah (knihovní Skladby, Oblíbená hudba,
Historie, Mixy pro vás), řazení a akce nad celými seznamy. Další sekce a zápisové
operace navazují podle priorit. Nezobrazovat nefunkční budoucí tlačítka.
Před konkrétní úpravou vysvětlit výsledné chování; mobilní navigaci ověřovat na
Jolle a zachovat přehled o tom, odkud uživatel přišel.

## Sestavení 0.1.0-20: výběr sekce mimo horní výřez

Michal potvrdil ostatní úpravy 0.1.0-19 jako v pořádku. Zjistil, že opětovné
otevření Sekce po volbě Skladby umístí inline nabídku směrem nahoru pod výřez
JP2026; doložil screenshot. Cílový Silica ComboBoxController předává krátkou
nabídku přímo ContextMenu, který ji zarovnává k vybrané položce. Samotný rámeček
ani přidaná šipka umístění nabídky neměnily.

ContentPage nyní používá běžné tlačítko Sekce: aktuální hodnota a samostatnou
SectionChoicePage. Nativní PageHeader má v cílovém SDK rezervu Screen.topCutout,
položky jsou v seznamu pod záhlavím, tedy bez přesahu inline menu nahoru.
Aktuální sekce je zvýrazněna. Výběr jiné sekce se vrátí a načte ji; stejná sekce
zbytečně nenačítá hotová data, zpětné gesto bez volby ponechá původní sekci.
Pokud se odchodem zrušilo dříve rozpracované načítání, návrat obnoví dosavadní
standardní načtení stránky. Přehrávání a práce s frontou beze změny.

Release 20. Změněny ContentPage.qml, nová SectionChoicePage.qml, .pro,
spec a české překlady. Prošla syntaxe obou stránek a kontrola překladů/instalace.
Na tuto malou UI změnu nebyly přidávány nové testy ani opakována celá sada 151.
Michal potvrdil instalovanou verzi 20 a nový výběr sekcí jako v pořádku
a přehlednější. Úspěšné sestavení vyplývá z instalovaného testu, výpis již
podle dohody neposílal.

## Sestavení 0.1.0-19: viditelné ovládání sekcí, reset režimů a verze

Michal potvrdil fungující sekci alb v 0.1.0-18. Požádal o zřetelně klikací
přepínač sekcí interpreta, mezeru mezi Otevřít album a Otevřít interpreta a
vypnutí shuffle/repeat při vytvoření nové fronty. Také zjistil verzi 0.1.0-10
v pulldownu, přestože instaluje 18. Nová dohoda: úspěšné RPM buildy již nemusí
posílat, hlásí jen chybu sestavení a výsledky testování.

ContentPage má kolem ComboBoxu rámeček a podbarvení a u Sekce šipku dolů;
je zachovaný původní nativní způsob otevírání a výběru. TrackActions přidává
prázdný prostor mezi obě navigační akce, pouze pokud jsou obě dostupné.
startQueue po platném výběru resetuje shuffleEnabled=false a repeatMode=0 před
sestavením pořadí. Nové playlist/album/interpret/hledání tedy nepřebírají režimy
předchozího poslechu. Mix je už vypínal. Přidávání do stávající fronty je zachová,
přidání do prázdné fronty je resetuje. Neplatný výběr dosavadní režimy nemění.
Ruční posun/přirozený přechod uvnitř existující fronty režimy zachovává.

Příčina verze doložená místními artefakty: Makefile měl již parametr 0.1.0-18,
ale strings -el harbour-felismusic našlo 0.1.0-10; main.o a binárka byly stále
z buildu 10. Pouhá změna DEFINES negarantovala inkrementální překlad main.cpp.
Verze nyní vzniká přes QMAKE_SUBSTITUTES v generované felismusic_version.h,
include v main.cpp vytváří skutečnou build závislost. Template je ve zdrojích,
generovaný header v .gitignore. RPM nadále posílá version-release automaticky.
Hostitelský regresní test qmake/make přeložil 18 a pak 19 beze změny main.cpp
a ověřil oba výstupy; nejde o simulaci porovnání textu. SDK build musí potvrdit
aktuální 0.1.0-19 i na telefonu.

Přiložený výpis telefonu neobsahoval Python traceback, chybu QML ani hlášené
selhání přehrávání. Obsahoval start sandboxu, hybris/Mali/Android knihovní varování
a GST_MESSAGE_STREAM_COLLECTION. Vzhledem k funkční aplikaci je nepovažujeme za
potvrzenou závadu aplikace; neposuzujeme tím obecně bezchybnost všech systémových
komponent ani bezpečnost sandboxu. Hlášky v tomto kroku nepotlačujeme.
Pro více interpretů navržen ověřený duet Lady Gaga/Bruno Mars – Die With A Smile;
přesné vystavení dvou ID závisí na konkrétní vybrané YTM položce.

Release 19. Změny ContentPage.qml, TrackActions.qml, Backend.qml, main.cpp,
.pro, src/felismusic_version.h.in, .gitignore, spec a dokumentace. Regresní testy
v test_build_version.py, test_new_queue_modes.py a doplněném test_enqueue.py.
Syntaxe QML prošla. Počet všech testů po finálním průchodu: 151.
SDK build, viditelnost sekce/mezer a nové číslo verze na Jolle ještě čekají.

## Sestavení 0.1.0-18: alba, interpreti a navigace ze skladby

Michal doložil build/instalaci 0.1.0-17, aplikaci otestoval. Rozdíl přednačítání
nedokáže jednoznačně poznat: jednou bez mezery, jindy čeká každá druhá skladba.
Výslovně chce téma uzavřít a sledovat v běžném používání. Přednačítání tím není
na telefonu potvrzené jako spolehlivě rychlejší. Schválil další krok: Alba a
Interpreti v knihovně a otevření jejich stránek z nabídky skladby.

Hlavní Knihovna má vedle Playlistů položky Alba a Interpreti. Nový CatalogPage
načítá celé get_library_albums/artists(limit=None) v ověřené osobní session.
Nový ContentPage má vlastní lokální model a snapshot pro přehrání od vybrané
skladby; album → interpret → jiné album tak nepřepíše obsah stránky pod ním.
Každá stránka má Frontu/Hledat/Obnovit, dolní přehrávací lištu, loading/error/empty
stav. Rozpracované načítání se při odchodu zruší a po návratu zkusí znovu;
hotový obsah a scroll zůstanou ve vlastní stránce. Stará destrukce nesmí zrušit
novější request jiného vnořeného detailu. Python i QML hlídají generace.

Album dědí do skladeb svůj cover, album ID/název a chybějící interprety.
Zachovává pořadí, duplicity i zakázané nedostupné řádky. Interpret nabízí sekce
Skladby/Alba/Singly, u MPLAUC navíc výchozí Z knihovny. Katalogové skladby se
načítají celé přes playlist pointer, alba/singly přes get_artist_albums(limit=None).
MPLA knihovní skladby používají přesný raw endpoint s continuacemi podle
Desktop LibraryArtistSongPages, bez tichého přesměrování na katalog po odstranění
MPLA. Zastaví se před dalším dotazem po cancel; opakovaný token či rozbitá shelf
je chyba. Deduplikují se seznamy alb/interpreta podle browseId, nikoli skladby.

TrackActions na všech skladbách doplňuje Otevřít album a Otevřít/Vybrat interpreta.
Více platných interpretů otevírá ArtistChoicePage, která po výběru nahradí sebe
detailem interpreta. Položky bez platného ID akci nezobrazují. albumId a
artistLinksJson se přenášejí od API přes snapshot do fronty, mixu i Informací;
JSON string zabraňuje vázání fronty na vnořený QML ListModel. Hosté se zachovají,
chybějící ID se nehádá podle cizího hlavního interpreta. Bez nového stahování
metadat pro pouhé otevření menu. Prohlížení nepřerušuje hudbu/přednačítání/radio.

Backend má nové catalog/content signály a dva oddělené request lane. Modely
jsou lokální ve stránkách; pyotherside chyba ukončí jejich busy přes error signal.
Osobní přehledy nepřecházejí na anonymní API. Katalogové detaily lze otevřít i
z anonymního hledání; _api nyní podporuje cancellation mezi HTTP požadavky.
Logout a nové přihlášení ruší i nové browse lane. Chyby posílají pouze request,
ne surové URL/credentials. Úpravy knihovny, odběry a kolektivní mix/náhodné
přehrávání nad interpretem/albem ještě nejsou přeneseny; akce skladby jsou stejné
jako na ostatních stránkách. Vlastní upload knihovna je samostatný budoucí krok.

Release 18. Nové browsing.py, CatalogPage.qml, ContentPage.qml a ArtistChoicePage.qml;
upraveny library.py/controller.py, Queue.js/Backend.qml, TrackActions.qml, hlavní
a tři dosavadní skladbové stránky, .pro, spec, překlady a UPSTREAM.md.
Prošlo 147 testů, syntaxe všech QML a pokrytí českých textů. Nové test_browsing.py
pokrývá skutečné přibalené parsery a continuation requesty včetně prázdné mezistránky,
opakovaného tokenu, duplicit a cancel. Controller/QML testy pokrývají izolaci
requestů, stale výsledky, logout, bezpečné chyby a zachování přehrávaného souboru.
Modely/test fronty ověřují album kontext, hosty a více interpretů a zachování
navigace po snapshotu. SDK build a skutečný telefonní průchod teprve čekají.

## Sestavení 0.1.0-17: přednačítání audia následující skladby

Michal uvedl, že doplňování v 0.1.0-16 funguje (bez samostatného rozpisu všech
síťových scénářů). Po vysvětlení rozdílu mezi přímým stahováním, přednačítáním
a metadatovým doplňováním mixu schválil další krok: přednačítání audia.

Po přijetí audio_ready QML syncPrefetch vybere následující dostupnou pozici
ve skutečném _playOrder a pošle videoId Pythonu. Přepočítá ji i po vložení
skladby, změně shuffle/repeat, vytvoření mixu se zachovaným audiem a doplnění
rádia. Při repeat-song, konci bez opakování nebo opakované jednopoložkové frontě
se nepotřebný prefetch zruší. Duplicitní ID na různých pozicích zůstávají
samostatné položky. Za běžící přípravy aktuálního audia sync nezasahuje do
handoffu; další cíl spočítá až po audio_ready. Pauza dokončení prefetch nebrání.

Controller má jediný standby slot _Prefetch (ID, cancel/done Event, výsledek).
Foregound i prefetch používají společnou _prepare_track se stejnými scoped
credentials, přímým resolverem a yt-dlp/Deno fallbackem. Žádná změna direct_audio
ani audio.prepare_audio. Hotový výsledek se při play převede do dosavadního
_files/QML vlastnictví; rozpracovaný cíl se převezme a asynchronní play worker
počká na tentýž download. Nevytváří druhé stahování stejného čekajícího cíle.
Při selhání prefetch běžná foreground příprava zkusí skladbu znovu. Chyba
spekulativního downloadu nepublikuje audio_error a neruší aktuální poslech.
Stejný cíl se po selhání na každé UI aktualizaci nestahuje znovu.

Změna cíle ruší původní standby soubor i práci; Stop, odhlášení, import účtu
a shutdown ruší prefetch. Zrušený claimed worker kontroluje play generaci a
odstraní pozdní výsledek. _start může pro play vždy vstoupit do cleanup větve,
i když před startem threadu přišel novější požadavek. Uzavřený controller
odmítá spuštění a uvolní převzatý job. Hotový prefetch není před převzetím
v _files, release proto nemůže omylem smazat standby soubor. Chrání se i úklid
při výjimce z credentials context manageru po dokončeném downloadu.
Audio_ready obsahuje prefetched boolean pro ověření, bez URL/credentials v logu.
Normální přechod nadále neruší souběžný metadatový refill rádia.

Release 17. Změněny controller.py, Backend.qml, spec a dokumentace; nové
tests/test_prefetch.py a tests/test_prefetch_qml.py, aktualizované JS harnessy
pro mix/refill/frontu zahrnují syncPrefetch. Prošlo 128 testů a syntaxe všech
QML. Regrese zahrnují hotový i běžící handoff bez druhého stažení, Stop při
čekání, změnu cíle, nezasažení hrajícího souboru, pozdní výsledek, tichou chybu
a foreground retry, Stop/logout/shutdown, scoped credentials a selhání jejich
úklidu. QML testy kontrolují další dostupnou pozici, shuffle, wrap fronty,
repeat-song/singleton a ochranu připravovaného/stopped stavu.

SDK build a rychlost přechodů na Jolle zatím čekají. Přednačítá se jedna
následující skladba, ne celá fronta. První spuštění a nepřednačtený skok stále
čekají na přípravu celého souboru; nejde o gapless přehrávač ani streaming.

## Sestavení 0.1.0-16: průběžné doplňování rádia

Michal schválil automatické doplňování mixu po ověřené opravě coverů v 0.1.0-15.
Při nejvýše pěti zbývajících dostupných skladbách běží na pozadí samostatný
refill dotaz (limit 100, radio=True) podle poslední skladby plánovaného pořadí.
QML kontroluje podmínky jednou za sekundu, včetně pauzy s připraveným souborem;
po Stop je časovač neaktivní. Současně může běžet jen jeden refill. Dotaz má
v Pythonu samostatný lane/token, aby jej normální přechod na jinou skladbu
nerušil. Controller.play proto ruší audio/mix, ale ponechá refill; explicitní
Stop, logout, import účtu a shutdown jej zneplatní.

Queue.appendRadio filtruje opakovaná videoId vůči celé frontě i uvnitř bloku,
vynechává neplatné/nedostupné položky a zachovává cover/album/hodnocení. Stávající
pozice, hudba, pauza, historie Vzad i náhodný plán se nemění, nové pozice se
připojí na konec. Běžné připojení jen přidá modelové řádky; nemaže staré delegáty
ani otevřené kontextové menu. Ruční vložení či změna režimů zneplatní rozpracovaný
refill; rádio může později načíst nový podle upravené fronty. Nový playlist/
jedna skladba a vyprázdnění ukončí radioActive. Stop ponechá frontu a režim rádia,
ale odjistí _radioArmed; teprve nové ruční Play a audio_ready rádio znovu odjistí.

Po přirozeném dohrání poslední skladby v neopakovaném rádiu se uvolní dokončený
soubor a čeká se na doporučení. Úspěšný refill přejde na první novou položku.
Chyba či blok bez nových ID nemění frontu a nastaví prodlevu 30 sekund; po ní
se zkusí další dotaz. Ve frontě je stav načítání/čekání a přeložená informace
o dalším pokusu. Čekání zruší Stop i tlačítko pauzy (také na coveru a mini liště).
Pozdní úspěch nesmí spustit hudbu. Uživatelský přechod na jinou skladbu během
čekání zruší jen automatický návrat, nový blok se může dál připojit.
Opakování jedné skladby i celé fronty má před čekáním přednost. Prohlížení jiných
stránek neruší průběžné rádio (zrušení při odchodu se týká jen vytváření nového
mixu). Síťové operace nemusejí být fyzicky přerušené, jejich staré výsledky se
odmítají přes request/refillBusy/radioActive/_radioArmed.

Release 16. Změny Queue.js/Backend.qml, controller.py, QueuePage.qml,
TransportControls.qml/PlaybackBar.qml/cover/CoverPage.qml, překlady a spec.
Nové tests/test_refill.py a controller testy, aktualizované původní JS harnessy
používají skutečné sdílené funkce cancelRefill/appendQueueRow. Prošlo všech 112
testů, syntaxe všech QML a pokrytí překladů. Pokryta hranice 5, jediný souběžný
dotaz, deduplikace a metadata, průchod shuffle, zachování pauzy a audia,
dohrání/čekání/pokračování, opakování, 30s retry, Stop/pauza/ruční edit/nový mix,
vypnuté rádio, logout/shutdown a refill během přípravy dalšího audia.
SDK build a běh se skutečnými dalšími bloky YTM na telefonu zatím čekají.

## Sestavení 0.1.0-15: oprava coverů rádia

Michal potvrdil funkce 0.1.0-14 jako funkční, ale doporučené skladby mixu
neměly cover ve frontě ani v Informacích. SDK build 14 doložil výpisem RPM.
Nejde o bezvýhradné vizuální potvrzení buildu 14: obrázky rádia selhaly.

Potvrzená příčina ve skutečně přibaleném ytmusicapi/parsers/watch.py:
parse radio/watch používá singular thumbnail, zatímco naše library.song četla
jen thumbnails. Desktop _thumbnail zpracovává oba klíče a seznam/dict/URL.
SFOS nyní zpracovává oba klíče i tyto tvary; prázdné/neplatné URL přeskočí.
Opravená normalizace naplní stejné thumbnail, které už fronta i informace
přenášejí. Bez změn QML, přehrávání a generování mixu; nestahuje metadata navíc.

Release 15, změna library.py a testů test_library.py/test_controller.py/test_mix.py.
Prošlo všech 100 testů. Regrese pokrývají skutečný singular radio formát,
varianty list/dict/URL, zachování priorit library obrázku, náhradní singular,
API → normalizovaný mix a Backend → model fronty → snapshot informací.
SDK build 0.1.0-15 prošel dle Michalova výpisu RPM. Po instalaci a výzvě
k vytvoření nového mixu a ověření coverů ve frontě i Informacích Michal
potvrdil „potvrzuji, funguje“. Oprava coverů je tím ověřená na Jolle.

## Sestavení 0.1.0-14: Informace a Spustit mix nad skladbou

Michal potvrdil telefonní test 0.1.0-13 jako funkční; přímé vstupy do fronty
z playlistů prošly. Build 13 doložil výpisem RPM. Schválil pokračování.

TrackActions je společná nabídka podržením v hledání, playlistu i frontě:
Jako další, Na konec, Informace a Spustit mix. Informace jsou vlastní Silica
stránka s coverem, názvem, interprety, albem, délkou a hodnocením; ve frontě
přidává snapshot názvu a zobrazené pozice (respektuje shuffle). Metadata se
nekontrolují dalším dotazem stejně jako na desktopu; chybějící jsou označená
jako neznámá/nezjištěná. API normalizace i Queue.snapshot zachovávají album
a likeStatus; radio length se převádí na duration. Ovládání hodnocení zatím
není implementováno. Informace nezasahují do audia ani aktuálního výběru.

Mix používá stejný základní dotaz jako desktop get_radio_block:
get_watch_playlist(videoId=seed, limit=100, radio=True). Vytvoří první blok
skutečného rádia od YouTube Music, nikoli zamíchání playlistu. Vybranou skladbu
vkládá na začátek, ostatní blok filtruje podle platných a dostupných videoId,
vynechá seed a deduplikuje. Prázdný/nepoužitelný blok je chyba, ne náhrada fronty.
Aktuálně hrající či pozastavený seed zachová soubor, pozici a stav; jiný seed
začne až po úspěšném načtení. Nový mix vypne shuffle a opakování jako desktop.

Při načítání původní hudba hraje dál. Fronta ukazuje Vytvářím mix a spinner.
Chyba ponechá původní frontu/audio, nepublikuje raw výjimky. Stop, změna skladby,
ruční vložení do fronty, změna režimů, odchod ze stránky fronty, odhlášení a nový
mix ruší/stárnou čekající odpověď. Python má vlastní mix lane/token; QML navíc
hlídá request a mixBusy. Síťový dotaz nemusí být ihned přerušen, výsledek se
po zrušení zahodí. Žádné logování cookies ani přihlašovacích URL.

Důležitá mez tohoto kroku: načítá se jeden blok s API limitem 100; průběžné
doplňování rádia před koncem jako v desktopu ještě není převedené. Bez opakování
se proto konec načteného bloku zastaví. Toto není finální shoda všech funkcí.
Další doporučený krok: doplňování rádia, potom album/interpreti a jejich akce.

Release 14. Změny v library.py/controller.py, Queue.js/Backend.qml, společné
TrackActions.qml, nové pages/TrackInfoPage.qml a třech stránkách s nabídkou,
instalaci .pro, překladech a specu. Testy v test_controller.py, test_library.py,
novém test_mix.py; existující JS harnessy doplněné o mixBusy. Prošlo 98 testů,
syntax všech QML a pokrytí českých překladů. Testy ověřují API parametry,
filtraci/deduplikaci, prázdný blok a chybu, zrušení/Stop/logout/shutdown/nový mix,
zachování souboru a pauzy při stejném seedu, staré výsledky po ruční úpravě,
snapshot informací a pozici při shuffle. SDK build a skutečný YTM mix i nové
stránky na telefonu zatím čekají.

## Sestavení 0.1.0-13: přímý vstup do fronty z prohlížení

Michal potvrdil všech pět bodů testu 0.1.0-12 jako funkční: Jako další z hledání,
Na konec z playlistu, obě akce v náhodném režimu, zachování pauzy/Stop a přidání
do prázdné fronty bez automatického spuštění. Build 12 také prošel dle výpisu.

Na jeho přání přidaná Fronta do pulldownu seznamu playlistů i detailu playlistu;
na hlavní stránce a v hledání už byla. Stejně jako tam je dostupná při neprázdné
frontě, včetně zastavené. Návrat vede zpět do zdrojové stránky. Přihlášení a
vlastní stránka fronty nedostávají odkaz na další instanci fronty.
Změněny dvě QML stránky, české překlady, Release 13 a dokumentace.
Kontrola syntaxe obou stránek prošla. SDK build a zobrazení na telefonu čekají.
Další plán: Informace o skladbě a Spustit mix (skutečné rádio), poté další sekce
knihovny a odpovídající desktopové akce.

## Sestavení 0.1.0-12: přidávání skladeb do fronty

První krok desktopových kontextových akcí: podržení skladby v hledání nebo
playlistu otevře nativní ListItem/ContextMenu s Přehrát jako další a Přidat na
konec fronty. Krátké klepnutí nadále spouští nový výběr a otevírá frontu.
Nedostupné skladby zůstávají zakázané. Akce přidávání nechává uživatele na
zdrojové stránce; počet skladeb je vidět v dolní přehrávací liště.

Queue.insertSong vytváří samostatnou kopii a zachovává duplicity. Jako další
vkládá za aktuální pozici, na konec za poslední položku. Při shuffle se zachová
stávající plán včetně historie Vzad, jen se přemapují indexy po vložení a nová
položka se vloží do odpovídajícího místa plánu; znovu se nelosuje. Vypnutí
shuffle obnoví běžné pořadí včetně vložené skladby. Opakované Jako další vkládá
nejnovější volbu bezprostředně za aktuální skladbu.

enqueueSong nesahá na audio, přehrávací generaci ani rozběhnutou přípravu;
nezruší pauzu a nic nespustí po Stop. V prázdné frontě nastaví první vybranou
skladbu a čeká na Play. Ručně upravená fronta má název Fronta a zruší původní
mapování queueSourceId, aby posunuté indexy nezvýrazňovaly špatný řádek playlistu.
Režim opakování zůstává stejný. Není přidáno přednačítání ani síťové operace.

Změny: qml/Queue.js, Backend.qml, pages/SearchPage.qml, pages/PlaylistPage.qml,
české překlady a Release 12 ve specu. Nové testy v tests/test_queue.py a
tests/test_enqueue.py pokrývají běžné i náhodné pořadí, duplicity, nedostupné
položky, prázdnou frontu, opakované vložení, stav audia při pauze/přípravě/Stop
a zachování aktuální skladby. Prošlo všech 87 testů, syntaxe QML a kontrola
pokrytí českých textů. API ListItem/menu/contentHeight ověřeno v cílovém SDK.
SDK build a telefonní potvrzení nabídky podržením a přidávání zatím čekají.
Informace a mix zůstávají navazujícím krokem.

## Telefonní potvrzení 0.1.0-11 a rozsah desktopových akcí

Michal potvrdil nainstalovanou 0.1.0-11 jako správnou a v pořádku; výpis RPM
neposílal. Záhlaví účet vlevo / Knihovna vpravo i ostatní úpravy jsou přijaté.

Výslovná priorita: port zachová desktopové funkce nad skladbami, playlisty,
alby a interprety, zejména Spustit mix a Informace. Právě ty Michalovi na Jolle
chybí. FinTune není cílový rozsah funkcí; referencí je FelisMusic Desktop.
Níže ověřeno v aktuálním desktop/Main.qml (trackMenu a collectionMenu):

| Oblast | Funkce k přenesení do SFOS |
| --- | --- |
| Skladba | Přehrát jako další, přidat na konec fronty, přidat do playlistu, spustit mix, informace, otevřít album/interpreta (výběr při více interpretech) |
| Hodnocení a knihovna | Oblíbená/neoblíbená/zrušit hodnocení, přidat/odebrat skladbu, album či playlist z knihovny, odebírat/zrušit odběr interpreta |
| Playlist a album | Přehrát náhodně, spustit mix, celý seznam jako další / na konec fronty, přidat seznam do playlistu |
| Správa playlistů | Vytvořit, upravit, smazat, přidat/odebrat skladby a měnit jejich pořadí |
| Interpret | Náhodné přehrávání a mix interpreta |
| Fronta | Měnit pořadí, odebírat položky; u právě hrající respektovat desktopové odebrání po dohrání |
| Odkazy | Kopírovat odkaz a otevřít v prohlížeči, pokud veřejný odkaz existuje |
| Vlastní nahrávky a výběry | Odpovídající navigace na nahraná alba/interprety, mix nahraného interpreta, hromadné akce nad výběrem tam, kde je desktop podporuje |

Tyto akce nejsou tímto zápisem implementované. Port má zachovat desktopové
podmínky dostupnosti podle typu položky, práv a metadat; žádná nefunkční tlačítka.
Spustit mix znamená navazující výběr skladeb/rádio, nikoli jen zamíchat stávající
playlist. Mobilní ovládání přizpůsobit Silice: nabídka podržením položky,
akce nad otevřeným seznamem v pulldownu a informace na vlastní stránce.
Doporučené pořadí: základ kontextových akcí a fronta → informace a mix skladby
→ další sekce knihovny/detailů a jejich odpovídající akce. Nový funkční krok
zatím neimplementován; tento záznam potvrzuje rozsah a prioritu.

## Sestavení 0.1.0-11: účet vlevo, Knihovna vpravo

Michal upřesnil umístění: účet má být malým písmem vlevo nahoře, Knihovna
standardně vpravo jako nadpisy ostatních stránek. Ostatní změny 0.1.0-10
potvrdil jako v pořádku; SDK build 10 také prošel.

PageHeader nyní používá title Knihovna a jeho veřejné extraContent obsahuje
účet písmem ExtraSmall vlevo, zarovnaný k řádku titulku. Šířka je omezena
volným prostorem před titulkem; dlouhé jméno se zkrátí pomocí Fade a nepřekryje
Knihovnu. Nevzniká další řádek. Verze zůstává v pulldownu, automaticky 0.1.0-11.
Ověřeno API extraContent/topMargin/titleHeight v cílovém SDK a syntaxe QML.
Sestavení 11 a vizuální potvrzení na telefonu zatím čekají.

## Sestavení 0.1.0-10: kompaktní záhlaví a úplné číslo buildu

Michal potvrdil všech pět bodů telefonního testu 0.1.0-9: knihovna a playlisty,
přechod do fronty s covery a návrat, oddělené hledání, opakování jedné skladby
i Stop při opakování. Ovládání hodnotí jako intuitivnější. SDK build 9 prošel.

Na jeho přání je účet nyní hlavní text PageHeader úplně nahoře, Knihovna je
jeho podtitulek. Samostatný řádek účtu, verze a nadbytečný nadpis Tvoje knihovna
už nezabírají další místo nad sekcemi. Verze je neinteraktivní MenuLabel v pulldownu.
RPM předává %{version}-%{release} do qmake proměnné FELISMUSIC_VERSION, z níž
C++ nastavuje applicationVersion i fcmVersion pro QML. Tím další buildy automaticky
zobrazí správné číslo bez ručního přepisování C++; build mimo RPM bez explicitní
verze uvádí development. Nové sestavení bude 0.1.0-10.

Ověřena syntaxe MainPage.qml a existence MenuLabel v cílovém SDK. Stejná qmake
definice byla zkompilována v malém hostitelském C++ ověření a vrací 0.1.0-10.
Nejde o ARM/SDK build celé aplikace; ten a zobrazení na Jolle ještě čekají.

Další navržený krok: akce Přehrát jako další / Přidat na konec v hledání a
playlistech, poté zbývající sekce knihovny (alba, interpreti, oblíbené) a detail
alba/interpreta. Následují úpravy playlistů, rádio, systémové MPRIS/BT ovládání,
Cast a přednačítání. Přihlášení/vstupní web zůstává odložený.

## Sestavení 0.1.0-9: knihovna jako domov a oprava opakování

Michal potvrdil telefonní test 0.1.0-8: náhodné pořadí, opakování celé fronty,
neopakování a Stop fungují. Opakování jedné skladby selhalo: po dohrání zůstala
vybraná, ale znovu nehrála. Před dalším rozšiřováním požádal o změnu navigace.

Hlavní stránka je nyní Knihovna s účtem a viditelnou položkou Playlisty;
budoucí sekce přibudou přímo na stránku, zatím nejsou nefunkční zástupci.
Hledat je v pulldownu hlavní stránky, seznamu playlistů, playlistu a fronty;
výsledky mají vlastní SearchPage s dolní přehrávací lištou. Klepnutí na skladbu
v playlistu nebo hledání po přijetí výběru otevře frontu. Zpět vede do zdrojové
stránky. Fronta má malé covery, náhradní hudební ikonu a dosavadní zvýraznění
podle pozice včetně duplicit. Hledání zachová thumbnail i v jednopoložkové frontě.

Po EndOfMedia už opakování nevolá seek(0)/play() ve stejném handleru, ale odpojí
zdroj a v následujícím průchodu událostí znovu otevře stejný lokální soubor.
Soubor zůstává držený controllerem, nestahuje se znovu. Timer se ruší při Stop,
chybě a změně skladby; kontrola generace a URI odmítá opožděné opakování.
Stejnou cestu používá i jednopoložková opakovaná fronta. Skutečné chování
Qt/GStreamer se musí znovu ověřit na Jolle; logické testy ho nenahrazují.

Přihlášení beze změny podle Michalova přání. Prozkoumaný desktop:
legacy_core.YTM_LOGIN_URL je https://music.youtube.com/library; _launch_command
otevírá samostatný profil Firefoxu/Chromia, nikoli vlastní přihlašovací formulář.
SFOS LoginPage otevírá https://music.youtube.com/. Úprava vstupní stránky odložena.

Release 9. Prošlo 78 offline testů a kontrola syntaxe všech QML stránek. Čtyři
nové regresní testy spouštějí skutečné JS funkce z Backend.qml s přehrávačem,
který po EndOfMedia vyžaduje odpojení zdroje: opakování bez stahování/uvolnění,
Stop během čekání, změna skladby a chyba při opětovném načtení. České překlady
i instalační seznam obsahují SearchPage. SDK build a telefonní test zatím čekají. Pokus spustit tools/build-rpm.sh
z Work narazil na odepřený přístup k /var/run/docker.sock a cache informací
o build enginu; čekající sfdk byl ukončen. Sestavení je potřeba spustit
z Michalova běžného terminálu jako v předchozích krocích.

## Sestavení 0.1.0-8: náhodné přehrávání a opakování připravené

PlaybackModes na hlavní stránce a ve frontě nabízí Náhodně a cyklus
Neopakovat → Celá fronta → Jedna skladba. Zapnutí náhodného pořadí ponechá
aktuální skladbu a sestaví Fisher–Yates permutaci ostatních dostupných pozic.
Celá permutace včetně aktuální pozice se přehraje jednou bez duplicit pozic;
opakovaná videoId jsou samostatné řádky. Vzad jde stejným plánem. Fronta zobrazuje
plánované pořadí, nedostupné řádky jsou na konci; každá položka nese sourceIndex,
takže vybrání i zvýraznění zdrojového playlistu zůstávají správné. Vypnutí
náhodného režimu vrátí původní pořadí bez přerušení audia.

Opakování celé fronty obaluje stávající plán, bez nového losování každého cyklu.
Jedna skladba po dohrání přehraje stejný lokální soubor (pokud podporuje seek);
ruční Další režim jedné skladby ignoruje. Stop/chyby/zrušený zdroj automatické
pokračování stále blokují. Režimy se drží při nové i vyprázdněné frontě v rámci
procesu, po restartu aplikace jsou vypnuté. Příprava audia ani autentizace se
neměnily. Pokud soubor nepodporuje seek, opakování použije dosavadní přípravu.

Release 8. Prošlo 74 testů, včetně návratu náhodným pořadím, duplicit, mapování
zobrazených pozic, obou druhů opakování, ignorování repeat-song ručním posunem,
jednopoložkové/prázdné fronty a Stop ochrany ve všech režimech. QML syntaxe
a API ikon ověřené; SDK sestavení a nové režimy na telefonu zatím nepotvrzené.

## Telefonní test 0.1.0-7 potvrzený

Michal úspěšně sestavil 0.1.0-7 a na navazující testovací postup odpověděl
„ano vše funguje“. Tím potvrzené: přehrání od skladby uprostřed playlistu,
otevření fronty z dolní lišty, vpřed/vzad, přirozené dohrání po seeku ke konci
a automatický přechod na další skladbu i zastavení pomocí Stop. Tyto funkce
už nejsou označené jen jako lokálně testované. Vyprázdnění fronty, poslední
položka, nedostupné řádky a rychlé souběhy nejsou touto stručnou odpovědí
samostatně potvrzené na telefonu; zůstávají pokryté logickými testy a plánem
rozšířených telefonních kontrol.

## Sestavení 0.1.0-7: fronta připravená k testu

Michal potvrdil sestavení a telefonní test 0.1.0-6: knihovna playlistů viditelná,
namátkou zkontrolované skladby a pořadí správné, přehrávání/pauza/Stop/seek
funkční, různé playlisty mají správný obsah. Celkovou intuitivní navigaci chce
doladit později; další krok schválil. Test nad 25 playlistů či 100 skladeb tím
není samostatně potvrzený.

Release 7 přidává nezávislou kopii playlistu pro frontu. Klepnutí začíná od
vybraného řádku, přirozené dohrání pokračuje na další dostupnou položku.
Duplicity zůstávají oddělené a zvýraznění ve zdrojovém playlistu i frontě je
podle pozice. Vpřed/vzad přeskakuje nedostupné; vzad po 3 s vrací na začátek
aktuální skladby. Na konci se zastaví bez opakování. Hledání tvoří jednopoložkovou
frontu. Prohlížení jiného playlistu ani obnovení načteného obsahu frontu nemění.

Stop vypne automatický posun před zastavením QML audia a zachová výběr/frontu.
Vyprázdnit frontu navíc odstraní její obsah. Chyba nepřeskočí sama na další
skladbu. Přihlašování/odhlášení frontu vyčistí. Dosavadní request ID a Python
rušení přípravy audia zůstávají, přidána ochrana proti dohrání zrušeného zdroje.

QueuePage se otevírá klepnutím na název v dolní PlaybackBar nebo z nabídky
hlavní stránky. Má pozice, aktuální řádek a pevné dolní ovládání se seekem.
TransportControls sdílí hlavní stránka a fronta; mini lišta má také Další.
Cover zachovává ověřené pauza/Stop. Queue.js je čistá JS logika kopírování
a posunu, šest testů spouští skutečný helper přes Node pouze na vývojovém hostu.
Celkem prošlo 67 testů. Opakování/shuffle, úpravy a ukládání fronty, MPRIS
a prefetch nejsou tímto krokem implementované. QML kontrola/API enum EndOfMedia
ověřené v SDK; reálné dohrání a nové UI vyžadují telefonní test 0.1.0-7.

## Sestavení 0.1.0-6: nativní playlisty připravené k telefonnímu testu

Nabídka Knihovna otevírá samostatnou LibraryPage a z ní PlaylistPage. Osobní
API vždy používá uloženou session, nikdy anonymní náhradu. Knihovna i playlist
se načítají celé (ytmusicapi 1.12.3, limit=None), na pozadí. Obě stránky mají
obnovení, indikátor načítání, oddělené chyby a prázdný stav. Playlist zachovává
pořadí, opakované videoId i nedostupné řádky; nedostupné nelze spustit.
Klepnutí přehraje jednu skladbu dosavadní direct/fallback cestou; nejde ještě
o frontu. Společná PlaybackBar má pauzu/pokračování a Stop.

Request ID chrání QML modely a controller má oddělené generace pro knihovnu
a detail. Opuštění stránky ani odhlášení nesmí publikovat starší výsledek.
Session.api má volitelnou kontrolu zrušení před a po každém HTTP požadavku;
po zrušení se nespouštějí další continuation requesty. Aktuální síťový dotaz
doběhne nebo vyprší (timeout 20 s), nejde o okamžité zavření socketu.

Změněny controller.py, session.py, Backend.qml, menu MainPage, balení a překlady;
nové library.py, LibraryPage.qml, PlaylistPage.qml a PlaybackBar.qml. Release 6.
Prošlo 61 offline testů, včetně celých seznamů, prázdného playlistu, nedostupných
řádků, duplicit, chyb bez úniku raw zprávy, přepnutí playlistu, návratu zpět,
odhlášení během načítání a zrušení HTTP návazností. SDK build a reálné zobrazení
nových stránek na telefonu zatím nepotvrzené. Postup testu je v README.

## Sestavení 0.1.0-5: 150 % a nové přihlášení potvrzené

Michal potvrdil v 0.1.0-4 odhlášený stav po restartu a nové vyžádání Google
přihlášení. Vyčištění vlastního WebView profilu tím prošlo telefonním testem.
Čerstvý formulář je ale příliš drobný. Release 5 nastavuje WebEngineSettings
pixelRatio podle Theme.pixelRatio a násobku 1.5, s volbou 100/125/150 % na
přihlašovací stránce. Škáluje obsah enginu, nikoli QML povrch; zachovává ověřený
user agent, explicitně desktopMode=false. API ověřené v SDK qmltypes a zdroji
QMozEngineSettings (layout.css.devPixelsPerPx). Michal sestavil a nainstaloval
0.1.0-5 a potvrdil: 150 % je akorát, nové přihlášení proběhlo v pořádku a hudba
hraje. Tím prošel i návrat k přehrávání po odhlášení a novém přihlášení.
Do účtu ani hudebního backendu se nesahalo.

## Sestavení 0.1.0-4: sandbox, převzetí účtu a přehrávání potvrzené

Michal úspěšně sestavil Release 4; nové SDK Requires už neobsahují chybné
python3dist(idna), python3dist(pyopenssl) ani python3dist(sqlite3).
Při navazujícím telefonním testu podle postupu se Sailjailem potvrdil:

- Přihlásit se → vlastní web YTM → Ověřit přihlášení → automatický návrat
  do nativní aplikace bez ručního návratu.
- V nativní aplikaci se zobrazuje ověřený účet Michal Kasík.
- Po úplném ukončení a znovuspuštění je účet zachovaný a přehrávání funguje.
- Hledání, slyšitelná hudba, pauza a Stop fungují v této kombinované verzi.

Tím je potvrzené propojení přibalených knihoven, vlastního přihlašovacího
WebView a nativního přehrávače v sandboxu. Ruční tlačítko Ověřit přihlášení
bylo použité; samostatné automatické periodické rozpoznání zatím nepotvrzené.
Neověřeno v tomto sestavení: odhlášení s vyčištěním profilu a nové přihlášení,
restart telefonu, vynucená yt-dlp/Deno fallback cesta a zrušení během ověřování.
Čistý RC průchod od instalace bez zděděného WebView profilu zůstává plánovaný.


## Oprava RPM závislostí po sestavení 0.1.0-3

Michal úspěšně sestavil 0.1.0-3, ale automatický Python import scanner do
Requires přidal python3dist(idna), python3dist(pyopenssl) a python3dist(sqlite3).
Idna je přibalená, pyOpenSSL je volitelná a sqlite3 patří do systémového Pythonu.
Nový Release 4 vyřazuje z generování závislostí/Provides jen soukromé Pythonové
stromy aplikace a vendor/python. ELF kontrola launcheru i Dena zůstává zapnutá.
Explicitně vyžaduje python3-base a python3-libs >= 3.11. Lokální rpmspec parser
specifikaci přijal a expanze filtru odpovídá těmto dvěma adresářům. Výsledek
SDK generování Requires musí potvrdit nové sestavení; 0.1.0-3 neinstalovat.


## Integrace vlastního přihlášení a sandboxu — připraveno k testu

Další vývojové sestavení 0.1.0-3 už nemá `Sandboxing=Disabled`. Vyžaduje
Internet, Audio a WebView. Nativní UI otevírá vlastní LoginPage; po nalezení
YouTube cookies backend ověří účet u Googlu a teprve potom uloží session a
vrátí UI do nativní stránky. URL slouží pouze jako impuls ke kontrole, není
důkazem přihlášení. Opuštění stránky zruší import i pozdní odpovědi.
Pravidelné kontroly mají limit 12 pokusů po 5 sekundách a ruční opakování.
Systémový browser se z aplikačního controlleru vůbec nečte.

Odhlášení uloží požadavek na reset vlastního profilu, smaže aplikační session
a aplikaci ukončí. Při dalším startu backend před načtením WebEngine odstraní
vlastní `.mozilla` profil v cache. Živé SQLite soubory Gecko se nemažou za běhu.
Ostatní Felis aplikace a systémový browser zůstávají mimo tento proces.

`tools/prepare_vendor.py` vytváří na vývojovém počítači payload pro RPM:
pevné verze yt-dlp, EJS, ytmusicapi a requests závislostí v čistě Pythonových
wheelech a Deno 2.9.0 Linux ARM64. Kontroluje publikované SHA-256 a ELF architekturu,
nespouští ARM binárku na hostu. Zachovává licence/metadatové adresáře. RPM instaluje
soubory jednotlivě do `/usr/share/harbour-felismusic/vendor`; controller už nečte
domácí vývojový venv a nic neinstaluje při startu. Volitelné nativní yt-dlp extras
nejsou v tomto balíku, přibaleny jsou requests a EJS. Celá kombinace včetně Deno
fallbacku musí projít reálným testem v Sailjailu. SDK sestavení zatím nepotvrzené.

Lokálně prošlo 51 offline testů a qmllint všech aplikačních QML souborů.
Payload `vendor/runtime.zip` byl skutečně stažený a rozbalený; v izolovaném
Pythonu byly ověřené importy všech 8 přibalených balíků, jejich původ z payloadu,
metadata klienta visionos a vytvoření yt-dlp klienta bez síťové extrakce.
Přímý resolver má stejný SHA-256 jako desktopový soubor. Deno má vlastní
`DENO_DIR` v namespacované app cache. ARM binárka se na hostu nespouštěla.


**Dohodnutý RC test:** čistá instalace a profil bez zděděných cookies i dev-runtime,
první spuštění v sandboxu, Google přihlášení, automatické převzetí, knihovna a
přehrávání, restart aplikace i telefonu, odhlášení a nové přihlášení. Vývojové
použití dosavadního WebView profilu tento test nenahrazuje.


## Vlastní WebView session ověřená pro nativní API

Telefonní `probe_login.py --own-webview` prošel:
`session_source=felismusic_webview`, `account_verified=true`, účet potvrzený
Googlem, `library_access=ok`, vzorek 25 playlistů. Načteno 16 YouTube cookies
z vlastního profilu přes soukromý snapshot. Session zůstala jen v paměti
(`credentials_saved=false`). Tím je ověřeno, že nativní ytmusicapi umí použít
session vytvořenou vlastním WebView, včetně stavu po ukončení WebView app.

Test běžel pomocným SSH Pythonem mimo sandbox; nenahrazuje telefonní test
celého nativního přehrávače v Sailjailu. Nové `SessionStore.import_webview`
už umí import jen tohoto vlastního profilu se stejným ověřením, atomickým
uložením a rušením jako dřívější browser import. Nikdy se nevrací k profilu
systémového browseru; tuto izolaci pokrývá nový test. CLI má odpovídající
volbu `--import-webview`. UI a runtime se do plného sandboxu teprve propojí.

Pokus o `--own-webview` zatím nespustil Python: starý dev-runtime na telefonu
už není přítomný (`.../venv/bin/python3: not found`). Přihlášení tím nebylo
odmítnuté, k jeho ověření vůbec nedošlo. Opravený postup používá
`tools/setup_device_runtime.py --login-only`: vytvoří minimální venv s
ytmusicapi v `~/.local/share/cz.feliscatus/felismusic/runtime`, bez Dena,
yt-dlp a přehrávacích knihoven. Nezmění WebView profil ani systémové RPM.
Tento pomocný runtime není ještě produkční balení pro sandboxovaný přehrávač.

## WebView přihlášení přijato Googlem — 2026-11-04

Michal sestavil `harbour-felismusic-webview-test` 0.1.0-1, podle poskytnutého
postupu ho nainstaloval a hlásí úspěšné Google přihlášení do webového YTM.
Po ukončení a znovuspuštění se vrací na YTM. Návrat na stránku sám o sobě
ještě nepotvrzuje, že API backend může použít zachovanou session.

Další diagnostika `tools/probe_login.py --own-webview` hledá cookies pouze
pod vlastním cache kořenem `cz.feliscatus/felismusic`, bez návratu na systémový
browser profil. Ověří účet a knihovnu u Googlu dosavadním testem v paměti.
Použije zatím existující starý dev-runtime z SSH mimo sandbox; to je kontrola
kompatibility vlastní session s backendem, nikoli ještě důkaz běhu nativního
Python přehrávače v Sailjailu. Nativní sandboxová integrace je další krok.
Nový test ověřuje, že vyhledání vlastního profilu nikdy nevybere systémový.

## Namespace adresářů a samostatný sandboxovaný WebView test

Michal potvrdil odinstalaci nativní testovací RPM. Na jeho požadavek jsou
konfigurace, data a cache sjednocené pod `cz.feliscatus/felismusic`:

| Obsah | Výchozí uživatelský kořen |
| --- | --- |
| Session a nastavení | `~/.config/cz.feliscatus/felismusic` |
| Trvalá data a budoucí runtime | `~/.local/share/cz.feliscatus/felismusic` |
| Audio cache a WebView profil | `~/.cache/cz.feliscatus/felismusic` |

Python `paths.py` respektuje odpovídající XDG kořeny. Native controller
už nečte starý `~/.local/share/harbour-felismusic/dev-runtime`; nový runtime
očekává v namespacovaném datovém kořeni pod `runtime`. Pomocné setup/audio
skripty byly přizpůsobené novým cestám. Staré soubory na telefonu zatím
nepřenesené a nesmazané. Runtime packaging/běh fallback Dena v sandboxu
není tímto krokem vyřešený; plnou nativní RPM zatím neinstalovat.

Připraven `webview-test/`, samostatný projekt/RPM
`harbour-felismusic-webview-test` 0.1.0-1. Oprávnění jen `Internet;WebView`,
žádné `Sandboxing=Disabled`. Má identitu budoucího FelisMusic
(`cz.feliscatus`, `felismusic`) a vlastní standardní Gecko profil v cache.
Neimportuje cookies systémového browseru, neinjektuje skripty ani nemění UA,
nemá Python ani závislost na vývojovém runtime. C++ používá QStandardPaths
a vytvoří soukromé finální app adresáře (ne adresáře ostatních Felis aplikací).
Jde jen o ověření Google přihlášení v nativním WebView, nikoli o hudební GUI.
Testovací QML používá ověřený inicializační vzor z FelisChatGPT a SDK API.

Ověření lokálně: 40 Python testů prošlo, syntaxe testovacího QML i shell
skriptu prošla. RPM testu zatím nesestavené a přihlášení zatím neověřené.
Další krok:

```bash
bash /home/michal/src/FelisMusic-SFOS/tools/build-webview-test.sh
```

Po instalaci zkoušet z Lipsticku nebo `sailjail /usr/bin/harbour-felismusic-webview-test`
(samotná binárka z SSH by sandbox neověřila). Přihlásit se, ověřit vlastní
knihovnu, úplně zavřít a znovu otevřít. Před instalací budoucí plné aplikace
odinstalovat testovací RPM, protože záměrně sdílejí identitu/user profil.
Podklady: https://github.com/sailfishos/sailjail-permissions a oficiální
Sailfish WebView/WebEngine dokumentace; namespace nic nemění v systémovém /usr.

## Sjednocení identity s Felis aplikacemi

Michal požaduje konfigurační kořen `~/.config/cz.feliscatus/felismusic/`.
Pro další build (Release 3, zatím nesestavené) změněna Qt i Sailjail identita
na organizaci `cz.feliscatus`, aplikaci `felismusic`. SessionStore nově používá
`XDG_CONFIG_HOME/cz.feliscatus/felismusic/auth/session.json`; výchozí kořen
je `~/.config`. Instalační cesty/binárka/RPM zůstávají `harbour-felismusic`;
launcher načítá resources z explicitního instalačního kořene, aby změna
Qt applicationName nepřesměrovala QML a Python do neexistujícího adresáře.

Michal oznámil odinstalaci testovací RPM. Správný příkaz na telefonu je
`sudo rpm -e harbour-felismusic` po úplném zavření aplikace. Odinstalace
uživatelem zatím není v tomto záznamu potvrzená. Starý dev-runtime a auth
pod `~/.local/share/harbour-felismusic` nemažeme ani automaticky nepřenášíme.
Nová session vznikne explicitním importem v další verzi. Stále je to
vývojový prototyp; tyto změny samy nezapínají Sailjail.

## GUI 0.1.0-2 potvrzené na Jolle — 2026-11-04

Michal potvrdil start z SSH terminálu i z Lipsticku, funkční hledání,
slyšitelné přehrávání a zastavení z aplikace i coveru. Oprava odebráním
`Audio.notifyInterval` odstranila chybu při načítání QML.

V logu zůstávají hlášky EGL/hybris (nedostupné Android/vendor knihovny,
`invalid handle: (nil)` a upozornění na ukončení EGL). V tomto konkrétním
testu nezabránily uvedeným funkcím; nejsou tím prohlášené obecně za neškodné.
Do systémových knihoven telefonu kvůli nim nezasahujeme.

Michal následně potvrdil všech pět požadovaných scénářů: pauza/pokračování
v aplikaci i na coveru, seek vpřed/vzad, poslech po zamknutí, výběr jiné
skladby nebo Stop během přípravy a úplné zavření aplikace s ukončením zvuku.
Základní lokální přehrávání přes QML Qt Multimedia je tím ověřené na Jolle.
Zobrazení jména účtu v GUI zatím nebylo samostatně potvrzené.
Aplikace stále běží s vypnutým Sailjail. Další navazující téma je cílové
sandboxování a ověření možnosti přihlášení přes vlastní WebView profil.

## První start GUI — oprava 0.1.0-2

RPM 0.1.0-1 se nainstalovalo, ale QML odmítlo načíst Backend kvůli
`Audio.notifyInterval`: telefonní Qt Multimedia Audio tuto vlastnost nemá.
Odstraněna; přehrávač použije vlastní standardní oznamování pozice.
Spec Release zvýšen na 2. Předchozí `qmllint` kontrolovalo syntaxi, ne
existenci této vlastnosti v telefonním typu. Sestavení a nový start čekají
na Michala. Na telefonu se pro instalaci používá **sudo**, nikoli devel-su;
samotná aplikace se spouští jako defaultuser bez sudo přes SSH terminál.

Michal požaduje Sailjail jako cílové řešení; `Sandboxing=Disabled` je stav
vývojového prototypu. Navrhl vlastní WebView profil v sandboxu pro přihlášení.
To by odstranilo čtení browser profilu, ale přijetí Google přihlášení v tomto
WebView je nutné ověřit (Google omezuje embedded browser sign-in). Závislosti
je zároveň nutné přesunout z dev-runtime do cesty dostupné sandboxované app.
Současný prototyp nadále běží s vypnutým Sailjail; oprava startu to nemění.

## RPM sestavené — 2026-11-04

Michalův SDK build úspěšně vytvořil
`RPMS/harbour-felismusic-0.1.0-1.aarch64.rpm`. Kontrola `rpm -qpl` potvrdila
launcher, všechny 4 QML soubory, 6 Python modulů, český QM překlad,
4 velikosti ikony a licenci. Kontrola závislostí kromě explicitních požadavků
ukázala automatické `python3dist(sqlite3)`; dostupnost poskytujícího RPM na
telefonu zatím není známá. Před instalací zkontrolovat `rpm -q --whatprovides`
na telefonu. Samotný Python import sqlite3 už na telefonu prokazatelně funguje.
Instalace a první spuštění GUI teprve následují.

## První Silica aplikace 0.1.0-1 — zdroje připravené

Přidaný nativní launcher, QML rozhraní a RPM spec `harbour-felismusic`:

- Zobrazení ověřeného účtu, menu pro otevření browseru, import a odhlášení.
- Hledání skladeb přes ytmusicapi, výsledky s obrázkem/interpretem/délkou.
- Výběr skladby → příprava lokálního souboru přes direct/yt-dlp → QML
  Qt Multimedia Audio. Pauza, pokračování, Stop, seek a akce na coveru.
- Síť a příprava souborů běží v Python workerech přes PyOtherSide.
  Nový výběr, Stop, logout a shutdown ruší staré požadavky. Opožděné výsledky
  nesmí přepsat aktuální výběr; hotové nepoužité audio se uklidí.
- Audio soubory se udržují ve vlastní cache s adresářem 0700 a uvolňují se
  po zastavení/výměně zdroje nebo při normálním ukončení aplikace.
- Využívá již nainstalovaný vývojový runtime a uloženou aplikační session.
  Anonymní hledání je možné bez session; expirovaná session neblokuje
  anonymní přípravu veřejného audia. Import má callback pro rušení i při
  zavírání aplikace, aby opožděné ověření neuložilo zrušené přihlášení.
- Čeština/angličtina, PNG ikony vyrenderované z existujícího desktop SVG.
- Launcher vývojové verze má `Sandboxing=Disabled` kvůli přístupu k browser
  profilu a externímu dev-runtime. Produkční distribuce závislostí není hotová.

Lokálně: 37 Python testů prošlo, syntaktická kontrola 4 QML souborů prošla,
ověřena úplnost překladů a přítomnost deklarovaných zdrojů/ikon. Nové testy
pokrývají Stop/shutdown/nový výběr během přípravy a odmítnutí opožděných
výsledků. Testy nenahrazují ověření zvuku, seeku, resource policy, chování
na pozadí, Qt/QML typů ani layoutu na telefonu.

SDK engine není z Work přístupný (zamítnutí lokálního socketu); `sfdk`
dotaz byl přerušen. RPM zatím nebylo sestavené. Další krok pro Michala:

```bash
bash /home/michal/src/FelisMusic-SFOS/tools/build-rpm.sh
```

Použije aarch64 target stávajícího SDK. Po sestavení následuje instalace
a první telefonní test GUI. Původní poslechové testy používaly přímo Gst;
nová cesta přes Qt Multimedia zatím telefonním testem neprošla.
Plná knihovna, fronta, MPRIS, Cast a obnova cookies jsou další etapy.

## Aplikační session ověřená na telefonu — 2026-11-04

Michalův telefonní test prošel: první proces vrátil
`IMPORTED_AND_VERIFIED`, druhý nezávislý proces `SAVED_SESSION_VERIFIED`.
V obou případech `credentials_saved=true`, `account_verified=true` a
`library_access=ok` se vzorkem 25 playlistů. Druhý proces načetl výhradně
aplikační soubor session, ne browser cookies. Trvalý import a obnovení
session po ukončení procesu jsou tím ověřené na Jolle. Telefonní odhlášení,
automatická rotace a dlouhodobá životnost session zatím ověřeny nejsou.
Následuje malé Silica rozhraní pro tento ověřený základ.

Ověřený reader přesunut do `python/felismusic/browser_login.py`.
`tools/probe_login.py` je symlink na tento jediný zdroj; starý stdin příkaz
pro test v paměti zůstává funkční. Volitelný návrat cookie scope zachovává
doménu, cestu, expiraci a secure flag pro pozdější export do yt-dlp.

`python/felismusic/session.py` implementuje:

- Import přes známé Sailfish browser profily; účet se ověřuje u Googlu
  před uložením, bez nahrazování existující session při síťové chybě.
- Uložení do `~/.local/share/harbour-felismusic/auth/session.json`
  (respektuje XDG_DATA_HOME), adresář 0700 a atomicky nahrazený soubor 0600.
- Načtení po restartu nezávisle na browser profilu, kontrola expirace,
  nové auth hlavičky při volání API. Žádné heslo ani uložený SAPISIDHASH.
- Odhlášení maže jen soubor session aplikace; browser session a ostatní
  soubory ponechá. Stav importu je generačně chráněný v rámci instance,
  takže cancel/logout během ověřování zabrání pozdějšímu uložení.
- Kontext pro yt-dlp vytváří dočasný Netscape cookie soubor 0600
  v adresáři 0700, zachovává cookie scope a při ukončení ho smaže.
  Vrací jen cookie_file a User-Agent, nikoli obecnou Cookie/Authorization
  hlavičku, která by se mohla dostat mimo doménu YouTube.

Síťová práce je určená pro worker, nikoli UI vlákno. Automatická rotace
cookies zatím není implementovaná; expirovanou session bude nutné znovu
importovat. Při odhlášení budoucí přehrávač musí také zrušit svoje aktivní
úlohy a zavřít API klienty. Synchronizace více samostatných procesů není
implementovaná; aplikace má vlastnit jedinou instanci SessionStore.

29 offline testů prošlo (včetně původního audia a browser readeru).
Nové testy pokrývají privátní práva, atomický zápis, zachování staré session,
obnovení bez browseru, expiraci, cancel/logout během ověřování, scope a
úklid dočasného Netscape jaru. Síťový test importu i uložené session na Jolle
prošel, viz výše. `tools/build_login_test.py` vytváří `dist/felismusic-login-test.pyz`
z aplikačních modulů a CLI; balík neobsahuje žádné přihlašovací údaje.

Telefonní test importu a následného načtení druhým procesem:

```bash
ssh defaultuser@192.168.9.101 'cd .local/share/harbour-felismusic/dev-runtime && umask 077 && cat > login-test.pyz && venv/bin/python3 -B login-test.pyz --import-browser && venv/bin/python3 -B login-test.pyz --check' < /home/michal/src/FelisMusic-SFOS/dist/felismusic-login-test.pyz
```

## Přihlášení na telefonu ověřeno — 2026-11-04

`probe_login.py` na Jolle úspěšně načetl 17 YouTube cookies ze soukromé
dočasné kopie zamčené browser DB. Google přes `get_account_info` potvrdil
Michalův účet; `get_library_playlists` prošlo a vrátilo vzorek 25 položek.
Tento počet je velikost vráceného vzorku/stránky, nikoli potvrzený celkový
počet playlistů účtu. Výsledek `VERIFIED_IN_MEMORY`, `credentials_saved=false`.
Session nebyla trvale uložená a browser profil nebyl změněný.

Tím je ověřen princip Sailfish přihlášení přes systémový prohlížeč pro
ytmusicapi. Následně byl implementován aplikační import, soukromé atomické
uložení, načtení po restartu procesu a odhlášení. Import a obnovení
prošly telefonním testem, odhlášení zatím lokálními testy. Ověření musí
předcházet nahrazení existující session; selhání sítě nesmí staré přihlášení
smazat. Obnova/rotace cookies, další účty a přehrání vlastních nahrávek
vyžadují samostatné ověření. Poté následuje napojení do Silica rozhraní.

Telefonní diagnostika upřesnila překážku: SQLite 3.50.4 vrací
`SQLITE_BUSY / database is locked`. DB i WAL jsou čitelné/zapisovatelné
pod defaultuser, SHM není přítomné. Tento stav se podařilo lokálně
zreprodukovat s výhradně zamčenou WAL databází; samotný výstup telefonu
neprokazuje, který proces tam zámek drží. Šlo o překážku před voláním Googlu.

Při SQLITE_BUSY/SQLITE_LOCKED nyní `probe_login.py` použije dočasnou
soukromou kopii DB a WAL (bez původního SHM). Adresář má režim 0700,
kopie 0600; SQLite si v kopii může vytvořit SHM. Kopie zahrnuje celý
browser cookie store, ale následný výběr a síťová autentizace používají
jen vhodné YouTube cookies. Vše zůstává na telefonu a kopie se smaže
ještě před ověřováním u Googlu, také při chybě. Do profilu se nezapisuje.
Kontrola inode/velikosti/mtime/ctime před a po kopírování odmítne měnící
se zdroj, nejvýše po třech pokusech. Není to atomická záloha živé DB;
prohlížeč má uživatel nadále před testem zavřít. Síťové chyby zůstávají
bez surového textu a hodnot cookies. Sedm login testů prošlo včetně
výhradního zámku, úklidu a odmítnutí změněného zdroje. Následný telefonní
test i ověření u Googlu prošly, viz výše.

## Ověření přihlášení v systémovém prohlížeči

Michal schválil ověření přihlášení před GUI. Připraven `tools/probe_login.py`:
po přihlášení na music.youtube.com v běžné kartě Sailfish Browseru a úplném
zavření prohlížeče načte YouTube session z jeho známých Gecko cest.
Čte databázi přes standardní SQLite `mode=ro`, které zahrne potvrzená data
z WAL. Původní kontrola neprázdného WAL chybně blokovala telefonní test;
byla odstraněna spolu s `immutable=1`, které by novější WAL ignorovalo.
Testy ověřují čtení potvrzených změn z WAL a ignorování nepotvrzených změn
bez změny obsahu DB/WAL. Pro zamčenou DB existuje výše popsaný dočasný
soukromý snapshot. Žádné trvalé uložení přihlašovacích údajů.
Respektuje expiraci, doménu, cestu a výchozí kontejner cookies.

Přes ytmusicapi ověří `get_account_info` a čtení vzorku knihovny playlistů.
Účet potvrzuje až odpověď Googlu, nikoli pouze nalezené cookies. Výstup
obsahuje jméno účtu a výsledky ověření, ne email, hodnoty cookies ani tokeny.
Session žije pouze v paměti procesu; trvalý import pro aplikaci následuje
až po úspěšném testu. Žádný zápis do browser profilu ani systémových balíčků.

Lokální testy: filtrování cookies, čtení WAL a omezení chybového výstupu.
Telefonní test byl původně zablokovaný kontrolou WAL a potom zámkem DB;
po doplnění soukromé kopie prošel, viz potvrzený výsledek výše.

```bash
ssh defaultuser@192.168.9.101 '.local/share/harbour-felismusic/dev-runtime/venv/bin/python3 -B -' < /home/michal/src/FelisMusic-SFOS/tools/probe_login.py
```

## Převzetí desktopové 1.0.1

Michal předal stav vydané verze `b9887b3` z `MiPal666/FelisMusic-Desktop`:
direct lokální audio i Cast (včetně skupiny Music a seeku), yt-dlp fallback
pro vlastní nahrávky a nepodporované případy, retry odmítnutého Cast LOAD
se zachováním pozice/pauzy. Podle předání ověřeno na openSUSE a Debianu.
Lokální checkout `/home/michal/src/FelisMusic` má odpovídající HEAD.

Do `python/felismusic/direct_audio.py` převzat nezměněný desktopový resolver;
původ a licence jsou v `python/UPSTREAM.md`. Nová telefonní vrstva
`python/felismusic/audio.py` připravuje lokální audio přes direct a potom
yt-dlp. Zrušení je samostatná výjimka `PreparationCancelled`: nezahajuje
fallback a uklízí i soubor vrácený těsně před zrušením. Částečné soubory
yt-dlp zůstávají v adresáři konkrétního požadavku a při chybě se uklidí.
Dokončený soubor vlastní volající. Rušení je kooperativní; probíhající
blokující síťová operace může doběhnout do svého timeoutu.

Rozhraní pro budoucí přihlášení předává `cookie_file` a `auth_headers` do
fallbacku. Telefonní přihlášení není implementováno a vlastní nahrávky
proto zatím nejsou na telefonu ověřeny. Cast integraci z desktopového
`cast_output.py` zatím nepřenášíme do telefonního přehrávače.

Ověření: 11 lokálních testů prošlo, včetně přímého úspěchu bez fallbacku,
selhání s fallbackem, předání auth parametrů a rušení před/během/po
stažení. Kopie resolveru je bajtově shodná s desktopovým zdrojem.
Nová telefonní vrstva zatím nemá vlastní síťový test na Jolle ani GUI;
další krok je její napojení do malé Silica aplikace a test na zařízení.

## Výsledek přímé cesty — 2026-11-04

Michal spustil `probe_direct.py --play` na Jolle. Oba pokusy pro
`ojvldIzbaMo` získaly a ověřily celé audio (4 132 005 bajtů, itag 140).

| Fáze | První pokus | Opakovaný pokus, stejná skladba |
| --- | ---: | ---: |
| Visitor ID | 0,08 s | znovu použité |
| PLAYER požadavek | 0,11 s | 0,11 s |
| Získání formátů včetně visitor ID | 0,20 s | 0,12 s |
| Přenos celého audia | 1,41 s | 0,15 s |
| Požadavek → soubor připraven | 1,61 s | 0,26 s |
| Požadavek → kladná pozice přehrávače | 2,22 s | 0,58 s |

První rozběh od startu skriptu nastal v +3,57 s včetně importu metadat.
Michal následně potvrdil slyšitelný zvuk v obou pokusech přímého testu.
Původní yt-dlp test měl slyšitelný zvuk také potvrzený.
Opakování stejné skladby není důkazem rychlosti přechodu
na jinou skladbu ani celé knihovny; přenos mohl těžit ze zahřátého spojení
a CDN. Příčinu rozdílu přenosových časů nemáme samostatně změřenou.

Architektonický směr: oddělený primární resolver přes přímý PLAYER,
yt-dlp jako záložní cesta, zachování datové logiky desktopu přes ytmusicapi.
Přednačítání další skladby a případná streamovací proxy navazují až na
ověřený resolver; plné stažení zatím zůstává ověřenou přehrávací cestou.
Další implementační krok: převést experiment do znovupoužitelného resolveru
s chybovými stavy a fallbackem, pak připojit minimální Silica aplikaci.

Připravený navazující test: `tools/probe_direct.py --play` (spouštět v
telefonním dev-runtime). Používá stejný videoId `ojvldIzbaMo`, dva nové
PLAYER požadavky v jednom procesu a metadata klienta visionOS z nainstalovaného
yt-dlp. Nepoužívá vyhledávání, extrakci yt-dlp, Deno ani cache hotových URL.
První pokus zahrnuje vytvoření visitor ID, druhý znovu používá visitor ID
a HTTPS spojení. API i audio používají IPv4. Stále stahuje celou skladbu
do dočasného souboru a volitelně přehrává 5 s na 30 % streamové hlasitosti;
ověřuje i skutečnou délku staženého audia. Chyba rychlé cesty je viditelná,
bez automatického návratu na yt-dlp. Jde o vlastní diagnostický skript podle
prozkoumaného protokolu, nikoli převzetí celého enginu FinTune.
Lokální kontroly nepředstavují síťový test na telefonu.

```bash
ssh defaultuser@192.168.9.101 '.local/share/harbour-felismusic/dev-runtime/venv/bin/python3 -B - --play' < /home/michal/src/FelisMusic-SFOS/tools/probe_direct.py
```

## Poznatek z FinTune — další směr ověření

Michal odkázal na https://github.com/sandstorm244/harbour-fintune při řešení
pomalého startu. Prohlédnutý stav `main`: commit
`eeda872f8f63a3e1381329736c1482ab0e6d588c`.

- `python/youfish.py`, `_resolve_uncached` (ř. 3480): před yt-dlp zkouší
  `_fast_player_data` přes vlastní `python/innertube.py`. Úspěšná rychlá cesta
  přeskočí yt-dlp, JS řešení a PO-token sidecar. Selhání vrací na yt-dlp.
- `innertube.py` používá malý PLAYER JSON požadavek přes opakovaně používaná
  HTTPS spojení; zvolený JS-less klient konfiguruje i podle dostupného yt-dlp.
  Ve zkoumaném stavu je výchozí klient visionOS. Jde o neoficiální API,
  jeho funkčnost na naší síti a skladbách je třeba ověřit.
- Záložní yt-dlp běží uvnitř Python procesu s klientem zachovaným pro každé
  pracovní vlákno a zapnutou diskovou cache. Náš test už yt-dlp importuje,
  takže úsporu proti spouštění samostatné binárky nelze počítat znovu.
- Cache celých výsledků respektuje expiraci URL; přednačtení další skladby
  běží na pozadí, souběžné požadavky na stejnou skladbu se spojují.
- Audio streamuje přes localhost proxy do C++ GStreamer přehrávače;
  proxy řeší HTTP hlavičky, částečné požadavky a obnovu URL. Má záložní
  audio formáty Opus/AAC. Nečeká na stažení celé skladby.
- README uvádí přibližně 0,2 s pro start skladby. Není to naše měření
  studeného startu ani záruka pro nepřipravenou skladbu.

Další ověření má porovnat přímou PLAYER cestu a yt-dlp se stejným videoId.
Ponechat ytmusicapi pro knihovnu a další ověřenou datovou logiku desktopu;
rychlou cestu zkoumat jako oddělený resolver s návratem na yt-dlp.
Nejdřív ověřit použitelnost URL skutečným stažením/přehráním, ne pouze
úspěšnou JSON odpovědí. Žádný kód FinTune zatím nebyl převzat.
Rozpracovaná úprava dvouskladbového testu kvůli výpadku nástroje nebyla
zapsána; `probe_track.py` stále měří jednu skladbu s vypnutou yt-dlp cache.

Zdroje v uvedeném commitu: `python/innertube.py`, `python/youfish.py`
(`_fast_player_data`, `_resolve_uncached`, `_inproc_ydl`, `prefetch_resolve`),
`qml/harbour-fintune.qml` (`prefetchNext`), `README.md`.

## Výchozí stav — 2026-11-04

Zdroj: `/home/michal/src/FelisMusic`, FelisMusic Desktop 1.0.0,
commit `73d670683110250f8353ce4fc5775780b691b77f`.
Desktop má vlastní vývojový projekt; změny pro telefon patří sem.

Tento projekt zatím obsahuje průzkum migrace a diagnostiku prostředí,
nikoli spustitelný přehrávač. Cílové zařízení: Jolla Phone 2026, aarch64.
Základní inventura telefonu byla ověřena výstupem od Michala; viz níže.
Na hostiteli je SDK v `/home/michal/SailfishOS`; mezi lokálními targety
je `SailfishOS-5.1.0.11-aarch64.default`. To není verze systému telefonu.

## Návrh rozdělení

| Oblast desktopu | Postup pro telefon |
| --- | --- |
| `desktop/Main.qml`, Qt Quick Controls / PySide6 | Nové nativní Silica stránky a cover. |
| `backend.py`, QObject a modely PySide6 | Nový adaptér; rozhraní zvolit po kontrole Pythonu a PyOtherSide. |
| `search.py`, knihovna, alba, playlisty, profily, stránkování | Převzít postupně datovou logiku a související regresní testy; ověřit verzi ytmusicapi. |
| `legacy_core.py` | Rozdělit potřebné části; import nyní vyžaduje i Cast a inicializuje GStreamer a dočasnou cache. |
| `login.py`, `AuthManager` | Nový způsob přihlášení; desktop používá izolovaný profil desktopového prohlížeče a extrakci cookies. |
| yt-dlp / získání audia | Nejdřív skutečný test na telefonu, včetně Pythonu a dostupného JavaScriptového runtime. |
| GStreamer přes PyGObject | Porovnat s nativním přehráváním přes Qt Multimedia; rozhodnout podle testu audia, seeku a systémového řízení zvuku. |
| `mpris.py` | Zachovat chování Play/Pause/Next/Previous a metadata; implementaci přizpůsobit novému adaptéru. |
| Cast discovery, cache a přepojování | Navazující etapa po ověření lokálního přehrávání. |

Preferovaný směr je Silica s nativním Qt launcherem a oddělenou Python
datovou vrstvou přes PyOtherSide. Balíček QML pluginu je na telefonu
potvrzený; propojení QML/Python ještě vyžaduje skutečný test aplikace.
Nevytvářet synchronní síťová volání v UI vlákně.

## Pořadí ověřitelných kroků

1. Zjistit prostředí telefonu (`tools/probe_device.py`) a dostupný build target.
2. Ověřit získání jedné skutečné YT Music skladby na telefonu. Zjistit,
   které verze Pythonu, yt-dlp, ytmusicapi a JS runtime lze provozovat.
   Případný import přihlašovacích údajů z desktopu je pouze vývojový
   prostředek; přihlášení pro běžného uživatele zůstává samostatný úkol.
3. Vytvořit malé instalovatelné RPM: Silica stránka, přehrání/pauza/stop,
   seek a čitelné chyby. Ověřit zvuk na zařízení a chování na pozadí.
4. Doplnit přihlášení, hledání a základní frontu; přebírat datové moduly
   jednotlivě podle kompatibility.
5. Doplnit knihovnu, alba, interprety, playlisty a rádio.
6. Doplnit cover, MPRIS a ověřit ovládání sluchátky, přerušení hovorem,
   zamknutí a změny sítě. Výstup při spuštění je vždy lokální zařízení.
7. Doplnit Cast a přepojování s frontou, pozicí a stavem pauzy.

Offline stahování a obnova fronty po restartu nejsou součástí prvního portu.
Angličtina jako zdrojový jazyk, čeština jako překlad, stejně jako u dalších
Felis aplikací. Funkční shodu s desktopem ověřovat průběžně na telefonu.

## Pracovní postup

- Před změnou funkční aplikace ji úplně zavřít, včetně coveru.
- Před úpravou vysvětlit chování a zamýšlený krok.
- Po úpravě uvést změněné soubory, důležité změny a rizika.
- Automatické testy umisťovat do `tests/`; ověřovat skutečné chování.
- Před commitem umožnit Michalovi vyzkoušení a schválení daného kroku.
- V tomto adresáři zatím není funkční Git repozitář; inicializaci bude
  potřeba provést v prostředí, které dovoluje zápis do `.git`.
- Do projektu ani logů neukládat cookies, tokeny nebo jiné přihlašovací údaje.

## Diagnostika telefonu

Na telefonu spusť `python3` se skriptem `tools/probe_device.py`.
Skript neprovádí přihlášení, síťové požadavky ani instalace a nic nezapisuje.
Vypisuje verze, přítomnost modulů, cesty k runtime a relevantní RPM.
Přítomnost modulu sama o sobě nepotvrzuje funkční import nebo kompatibilitu.

### Výsledky telefonu — 2026-11-04

- Připojení: `defaultuser@192.168.9.101` (alias `jolla`), SSH klíčem.
  Síť je ve Work sandboxu blokována (`socket: Operation not permitted`);
  vzdálené příkazy spouští Michal ve svém terminálu.
- aarch64, Python 3.11.17, Qt Quick 5.6.3, Qt Multimedia 5.6.2.
- PyOtherSide QML plugin 1.5.9 je nainstalovaný. Neúspěšné vyhledání
  `pyotherside` ze samostatného Pythonu nepotvrzuje závadu QML pluginu.
- GStreamer 1.26.11 včetně libav a sady pluginů; modul `gi` nalezený,
  ale import Gst a konkrétní přehrávací elementy zatím neověřeny.
- `ytmusicapi`, `yt_dlp`, `requests` ani `dbus` nejsou nalezené v systémovém
  Pythonu. Deno, Node ani QuickJS nejsou nalezené v PATH.
- Navazující kontrola `tools/probe_audio_environment.py` ověří import Gst,
  elementy pro audio, Python instalační nástroje a lokální TLS konfiguraci.
  Nepřehrává zvuk, neinstaluje balíčky a neprovádí síťové požadavky.
- Nejbližší brána: připravit oddělené závislosti pro zkoušku extrakce audia;
  rozhodnout podle skutečného testu, ne podle pouhé přítomnosti RPM.

### Ověření audia a příprava runtime

Druhá diagnostika na telefonu potvrdila import Gst 1.26.11 a elementy
`playbin`, `pulsesink`, `souphttpsrc`, `uridecodebin`, `avdec_aac`, `opusdec`,
`vorbisdec`, `qtdemux` a `matroskademux`. `faad` není přítomný; AAC má
alternativní dekodér `avdec_aac`. Skutečný poslech a seek dosud neověřeny.
Python má `venv`, `ensurepip`, TLS i systémové certifikáty, ale nemá pip.

`tools/setup_device_runtime.py` připravuje výhradně uživatelský vývojový
adresář `~/.local/share/harbour-felismusic/dev-runtime`:

- Deno 2.9.0 (verze z Kočičky), oficiální Linux ARM64 ZIP a kontrola SHA-256
  z odpovídajícího `.sha256sum`; ověřit spuštění před instalací knihoven.
- Venv s přístupem k systémovému GI; yt-dlp 2026.10.26 s `default` extras
  (včetně EJS), ytmusicapi 1.12.3. Verze odpovídají desktopovému prostředí.
- pip povoluje pouze binární distribuce, žádnou kompilaci na telefonu.
- Závislosti extras zatím řeší pip; přesné nainstalované hlavní verze se
  zaznamenají do `runtime-info.json`. Toto ještě není zamčený release build.
- Bez roota, bez změn systémových balíčků a bez přihlašovacích údajů.
  Stahuje z GitHub Releases a PyPI. Instalační test na telefonu teprve následuje.

Spuštění z Kočičky:

```bash
ssh defaultuser@192.168.9.101 python3 -B < /home/michal/src/FelisMusic-SFOS/tools/setup_device_runtime.py
```

Referenční dokumentace:
- https://docs.deno.com/runtime/getting_started/installation/
- https://github.com/yt-dlp/yt-dlp/wiki/EJS

### Runtime potvrzený na telefonu

Michalův výstup potvrdil funkční Deno 2.9.0 pro aarch64 a úspěšnou
instalaci/importy yt-dlp 2026.10.26, EJS 0.8.0, ytmusicapi 1.12.3,
requests 2.34.2 a Gst 1.26.11 v odděleném runtime. Instalátor zapisuje
do uvedeného vývojového adresáře; pip může využít i `~/.cache/pip`.
Systémové RPM neměnil. Účet ani přihlášení zatím nebyly použity.

`tools/probe_track.py` je další telefonní test: anonymní hledání,
stažení jedné skladby a volitelně 15 sekund poslechu přes GStreamer.
Výchozí dotaz je `Depeche Mode Enjoy the Silence`, měnitelný přes `--query`.
Používá přímou cestu k Deno a stejnou preferenci audio formátu jako desktop.
Dočasný soubor uklízí i při Python výjimce; při násilném ukončení procesu
nebo vypnutí telefonu může zůstat v `dev-runtime/probe-cache`.
Bez `--play` pouze stáhne a smaže soubor. Test přehrávání nastavuje hlasitost
svého streamu na 30 %, systémovou hlasitost ani routing nepřepíná.
Slyšitelný zvuk musí potvrdit Michal; postupující pozice sama není důkazem.

První test na telefonu prošel: Michal potvrdil slyšitelný poslech skladby
`ojvldIzbaMo`, staženo 4 132 005 bajtů, m4a/AAC. Před přehráváním ale bylo
velmi dlouhé čekání. Původní hláška spojovala extrakci a stažení, proto
z ní nelze určit příčinu. Varování o DASH m4a v tomto testu přehrání
nezablokovalo; zprávy droid-hybris také nezabránily slyšitelnému zvuku.

Navazující verze testu odděluje měření hledání, extrakce YouTube/JS,
výběru formátu a přenosu, prvních dat a rozběhu přehrávání. Zachovává
původní preferenci formátů a vypnutou yt-dlp cache pro srovnatelný základ.
Příčinu čekání zatím nepřisuzujeme konkrétní fázi. Celá skladba se stále
stahuje před poslechem; rychlý start, streaming a prefetch zatím neověřeny.

Druhý výstup: hledání 1,19 s, inicializace yt-dlp + extrakce/JS 6,48 s,
výběr formátu a přenos 1,02 s (asi 3,9 MiB/s), rozběh audia 0,72 s.
Michal pozoroval zhruba 20 s do zvuku, takže tato dílčí měření nepokrývají
celé čekání. Úvodní importy nebyly zahrnuté; jejich podíl zatím neznáme.
Další verze přidává časovou osu `[+... s]` od prvního příkazu v Pythonu,
měří importy ytmusicapi/yt-dlp/GI a odděluje vytvoření klienta od extrakce.
`TOTAL START TO PLAYBACK` zahrnuje všechny tyto fáze, ale nezahrnuje SSH
připojení ani start interpretu před spuštěním skriptu. Měří první kladnou
pozici přehrávače, nikoli hardwarově změřený okamžik slyšitelného zvuku.

```bash
ssh defaultuser@192.168.9.101 '.local/share/harbour-felismusic/dev-runtime/venv/bin/python3 -B - --play' < /home/michal/src/FelisMusic-SFOS/tools/probe_track.py
```
