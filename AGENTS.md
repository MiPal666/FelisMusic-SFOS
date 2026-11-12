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
