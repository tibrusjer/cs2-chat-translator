<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <a href="README.de.md">Deutsch</a> · <b>Polski</b> · <a href="README.pt.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.tr.md">Türkçe</a></p>
<p align="center">Zrozum swoją drużynę i przeciwników. Tłumaczy czat Counter-Strike 2 w czasie rzeczywistym, w nakładce na ekranie gry.<br>
Działa w całości na twoim komputerze: bez Google, bez usług AI, bez konta.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Pobierz na Windows</b></a></p>

![Wiadomości na czacie po rosyjsku, turecku i polsku, a obok ich tłumaczenia w nakładce](demo.gif)

![Strona Czat](chat.png)

## Funkcje

- **Tłumaczenie w czasie rzeczywistym** na dowolny z 202 języków.
- **Mówi w twoim języku.** Aplikacja jest po angielsku, niemiecku, polsku, portugalsku (Brazylia), rosyjsku i turecku.
- **Działa offline.** Model tłumaczący pracuje na twoim procesorze. Czat nie trafia do żadnej usługi tłumaczeniowej.
- **Zna slang graczy** w 17 językach, także rosyjski pisany łacinką, a do tego pozycje, broń i zwroty w stylu „2 na B, jeden mało HP”.
  Po angielsku, niemiecku, polsku, portugalsku, rosyjsku i turecku brzmi to tak, jak mówią gracze.
- **Odpowiadaj w ich języku.** Piszesz w swoim, a tłumaczenie jest kopiowane, gotowe do wklejenia na czacie. Częste teksty masz pod jednym klawiszem.
- **Wyciszanie graczy** na ekranie i na streamie, jednym skrótem.
- **Wtyczka do OBS.** Pokazuje widzom przetłumaczony czat, także gdy przechwytujesz tylko okno gry.
- **Ustaw nakładkę gdziekolwiek**, na dowolnym ekranie.
- **Przeglądaj czat** i poprawiaj błędne tłumaczenia. Aplikacja zapamięta twoje.
- **Dopasuj wygląd.** Czcionka, rozmiar, kolory, tło i układ, z podglądem na żywo. Stream może wyglądać inaczej.
- **Skróty, które możesz zmienić**, działające w trakcie gry.
- **Uruchamia się z CS2**, jeśli chcesz, i zamyka razem z grą.
- **Sama znajduje grę** przez Steam albo pozwala wybrać folder.
- **Zbiera nieznane zwroty** na liście na twoim komputerze. Jedno kliknięcie otwiera GitHub z wypełnioną listą, więc możesz pomóc ulepszyć aplikację.

## Pobieranie

Potrzebujesz 64-bitowego Windows 10 (wersja 1809) lub 11 i około 1,2 GB miejsca na dysku.

| | Instalator | Wersja przenośna |
|---|---|---|
| Plik | `CS2-Chat-Translator-Setup-….exe` | `CS2-Chat-Translator-Portable-….zip` |
| Instalacja | Uruchom. Bez uprawnień administratora | Rozpakuj gdziekolwiek i uruchom `CS2 Chat Translator.exe` |
| Model tłumaczący | Pobierany raz podczas instalacji (800 MB) | Pobierany raz przyciskiem w aplikacji (800 MB) |
| Ustawienia są w | `%LOCALAPPDATA%\CS2ChatTranslator` | Folderze `data` obok programu, razem z modelem |
| Nowe wersje | Instalowane z poziomu aplikacji | Instalowane z poziomu aplikacji (od 1.4) |

Obie znajdziesz na [stronie wydań](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Windows może ostrzec przed nieznanym wydawcą, bo program nie jest podpisany. Jeśli masz go z powyższej strony, wybierz **Więcej informacji**, a potem **Uruchom mimo to**.

## Pierwsze kroki

1. **Włącz log czatu.** W Steam kliknij prawym przyciskiem Counter-Strike 2, wybierz **Właściwości** i w **Opcjach uruchamiania** wpisz `-condebug`. Gra zapisuje wtedy konsolę, razem z czatem, do pliku tekstowego, który czyta aplikacja.
2. **Ustaw pełny ekran w oknie** w ustawieniach wideo CS2. Nad zwykłym pełnym ekranem nie da się niczego pokazać.
3. **Uruchom CS2 Chat Translator.** Za pierwszym razem przeprowadzi cię przez te kroki i zapyta o język. Wersja przenośna poprosi też o pobranie modelu tłumaczącego.
4. Kliknij **Pokaż test**, żeby zobaczyć, jak to wygląda, i graj. Te kroki znajdziesz ponownie w **Ustawienia > O aplikacji**.

Po zamknięciu okna aplikacja działa dalej obok zegara. Aby ją zakończyć, kliknij ikonę prawym przyciskiem. Zatrzymuje to też małego pomocnika, który czeka na CS2, do czasu otwarcia aplikacji lub ponownego uruchomienia Windows. Najedź na ⓘ, aby przeczytać więcej o ustawieniu.

## Obsługa

### Skróty klawiszowe

| Domyślnie | Działanie |
|---|---|
| Ctrl + Alt + F7 | Wycisz autora ostatniej wiadomości na ekranie |
| Ctrl + Alt + F8 | Napisz odpowiedź |
| Ctrl + Alt + F9 | Pokaż lub ukryj nakładkę |
| Ctrl + Alt + F10 | Przesuń nakładkę |

Aby zmienić skrót, otwórz **Ustawienia > Skróty klawiszowe**, kliknij go i naciśnij nowe klawisze. Backspace go wyłącza, Esc anuluje.

### Przesuwanie nakładki

Naciśnij Ctrl + Alt + F10 albo kliknij **Przesuń** na stronie **Nakładka**. Przeciągnij pole z przykładowymi wiadomościami w dowolne miejsce na dowolnym ekranie i kliknij **Gotowe**.
W trakcie meczu otwórz najpierw menu CS2 klawiszem Esc, żeby mieć kursor myszy.

### Zmiana wyglądu

Strona **Nakładka** od razu pokazuje każdą zmianę. Kolory, układ i zawartość są w **Więcej opcji**.

![Strona Nakładka z podglądem na żywo](overlay.png)

### Język aplikacji

Aplikacja uruchamia się w języku Windows, jeśli go ma, a w innym razie po angielsku. Zmienisz to w **Ustawienia > Język aplikacji**.

Teksty są w [`cs2trans/ui`](../cs2trans/ui), jeden plik na język, z angielskim tekstem po lewej. Nie pisali ich rodzimi użytkownicy, więc poprawki są bardzo mile widziane:
otwórz issue albo pull request. Słowa w nawiasach klamrowych, takie jak `{keys}`, zostaw bez zmian.

### Poprawianie tłumaczenia

Strona **Czat** pokazuje ostatnie 200 wiadomości od uruchomienia aplikacji. Jeśli tłumaczenie jest złe, kliknij obok **Edytuj** i wpisz lepsze. Od tej pory aplikacja używa twojego.
Lista jest w **Moje tłumaczenia**, tam możesz je też usunąć. Sam czat nie jest zapisywany: znika po zamknięciu aplikacji.

Jeśli nie wiesz, co znaczy wiadomość, kliknij **Niepewne**. Trafi na początek listy zwrotów do późniejszego przetłumaczenia w **Ustawienia > Ulepszanie tłumaczeń**. Drugie kliknięcie to cofa.

### Odpowiadanie

Naciśnij Ctrl + Alt + F8, napisz w swoim języku i naciśnij Enter. Tłumaczenie zostanie skopiowane. Otwórz czat w grze, naciśnij Ctrl + V i Enter.
Używany jest język ostatniej obcej wiadomości; Tab wybiera inny. Aplikacja nigdy niczego nie pisze ani nie wysyła w grze za ciebie.

Dla częstych tekstów otwórz okno odpowiedzi i naciśnij **F1** do **F8**: tekst od razu zostanie przetłumaczony i skopiowany. Własne wpiszesz w **Ustawienia > Szybkie odpowiedzi**.

### Wyciszanie

Wszyscy, którzy coś napisali, są na stronie **Czat** w zakładce **Gracze**. Wyłącz gracza, aby ukryć to, co pisze.

### Streamowanie z OBS

1. Zamknij OBS, otwórz stronę **Stream** i kliknij **Dodaj do OBS**. Potrzebujesz OBS 28 lub nowszego.
2. Uruchom OBS. Każda scena z przechwytywaniem gry lub okna dostanie warstwę **CS2 Chat Translation**.
3. Przesuwaj ją, skaluj, ukrywaj lub usuwaj jak każde inne źródło. Ręcznie dodasz ją przez **Tools > Add CS2 chat translation to this scene**.

Wyłącz **Taki sam wygląd jak w grze**, aby nadać streamowi własny styl, na przykład z obrysem i bez tła.
Podczas streamu aplikacja musi działać. Jeśli przechwytujesz cały ekran, zwykła nakładka jest już widoczna i wtyczka nie jest potrzebna.

### Aktualizacje

Aplikacja powie, gdy pojawi się nowa wersja. Aby sprawdzić samodzielnie, otwórz **Ustawienia** i kliknij **Sprawdź aktualizacje**.

## Warto wiedzieć

- **Języki:** aplikacja rozpoznaje alfabety inne niż łaciński i 27 języków pisanych łacinką. Przy bardzo krótkich wiadomościach bierze pod uwagę, w jakich językach dany gracz pisał wcześniej. Jeśli nadal nie ma pewności, zostawia wiadomość bez zmian.
- **Jakość:** to mały model, który ma działać na twoim komputerze. Duże języki wychodzą dobrze, małe bywają niezgrabne. Slang działa najlepiej po angielsku, niemiecku, polsku, portugalsku, rosyjsku i turecku.
- **Czy to bezpieczne?** Aplikacja czyta plik tekstowy zapisywany przez grę i wyświetla zwykłe okno. Nie czyta pamięci gry, nie zmienia jej plików i niczego do niej nie wstrzykuje.
  Nie jest dziełem Valve ani nie ma jego zgody, więc nikt nie może obiecać, jak Valve ją ocenia.
- **Internet:** potrzebny do jednorazowego pobrania modelu i wykrywania języka oraz do sprawdzania raz dziennie, czy jest nowa wersja. To ostatnie wyłączysz w **Ustawienia > Zaawansowane**. Jeśli na to pozwolisz, aplikacja wysyła też zwroty, których nie zrozumiała; patrz niżej.

## Gdy coś nie działa

| Problem | Spróbuj |
|---|---|
| „Włącz log czatu w CS2” | Dodaj `-condebug` do opcji uruchamiania i uruchom raz CS2 |
| Brak wiadomości w grze | Strona **Czat** pokazuje każdą wiadomość i powód, dla którego nie ma jej na ekranie. Domyślnie widać tylko wiadomości w innych językach; zmienisz to na stronie **Nakładka**. Użyj też pełnego ekranu w oknie |
| Wiadomość testowa działa, a czat nie | Sprawdź folder gry w **Ustawienia > Zaawansowane** |
| Przy skrócie widać „Używany przez inny program” | Kliknij go i naciśnij inne klawisze |
| Warstwa w OBS jest pusta | Uruchom tę aplikację i poczekaj na wiadomość na czacie |
| Niektóre wiadomości nie są tłumaczone | Kliknij obok nich **Edytuj** na stronie **Czat** i dodaj tłumaczenie |
| Coś innego | Kliknij **Zgłoś** w **Ustawienia > O aplikacji**. Otworzy się formularz na GitHubie z wersją aplikacji i ostatnimi błędami, bez wiadomości z czatu i nicków |

## Ulepszanie tłumaczeń

Listy slangu to zwykłe pliki tekstowe w [`cs2trans/slang`](../cs2trans/slang), po jednym na język, a w [`cs2trans/slang/said`](../cs2trans/slang/said) jest to, jak gracze mówią w językach innych niż angielski. Poprawki od rodzimych użytkowników są bardzo mile widziane: otwórz issue albo pull request.

Aplikacja może po meczu sama wysyłać zwroty, których nie zrozumiała, aby trafiły do aktualizacji. Najpierw pyta i robi to dopiero za twoją zgodą: **Ustawienia > Ulepszanie tłumaczeń > Wysyłaj automatycznie po każdym meczu**.
Wysyła wiadomość, języki, własne tłumaczenie i wersję aplikacji. Żadnych nazw graczy ani niczego o tobie; wiadomości, które wyglądają, jakby zawierały linki, adresy lub długie numery, są pomijane.

Możesz też wysłać je samodzielnie: **Ustawienia > Ulepszanie tłumaczeń > Wyślij**. Otworzy się wypełnione issue tutaj na GitHubie. Potrzebujesz darmowego
konta, a to, co wyślesz, jest publiczne, więc najpierw to przejrzyj. Nic nie jest wysyłane, dopóki tego nie zatwierdzisz.
Jak działają listy oraz jak samodzielnie uruchomić lub zbudować aplikację, opisuje [DEVELOPING.md](DEVELOPING.md) (po angielsku).

## Autorzy i licencje

- Kod tej aplikacji: [MIT](../LICENSE). Możesz go używać, zmieniać i udostępniać, także we własnych projektach. Model tłumaczący ma własną, surowszą licencję:
- Model tłumaczący: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb) od Meta AI, [przekonwertowany](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) przez JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **tylko do użytku niekomercyjnego**.
- Zbudowano z użyciem [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) i [Lingua](https://github.com/pemistahl/lingua-py).
- Aplikacja nie jest dziełem Valve ani nie jest z nim powiązana. Counter-Strike jest znakiem towarowym Valve Corporation. Logo jest oryginalne i nie wykorzystuje grafik Valve.
- [Polityka prywatności](PRIVACY.md) · [Zasady podpisywania kodu](CODE_SIGNING.md) (po angielsku)
