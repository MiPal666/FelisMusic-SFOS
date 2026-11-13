# Desktop jako reference pro Sailfish

Prohlédnuto 2026-11-06 proti lokálnímu checkoutu `/home/michal/src/FelisMusic`.
`desktop/main.py` uvádí verzi **1.0.1**. Tato mapa zachycuje nalezenou implementaci,
nikoli příslib, že jsou všechny funkce už přeneseny do SFOS. Před dalším krokem
ověřit příslušné funkce v aktuálním desktopovém kódu a související testy.

## Kde začít

Níže uvedené cesty jsou relativní k desktopovému checkoutu, pokud není výslovně
uvedeno SFOS.

| Oblast | Zdroj |
| --- | --- |
| Vstup, verze, Qt a jazyk | `desktop/main.py`, `desktop/felismusic_gui/i18n.py` |
| Navigace, společné seznamy a nabídky | `desktop/Main.qml` |
| Propojení GUI, dat, akcí a přehrávání | `desktop/felismusic_gui/backend.py`, třída `BackendBridge` |
| Jádro fronty, audio a pomocné API funkce | `desktop/felismusic_gui/legacy_core.py` |
| Stránkované zdroje | `desktop/felismusic_gui/paging.py` |
| Oprava filtrovaného hledání knihovny | `desktop/felismusic_gui/search.py` |
| Profily uživatelů a jejich obsah | `desktop/felismusic_gui/profiles.py` |
| Knihovní ovládání alba / cizího playlistu | `desktop/felismusic_gui/album_library.py`, `playlist_library.py` |
| Nahrané soubory a navigace jejich interpretů | `desktop/felismusic_gui/uploads.py` a příslušné větve backendu |
| Odkazy na veřejné entity | `desktop/felismusic_gui/public_links.py` |
| Přímé audio | `desktop/felismusic_gui/direct_audio.py` |
| Cast | `cast_output.py`, `cast_discovery.py`, `cast_streams.py` ve stejném balíku |
| Přihlášení a systémové ovládání | `login.py`, `mpris.py` ve stejném balíku |
| Síťové chyby a diagnostika | `network_errors.py`, `diagnostics.py` ve stejném balíku |

`PLAN.md` a `STATUS.md` obsahují historii rozhodnutí a ručních ověření. Některé
starší odstavce jsou překonané; pro skutečné chování rozhoduje aktuální kód.
Funkce existující pouze v `legacy_core.py` nemusí být zapojená v desktopovém GUI.
Například CLI má ukládání/obnovu poslechu, ale v desktopovém backendu nebylo při
tomto průchodu nalezeno její zapojení; nepovažovat ji za hotovou GUI funkci.

## Navigace a zdroje

`Main.qml`: `pageSelected`, `navigationContext`, `capturePlaybackContext`,
`restoreTrackNavigation`, `selectLibrarySection`, `openUploads`.

Hlavní destinace: Hledat, Knihovna, Oblíbená hudba, Historie, Mixy pro vás, Fronta.
Knihovna rozlišuje playlisty, skladby, alba, interprety, profily, podcasty a tři
kategorie Nahrané. Výchozí pořadí playlistů je samostatná volba YTM; jiné knihovní
kategorie používají explicitní podporované řazení, například `recently_added`.
Oblíbené se při vstupu obnovují, aby odpovídaly provedeným změnám hodnocení.

Backend uchovává samostatné prohlížecí modely, snapshoty původu přehrávání a
historii detailů. Důležité funkce: `setPlaybackSourceContext`,
`restorePlayingSource`, `_make_origin`, `openTrackTarget`, `openDetailItem`,
`backDetail`. Prohlížení jiného zdroje nemá přepsat rozehranou frontu. Návrat na
zdroj musí respektovat původní sekci, řazení a konkrétní výskyt skladby.

Testy: `test_source_marker.py`, `test_online_navigation.py`, `test_artist.py`,
`test_upload_navigation.py`, `test_upload_album_links.py`.

## Co přesně znamenají jednotlivé seznamy

| Zdroj | Desktopová implementace a pravidlo |
| --- | --- |
| Knihovní skladby | `loadLibrarySection("songs", ...)` → `_load_upload_songs` s `LibrarySongPages`; název společného helperu neznamená, že jde o uploads. Čte `get_library_songs`. |
| Oblíbená hudba | `loadLiked` → `PlaylistPages("LM", liked=True)`. Samostatný zdroj, není totožný s knihovními skladbami. |
| Historie | `loadHistory` → `get_history`, normalizace přes `_track`. |
| Mixy pro vás | `loadMixes` → `get_home`, filtr `core.is_personalized_mix_item`, identifikace přes `playlist_id_from_item`, odstranění duplicitních ID. |
| Finální playlist | `loadPlaylistTracks` → `PlaylistPages`; pokračování přes přesný serverový token. |
| Dynamický mix | Větev `_is_dynamic_playlist`, `WatchPages`, `_maybe_refill_dynamic_mix`; nezaměňovat s konečným playlistem. |
| Album | `openLibraryItem` → `load_catalog_album`; zachovat `audioPlaylistId`, metadata hlavičky a explicitní ovládání knihovny. |
| Interpret | Sekce a song scopes, `selectArtistSection`, `selectArtistSongScope`, `setArtistOrder`. `MPLAUC…` označuje přesný knihovní zdroj; jeho nahrazení `UC…` by změnilo význam na katalog. |
| Profily | `load_library_profiles` čte serverem vydaný filtr z knihovní landing stránky; neskládat ručně parametry a nezaměnit s podcastovými kanály. |
| Nahrané | Vlastní typy `upload_song`, `upload_album`, `upload_artist`, vlastní API a identifikátory; uchovat odlišnou navigaci a dostupné akce. |

Testy: `test_library_songs.py`, `test_library_song_pages.py`,
`test_liked_paging.py`, `test_library_artist.py`, `test_dynamic_mix.py`,
`test_profiles.py`, `test_upload_order.py`, `test_upload_actions.py`.

## Postupné načítání

`paging.py`: `PlaylistPages`, `WatchPages`, `LibrarySongPages`, `UploadSongPages`,
`LibraryArtistSongPages`. První odpověď se zachytává na mělké kopii API klienta;
sdílený klient se nepřepisuje. Instalovaný parser zpracuje první stránku,
pokračování pracuje s přesným tokenem. Prázdná mezistránka s pokračováním není
konec. Opakovaný token je chyba.

Backend: `_read_liked_page`, `_apply_liked_page`, `_extend_liked_queue`,
`_read_upload_songs_page`, `_apply_upload_songs_page`, `_schedule_playlist_page`,
`_apply_playlist_page`, `_after_stream_append`, `_active_queue_stream`.
Revisions oddělují staré odpovědi od aktuálního zdroje a hrající fronty.

Rozlišuje se loading, complete, error a čekání na další skladby. Načtený prefix
je možné přehrát; chyba pokračování prefix ponechá a označí jej jako neúplný.
Doplnění nesmí restartovat audio, ztratit duplicity ani obnovit přehrávání po
Stop. Desktop odkládá operace vyžadující celou kolekci, včetně zamíchání celé
fronty, hromadného vložení a některých úprav, dokud není seznam kompletní.
Celkové řazení některých seznamů se použije až po dočtení.

Testy: `test_paging.py`, `test_playlist_paging.py`, `test_liked_paging.py`,
`test_library_song_pages.py`, `test_upload_paging.py`.

SFOS 24 přebírá základní stránkování a vazbu na frontu. Záměrné rozdíly nynějšího
portu: navíc stránkuje přehledy knihovny; ruční vložení skladby odpojí další
doplňování původního zdroje; shuffle je přepínač vlastního pořadí SFOS. Není to
úplná shoda všech desktopových streamových akcí. Alba/singly interpreta stále
používají původní úplné čtení. Tyto rozdíly při dalších úpravách nezamlčet.

## Skladba a její společná nabídka

`Main.qml`: společný `trackContextMenu`, samostatné menu hodnocení a výběr
interpreta. Backend: `enqueueFrom`, `startRadioFrom`, `trackInfoFrom`,
`openTrackTarget`, `openUploadTrackTarget`, `publicLinkFrom`, `rateTrackFrom`,
`prepareSongLibrary`, `changeSongLibrary`, `openPlaylistSave`.

Dostupné akce podle typu/kontextu: jako další, na konec, přidat do playlistu,
spustit mix, otevřít album/interpreta, informace, kopírovat/otevřít veřejný odkaz,
hodnocení, přesun/odebrání ve frontě nebo vlastním playlistu a změna knihovny.
Více interpretů má výběr skutečných ID včetně hostů; nevyrábět cíle jen ze jmen.
Aktuální otevřený cíl se může vynechat, ostatní hostující interpret musí zůstat.

Testy: `test_enqueue.py`, `test_artist.py`, `test_track_info.py`,
`test_track_rating.py`, `test_song_library.py`, `test_public_links.py`.

## Výběr skladeb napříč kolekcemi – kontrola 2026-11-11

Znovu porovnáno s desktopem 1.0.1 po ověření SFOS 0.1.0-54 na telefonu.
Srovnání doplněno o implementaci SFOS 55, která čeká na telefonní ověření.
Při této kontrole byl čten aktuální kód a související testy. Testy desktopu
se v rámci této kontroly nespouštěly.

Desktop sdílí výběr přes zdroje `library`, `liked`, `history`, `search`,
`detail` a `playing`. Rozhoduje přítomnost `videoId` v konkrétním řádku.
Karty alb, interpretů, profilů a playlistů bez `videoId` slouží k otevření
obsahu. Samotná karta se do výběru skladeb nezařadí.

| Obsah | Desktop | SFOS 55 |
| --- | --- | --- |
| Knihovní skladby, Oblíbená hudba, Historie | Společný výběr a akce skladeb. | Dostupné od 52. |
| Hledání skladeb/videí | Výběr přehratelných řádků i mezi jinými typy výsledků. | Výběr skladeb od 54 a videí od 67; v 68 i smíšené výsledky včetně nahraných a epizod (jen podporované akce). |
| Konečný vlastní/cizí playlist | Výběr po úplném načtení; vlastní playlist navíc hromadné odebrání. | Dostupné, hromadné odebrání od 48. |
| Album a skladby interpreta | Výběr ze skladeb alba nebo aktuální sekce interpreta. | Album od 50, interpret od 51. |
| Dynamický mix, včetně Mixů pro vás | Načtený náhled má `detailComplete=True`; výběr pracuje s náhledem. | Implementováno v 55. |
| Fronta, včetně fronty mixu | Výběr z aktuálního pořadí fronty. | Implementováno v 55, včetně shuffle. |
| Nahrané skladby, nahrané album/interpret | Stejné akce, zachování typu `upload_song`. | Sekce a jejich akce implementovány v 71, čekají na telefonní test. |
| Videa na profilu | Výběr z řádků videí; playlist na profilu se nejdřív otevře. | Knihovní vstup a cache sekcí implementovány v 72; čeká na telefonní test. |
| Podcasty a epizody | Řádky s `videoId` lze vybrat a vložit do fronty. Uložení závisí na skutečném typu řádku. | Knihovní vstup implementován v 72; endpointy detailů od 68. |

Společné hromadné akce v `Main.qml/selectedActionsMenu` jsou Přehrát jako
další, Přidat na konec fronty a Přidat do playlistu. Uložení podporuje
typy `song`, `video`, `upload_song` a prázdný výchozí typ, vždy s `videoId`.
Explicitní typ `episode` tímto filtrem neprojde. Vlastní playlist navíc nabízí
Odebrat vybrané z playlistu podle přesných `setVideoId`.

Přesuny ve frontě/playlistu, odebrání z fronty, hodnocení, informace, navigace
na album/interpreta a spuštění mixu jsou v kontextové nabídce akcemi jednoho
řádku. Při více označených řádcích se tyto jednotlivé akce skryjí.
Desktop nenabízí hromadné odebrání z fronty ani hromadné přesouvání řádků.

Pravidla, která musí přenos zachovat:

- Ctrl+klik přepíná výskyty, Shift vybírá rozsah, Ctrl+A všechny řádky
  s `videoId`. Duplicity stejné skladby jsou samostatné výskyty.
- Označení nespouští přehrávání. Dvojklik nebo Enter přehraje zvolený řádek.
- Výsledné položky mají pořadí zdrojového seznamu. Při vkládání z fronty
  se všechny položky zachytí před první změnou cílového modelu.
- U konečných postupně načítaných seznamů hromadné akce čekají na úplnost.
  Dynamický mix je zvláštní případ: pracuje se s aktuálním náhledem.
  Zdroj `playing` pracuje s aktuálně načtenou frontou.
- `modelReset`, `rowsInserted`, `rowsRemoved` a `rowsMoved` ruší výběr
  daného zdroje. Aktualizace hodnocení přes `dataChanged` jej zachová.
- Potvrzené vložení do fronty nebo ověřené uložení do playlistu ruší původní
  výběr. Pozdní výsledek ukládání nesmí zrušit novější výběr.
- SFOS zatím nabízí ruční označování. Ekvivalent Vybrat vše zbývá.
- SFOS při odebrání z playlistu zachovává rozehranou frontu jako samostatnou
  kopii. Desktop synchronizuje navázané výskyty a hrající položku řeší po dohrání.

Zdroj: `BackendBridge._source_model`, `selectTrack`, `selectAllTracks`,
`_source_complete`, `detailComplete`, `openSelectedPlaylistSave`,
`enqueueSelection`, `_enqueue_items`, `selectionCanRemovePlaylist`
a `Main.qml/TrackDelegate`, `TrackListView`, `selectedActionsMenu`.
Testy: `test_multiselect.py`, `test_playlist_paging.py`,
`test_dynamic_mix.py`, `test_playlist_remove_selection.py`,
`test_upload_actions.py`, `test_podcast_details.py`.

## Hodnocení, knihovna a odběr jsou různé operace

`rateTrackFrom` / `toggleRating`: LIKE, DISLIKE, INDIFFERENT; aktualizace
odpovídajících zobrazení a ochrana výsledku před přeskočením na jinou skladbu.

`prepareSongLibrary`: samostatný autentizovaný čtecí klient a request ID pro
otevřenou nabídku; pomalé zjišťování stavu neblokuje mix ani hlavní API práci.
`changeSongLibrary` používá skutečné `feedbackTokens` a ověřuje stav po zápisu.
Není to like/unlike. Odebrání z knihovny nemá odebrat skladbu z rozehrané fronty.

`changeAlbumLibrary` a `changePlaylistLibrary` pracují s explicitním ovládáním
z hlavičky API a cílovým playlist ID. U cizího playlistu jde o uložení do knihovny,
nikoli smazání vlastní kolekce. `changeArtistSubscription` je odběr interpreta
přes `subscribe_artist` / `unsubscribe_artists` a ověření čerstvého stavu.

Testy: `test_song_library.py`, `test_album_library.py`,
`test_playlist_library.py`, `test_artist_subscription.py`, `test_track_rating.py`.

## Playlisty a zápisy

Backend: `beginEmptyPlaylist`, `createEmptyPlaylist`, `openPlaylistSave`,
`openSelectedPlaylistSave`, `openCollectionPlaylistSave`, `_save_playlist_song`,
`openPlaylistEdit`, `savePlaylistEdit`, `moveDetailPlaylistItem`,
`removeDetailPlaylistItem`, `removeSelectedPlaylistItems`, `openPlaylistDelete`,
`confirmPlaylistDelete`, `recheckPlaylistDelete`, `recheckPlaylistSave`.

Vytvoření dovoluje prázdný playlist i playlist se skladbami; privacy PRIVATE,
UNLISTED, PUBLIC. Výběr cíle pro přidání filtruje vlastní upravitelné playlisty.
Duplicity se standardně vynechávají; přidání dalšího výskytu je explicitní volba.
Po síťově nejistém zápisu se automaticky neopakuje mutace; opakuje se ověření
čtením. Potvrzený zápis a úspěšné následné načtení jsou samostatné stavy.

Přesuny a odstranění používají **setVideoId konkrétního výskytu**, ne samotné
videoId ani nestabilní řádkový index. Před zápisem se znovu ověřuje vlastnictví a
obsah. Vazba `_guiPlaylistBinding` umožňuje promítnout změnu do správného výskytu
v rozehrané frontě bez nechtěného přerušení audia. Smazání vlastního playlistu a
odebrání cizího playlistu z knihovny jsou rozdílné akce.

Testy: `test_empty_playlist.py`, `test_playlist_save.py`, `test_playlist_edit.py`,
`test_playlist_move.py`, `test_playlist_remove.py`,
`test_playlist_remove_selection.py`, `test_playlist_delete.py`.

## Fronta, náhodné pořadí a mix

| Akce | Chování / reference |
| --- | --- |
| Přehrát ze seznamu | `playFrom`; snapshot zdroje, konkrétní počáteční výskyt, nové přehrávání. |
| Jako další / na konec | `_enqueue_items`; vlastní kopie vybraných položek a jejich původu, zachovat rozehrané audio. Celá kolekce čeká na dokončení načítání. |
| Změnit rozehranou frontu | `moveQueueItem`, `removeQueueItem`; upravuje poslech, nikoli zdrojový playlist. Hrající/pozastavený výskyt může být označen k odebrání po dohrání. |
| Zamíchat rozehranou frontu | `shuffleQueue`, `_apply_queue_shuffle`; aktuální výskyt pokračuje, ostatní se zamíchají kolem zachované identity, prefetch se přepočítá. |
| Náhodně z kolekce | `shuffleDetail`, `startLikedPlayback("shuffle")`, `startArtistPlayback("shuffle")`; nová fronta z načtených výskytů, ne náhodně vybrané související písně. |
| Mix skladby | `startRadioFrom`; seed je konkrétní skladba. |
| Mix alba/playlistu | `startCollectionRadio`; seed je kolekce `RDAMPL…`; album dodává `audioPlaylistId`, nikoli MPRE browse ID ani první skladbu alba. |
| Mix interpreta | `startArtistPlayback("radio")`; používá serverové radio ID interpreta. Nahraný interpret má samostatné `startUploadArtistMix`. |
| Mix oblíbených | `startLikedPlayback("radio")`; používá `RDAMPLLL`. |
| Opakování | `cycleRepeat`, jádro `cycle_repeat_mode`; off/all/one. Nová generovaná fronta resetuje repeat, změna režimu sama nespouští poslech. |
| Doplňování rádia | `_maybe_refill_radio`, `_apply_radio_refill`, `core.unique_new_radio_tracks`; doporučení se deduplikují, běžné playlistové výskyty nikoli. |

Mixy doporučení, konečné seznamy a dynamické watch continuations nejsou jedna
datová struktura s totožnými pravidly. Nepředstírat mix celé kolekce spuštěním
rádia první skladby. `_guiOrigin` uchovává zdroj/navigaci, `_guiManualEnqueue`
ruční vložení, `_guiRemoveAfterPlayback` odložené odebrání konkrétního výskytu.

Testy: `test_queue.py`, `test_queue_move.py`, `test_queue_remove.py`,
`test_queue_shuffle.py`, `test_playlist_shuffle.py`, `test_collection_radio.py`,
`test_artist_playback.py`, `test_radio_refill.py`, `test_repeat.py`,
`test_playlist_enqueue.py`, `test_album_enqueue.py`, `test_multiselect.py`.

## Hledání

Backend `search(query, mode, scope)` rozlišuje katalog, knihovnu a nahrané.
Katalog má typové filtry skladeb/videí/alb/interpretů/playlistů/profilů/podcastů/
epizod. Knihovna podporuje all/songs/albums/artists; uploads nesmí kombinovat
scope s filter. `search.py` opravuje serverem vybranou záložku filtrované
knihovny na kopii klienta při zachování původního parseru a pokračování.

Skutečný prázdný výsledek je prázdný seznam, není to síťová chyba. Typ výsledku
určuje `openSearchResult`; ID nahraných alb/interpretů mohou být rozhodující i
při chybějícím resultType. Neodvozovat všechny výsledky jako skladby.

Testy: `test_search_scope.py`, `test_library_search.py`,
`test_online_navigation.py`, `test_upload_navigation.py`.

## Audio, souběh, účet a systém

Backend má oddělený API executor, sériový playback executor a samostatný probe
pro knihovní nabídku. Qt výsledky se aplikují podle generation/revision a vazby
na konkrétní frontu/výstup; pozdní výsledek nesmí přepsat novou volbu ani Stop.

Lokální audio: `core.get_local_audio_source`, přímý download přes
`direct_audio.py`, autentizovaný yt-dlp fallback, lokální seekovatelný soubor a
cache. `_next_prefetch_id` / `_prefetch_next_track` připravují skutečného
následníka podle aktuálního poslechu. Není to garantované gapless přehrávání.

Cast: `get_audio_stream`, `CastStreamCache`, `_prefetch_cast_stream` a ovladače
výstupů; pracuje s URL, nikoli s lokálním audio souborem telefonu. Přepnutí,
ztráta spojení a opožděné příkazy mají vlastní ochrany. SFOS 82 přidává
Qt-free cast_discovery/cast_transport/cast a nativní OutputControl/OutputsPage;
fronta i Amber.Mpris používají tentýž aktivní výstup. Automatické testy pokrývají
přepnutí/rollback/rušení/ztrátu/volume; skutečné přijímače a fyzická tlačítka Jolly
zatím ověřeny nejsou. Desktopový Qt6/GStreamer se do mobilu nepřenáší.

Přihlášení: `LoginCandidate` ověří kandidátní credentials přes API a teprve pak
je zveřejní. `AuthManager` v jádru řeší izolovaný browser profil. SFOS používá
vlastní Sailfish WebView a SessionStore; zachovat význam ověření účtu, ne
kopírovat desktopové spouštění externích prohlížečů. Úprava přihlašovací stránky
zůstává podle Michalova rozhodnutí odložená.

`mpris.py` převádí systémové Play/Pause/Stop/Next/Previous/Seek/Volume na existující
backend a publikuje metadata. Pro mobilní systémové ovládání nejprve vyhodnotit
tento kontrakt, pak zvolit odpovídající implementaci SFOS.

Testy: `test_prefetch.py`, `test_direct_audio.py`, `test_direct_cast.py`,
`test_cast_output.py`, `test_cast_return.py`, `test_login.py`, `test_mpris.py`.

## Jak pokračovat v portu

1. Vybrat malou funkční oblast a přečíst její aktuální desktopový kód a testy.
2. Popsat chování pro telefon včetně stavů loading/empty/error a dostupnosti akcí.
3. Převzít logiku/datové vazby; nativní navigaci a ovladače navrhnout pro Silica.
4. Ověřit relevantní regrese a nechat Michala otestovat skutečný telefon.

Funkční mezery pro další plán: Historie a Mixy pro vás; širší filtry hledání;
hodnocení a změny knihovny/odběrů; akce celých kolekcí; vytváření a úpravy
playlistů; přesuny/odebírání ve frontě; profily, podcasty a nahrané. Toto není
automatická objednávka na všechny tyto změny najednou ani důvod přidat další build
během testování 24.

## SFOS hledání – přenos 68

`searching.py`/`search_details.py` převádějí stejné typy, scopes a endpointy.
`search_adapter.py`, `profiles.py`, `uploads.py` jsou převzaty z desktopu;
odpovídající parserové regrese jsou v `tests/test_search_*`.
UI používá společný typovaný model a InlineChoice z mobilního vzoru 66.
Profily jsou nyní dostupné přes hledání, knihovní vstup zatím není zapojen.
Generické podcastové API řádky ponechávají desktopový typ song; explicitní
episode má omezené akce. Sdílení veřejných odkazů zůstává samostatným blokem.

## SFOS mixy a přímé náhodné spuštění – blok 70

`artist_metadata` zachovává radioId a dostupnost veřejných skladeb odděleně.
`Controller.load_artist_mix` používá totéž playlistId/limit jako desktopové
`core.artist_action_queue` v režimu radio. Mix Oblíbených jde přes RDAMPLLL
s autentizací. `load_artist_shuffle` z jiné sekce načte veřejné UC skladby,
ikoli knihovní MPLA výběr; seřazené výskyty předá místnímu shuffle.
Na aktuálních kompletních veřejných Skladbách interpreta, Oblíbených a knihovních
Skladbách se opakuje existující místní shuffleCollection bez API.
Rozdílem je líné načítání SFOS sekcí a stávající přepínač shuffle fronty,
ne význam mixu nebo výběru skladeb. Nové akce jsou v BrowseMenu; původní
výběrové a playlistové akce se nemění. Regrese: test_source_playback.py.

## SFOS Nahrané – blok 71

UploadSongPages je převzatý přímo z desktopového paging.py, spolu s čistými
regresemi test_upload_song_pages.py (SFOS test_upload_song_parser.py).
LibraryCollectionPages přidává odpovídající privátní alba/interprety a zachovává
upstream parser, body/order i cursor. CatalogPage sdílí rozcestník Nahraných,
InlineChoice a hromadné akce. Soukromý mix interpreta odpovídá desktopovému
startUploadArtistMix: konečný WatchPages bez shuffle nebo katalogového refillu,
včetně duplicit a pokračování po ručním vložení do fronty. SFOS používá
samostatně vlastněnou upload_mix čtečku; playlistové/přehrávací původy stále
nejsou úplnou kopií desktopového navigačního grafu. Další regrese:
test_upload_section.py a rozšířené test_navigation/paging/menu_geometry.

## SFOS Profily/Podcasty – blok 72

`profiles.library_profile_pages` vyčleňuje postupné dávky z převzaté desktopové
funkce při zachování přesného filtru, params, validace typu a cursorů.
`load_library_profiles` zůstává kompatibilní kompletní obálka. CatalogPage
podporuje lokální řazení profilů po dávkách; podcasty mají vlastní API a grid
parser. ContentPage uchovává dvě profilové sekce/requesty bez opakovaného
stahování, navazující ruční pokračování a retry. SE/RDPN jsou osobní kolekce.
Nové regrese: test_profiles_podcasts.py včetně reálného Qt modelu a upstream
parseru podcastů. Zapisovací akce odběrů/uložení jednotlivých epizod nebyly
nalezeny zapojené v referenčním Desktop GUI; nejsou vykazovány jako přenesené.

## SFOS fronta a zdrojové čtečky – blok 74

Před implementací znovu ověřeno `_enqueue_items`, `_radio_queue_marker`,
`_maybe_refill_radio`/`_apply_radio_refill` a testy `test_dynamic_mix.py`
(zejména manual objects/duplicate occurrences) a `test_radio_refill.py`.
Desktop ponechává zdrojové čtečky při ručním enqueue; WatchPages zachovává
přesný cursor i duplicity. Běžný refill se váže na strukturu aktuální fronty
a po strukturální změně nesmí použít starý výsledek.

SFOS 74 tyto vazby zachovává v enqueueSongs a invaliduje čekající rádio
také při moveQueueItem/removeQueueOccurrence. Životnost používané čtečky
je oddělená od životnosti stránky. Upload mix se ruší vlastním requestem.
Queue.withOrigin/sourceSong uchovává malý neměnný navigační kontext a index
výskytu; generované mixy mají -1. Origin zůstává při kopii z fronty zachovaný.
Odchylka: zatím žádné obnovování celého historického snapshotu ani UI návratu;
plný desktopový graf původu se za hotový nepovažuje.

Ověření: test_progressive.py, test_dynamic_qml.py, test_refill.py,
test_queue_origins.py a dosavadní regrese; celkem 398 testů. Michal potvrdil
sestavení 74 jako funkční na Jolle.

## SFOS jednoduché sdílení – blok 75

Přečteny desktop/felismusic_gui/public_links.py, backend.publicLinkFrom /
detailPublicLink / copyPublicLink / openPublicLink, příslušné nabídky Main.qml
a tests/test_public_links.py. SFOS PublicLinks.js přenáší kanonické cesty
a validaci, Backend používá Clipboard.text a Qt.openUrlExternally bez API.
Navíc kontroluje privátní albumId normalizovaných SFOS řádků. Profily, podcasty
a epizody nejsou nové podporované veřejné typy; desktop je negeneruje.
Kontextová nabídka zachytí URL při otevření, akce jej znovu validuje.

Společné TrackActions/CollectionActions a BrowseMenu detailů/Info nabízejí
kopírování a prohlížeč, bez změny viditelnosti či přehrávání. Dočasná zpráva
řeší potvrzení/selhání. Systémové share menu ani import odkazu nejsou součástí
tohoto jednoduchého desktopového kontraktu. Ověřeno 404 testy; Michal potvrdil
sestavení 75 jako funkční na Jolle.

## SFOS hodnocení/Oblíbené – blok 76

Přečteny backend._resolve_rating_async / _apply_rating_status /
_propagate_like_status / rateTrackFrom / _apply_rating_action / loadLiked,
legacy_core.ensure_song_like_status a tests/test_track_rating.py.
SFOS dohledává neznámé stavy autentizovaným get_watch_playlist(limit=1)
nezávisle pro hráče/Info. Chyba zůstává UNKNOWN s retry, zatímco desktopový
helper v chybě předpokládá INDIFFERENT. Potvrzené zápisy a nové účty jsou
chráněné před opožděným čtením. Zůstávají explicitní akce v Info, bez
kopírování desktopových horních tlačítek a jejich optimistického toggle.

Session cache sdílí hodnocení ve zobrazeních, queue snapshot/role/currentSong
se aktualizují bez změny identit výskytů či audio pozice. Nejde o plný graf
historických desktopových snapshotů. Oblíbené mají samostatnou zápisovou
revizi a refresh při nové navigaci; běžný pop nezahodí výběr. Čerstvé liked
dávky přijmou externí stavy, starší dávka nepřepíše novější místní zápis.
Ověření: test_rating_probe.py, test_rating_qml.py (včetně reálného Qt 5),
test_navigation.py a dosavadní regrese, celkem 416 testů. Michal potvrdil 76 na Jolle.

### Oprava 77: Nahrané lze hodnotit

Michal upozornil na chybné vyloučení Nahraných v 76. Desktop.playerCanRate
nefiltruje upload_song; _playlist_song_supported jej výslovně zahrnuje pro
rateTrackFrom. SFOS od 77 povoluje ratingFor/loadRating/rateSong a tlačítka
Info i pro upload_song. ratingSupported je oddělené od librarySupported;
privátní knihovna a veřejné odkazy mají jiná pravidla. Přidána regrese čtení
a všech tří zápisů hodnocení Nahraných. Michal potvrdil opravu 77 na Jolle.

## SFOS výběr při chybě odebrání – blok 78

Ověřeny _remove_detail_playlist_items a obsluha playlist_remove_item v
backendu: failure výběr nevymaže, úspěch zruší platnou selectionRevision.
Testy desktop/test_playlist_remove.py a test_multiselect.py dokládají
nezměněný obsah při selhání a ochranu duplicit/rozpracovaných výběrů.

SFOS odděluje platnost výběru (selectionReady) od povolení akcí
(selectionActionsReady). removal.pending je jen v druhé podmínce.
Dosavadní read_error/uncertain/removed/missing kontrakt zůstává; uncertain
před novým zápisem vyžaduje Obnovit. Chyba neobnovuje výběr, který uživatel
sám zrušil. Strukturní signály modelu po úspěchu nebo reloadu jej zneplatní.

test_playlist_removal_failure.py používá skutečný Controller s fake API
a produkční QML funkce/vazby nad reálným Qt 5 ListModel. Včetně timeoutu
po skutečném aplikování změny na fake serveru, bez automatického opakování.
Všech 422 testů prošlo; Michal výslovně delegoval chybové testy na Kláru.
Telefonní simulace nebyla vyžadována ani tvrzena.

## SFOS souhrny kolekcí – blok 79

Reference: backend._collection_header / detailHeaderSummary a
tests/test_collection_headers.py; Main.qml collectionHeaderSummary.
Přebírá se rozlišení autora playlistu a interpreta alba, validace roku/count,
načtené vs. dokončené části a sčítání pouze známých kladných délek všech
dostupných výskytů (duplicitám se nic neodečítá).

SFOS library.collection_header předává metadata v detailových dávkách
a summaryJson řádcích. Summary.js + CollectionSummary.qml je vykreslí
v detailu/Info bez dodatečného API dotazu. SFOS ponechává i nedostupné řádky,
proto explicitně ukazuje dostupný počet a délku. Osobní mix má jen loaded count.
Interpret/profil/podcast mají počet aktuální sekce; celé historické snapshoty
a návrat ke zdroji se tím nedoplňují. Informace na detailu zachytí malý souhrn,
popis a obal. Playlist removal aktualizuje total a zneplatní starý server duration.

Ověření: test_collection_summary.py, regresní empty/model/profile-cache testy,
433 testů celkem. Skutečný Qt 5 testuje produkční vazby s Qt Text místo Silica
Label; fyzický telefonní vzhled se za automaticky ověřený nevydává.
Michal následně potvrdil sestavení 79 jako funkční na Jolle.

## SFOS Lipstick cover – blok 80

Desktop Main.qml přehrávač: backend.playerThumbnail, Image.Ready a
PreserveAspectCrop; backend._set_player_from_queue bere uchovaný _guiThumbnail.
SFOS nemá desktopový cover protějšek. Používá currentSong.thumbnail a vlastní
layout nad coverActionArea. Backend.stop ponechává vybranou skladbu; clearQueue
ji vyprázdní. Obal se proto neváže jen na backend.playing.

Dva obrázky rozlišují obal Ready od lokálního loga při Null/Loading/Error.
Fallback je stávající PNG instalovaná vedle CoverPage.qml; název do dvou řádků,
interpret do jednoho, Play/Pause a Stop zachovány.
test_cover_artwork.py ověřuje Qt Image stavy a produkční vazby nad hostovými
Item/Text obálkami, nikoli celý Lipstick. Všech 435 testů prošlo; Michal
následně potvrdil sestavení 80 jako funkční na Jolle.

## SFOS návrat ke zdroji – blok 81

Znovu přečteny _make_origin, restorePlayingSource a test_source_marker.py.
Desktop uchovává a obnovuje sdílené historické snapshoty, SFOS 81 obnoví živý
zdroj nebo jej znovu načte. Neprohlašovat plnou shodu grafu původu.

Queue.withOrigin zachytí setVideoId/videoId před playback snapshotem; původ
ručně vložené položky se zachová. Origin.js routuje a hledá konkrétní výskyt,
nikoli číslo řádku jako identitu. Zmizelý setVideoId nezamění za stejný videoId.
U jiných seznamů použije jedinečné videoId/případně metadata; shodné kopie bez
stabilního ID oznámí jako nejednoznačné. Zpět vede z menu Fronty/Info, lišta
stále do Fronty. OriginReuse zachová request/cursor existujícího playlistu;
nově dotazovaný dynamický mix varuje před jiným složením.

SourceFocus je pasivní pro přehrávání, čeká na dávky, posouvá/zvýrazňuje řádek
a hlídá kontext. Profilové ruční pokračování má limit pěti automatických dávek;
potom lze pokračovat ručně. Generovaná doporučení nespouštějí neomezené hledání.
Ověření: test_origin_return.py (produkční JS i skutečný SourceFocus v Qt 5),
dosavadní regrese, 443 testů. Michal potvrdil sestavení 81 jako funkční na Jolle.
