# FelisMusic pro Sailfish OS

Desktopová implementace `/home/michal/src/FelisMusic` je referencí pro chování
aplikace. Před návrhem nebo implementací další funkce přečti příslušný desktopový
kód a jeho testy. Nevymýšlej znovu již vyřešenou logiku a nečekej, až na ni Michal
upozorní. Orientační mapa je v [DESKTOP_REFERENCE.md](DESKTOP_REFERENCE.md).

Přebíráme význam akcí, datové vazby a ověřené ochrany. Rozložení a způsob ovládání
přizpůsobujeme Sailfish Silica a telefonu; desktopové GUI není vizuální předloha
ke kopírování. Odchylku v chování výslovně popiš, nepovažuj ji automaticky za
ekvivalent desktopového řešení.

Mapa je orientační záznam, nikoli náhrada aktuálního zdrojového kódu. Pokud
desktopové checkout není dostupný, uveď tuto skutečnost. Rozlišuj implementaci,
automatické ověření a Michalův skutečný test na telefonu.

Při změně nabídky zkontroluj mezery mezi sousedními skupinami akcí ve všech
dotčených stavech. Mezeru zobrazuj jen tehdy, když jsou viditelné obě skupiny.

Pro rozbalovací volby respektuj výřez JP2026. Ověřené řešení z buildu 66
je od 68 ve společném InlineChoice.qml, použitém v SearchPage.qml:
ValueButton + ContextMenu v hostiteli, který se zvětší
o výšku nabídky, a viewport s bezpečnými okraji ze Screen.topCutout podle
orientace. Nabídka se rozbaluje pod ovládacím prvkem bez nové stránky.
Sjednocení starších výběrových stránek (např. řazení/sekce interpreta)
Michal odložil až na závěrečnou kontrolu UI; nemigrovat je nyní hromadně.

Michal v 69 výslovně požádal převést sekce detailu interpreta na InlineChoice
podle Hledání. ContentPage tento vzor sdílí i s profilem, včetně bezpečných
okrajů viewportu. Ostatní starší výběry (např. řazení) zůstávají odložené.

Při revizi UI v 94 Michal výslovně požádal sjednotit volby z pulldown,
které otevíraly jen další menu, na rozbalovací nabídku bez nové stránky.
Řazení v LibraryPage/CatalogPage/ContentPage nyní používá InlineChoice.
ListView.header je vlastní komponentový kontext: zvenčí přistupuj k ovládání
či souhrnu přes list.headerItem a explicitní metodu/vlastnost záhlaví, nikoli
přímo přes id jeho potomka. Odložené polohování záhlaví nesmí běžet při
neaktivní/rušené stránce. Tečky playlistů patří do seznamu Playlisty, úplně vpravo na konci řádku
stejně jako u skladeb (Michal upřesnil po testu 94).

Po nativním backtrace v 94 má BrowseMenu od 95 čistě datový actionLayout.
Mezery nesmí číst visible/height nebo jiné vlastnosti sousedních MenuItem ani
uchovávat jejich QObject reference. Logická dostupnost vychází z příznaků menu,
ne z efektivní viditelnosti potomků při zavírání/rušení nativního pulldownu.
Původní pure-virtual pád musí potvrdit telefonní test; host Qt5 test není Silica.

95 pád na telefonu neodstranil. GDB se symboly ukázal ModelNodeMetaObject
inicializovaný během rušení QQmlBinding (role duration). Od 96 je
playlistSnapshot() pole prostých kopií z playlistViewItems, nikoli výsledek
ListModel.get(). get() čte pouze imperativní refresh po změně modelu. Při novém
způsobu mutace playlistResults vždy obnov cache; při clear ji vyprázdni.
Do zobrazení ani do funkcí volaných z QML bindingů nevracej živé get() objekty.
Zachovej playlistVideoId/setVideoId, duplicity se rozlišují podle výskytu.

Při kontrole designu 103 Michal upřesnil společné pravidlo pulldownu:
shora nejprve Zvukový výstup, pak Obnovit (pokud existuje), pak ostatní akce.
V seznamu Alb a detailu alba jsou mezery mezi viditelnými položkami stejné,
také při výběru skladeb. Další stránky sjednocovat při jejich domluvené revizi.
