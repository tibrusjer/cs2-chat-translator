<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <a href="README.de.md">Deutsch</a> · <b>Polski</b> · <a href="README.pt.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.tr.md">Türkçe</a></p>
<p align="center">Zrozum swoją drużynę i przeciwników. Tłumaczy czat Counter-Strike 2 w czasie rzeczywistym, w nakładce na ekranie gry.<br>
Działa w całości na twoim komputerze: bez Google, bez usług AI, bez konta.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Pobierz na Windows</b></a></p>

![Wiadomości na czacie po rosyjsku, turecku i polsku, a obok ich tłumaczenia w nakładce](demo.gif)

![Strona Tekst](chat.png)

## Funkcje

- **Tłumaczenie w czasie rzeczywistym** na dowolny z 202 języków.
- **Mówi w twoim języku.** Aplikacja jest po angielsku, niemiecku, polsku, portugalsku (Brazylia), rosyjsku i turecku.
- **Działa offline.** Model tłumaczący pracuje na twoim procesorze. Czat nie trafia do żadnej usługi tłumaczeniowej.
- **Zna slang graczy** w 58 językach, także rosyjski pisany łacinką, a do tego pozycje, broń i zwroty w stylu „2 na B, jeden mało HP”.
- **Rozumie dialekty i powiedzenia.** „Ka gjør du” (norweski), „ich ha kei Gäld” (szwajcarski niemiecki) czy „вешаешь лапшу” (po rosyjsku „kłamiesz”) są tłumaczone według znaczenia, a nie słowo po słowie. Listy obejmują częste słowa, nie każde lokalne.
  Po angielsku, niemiecku, polsku, portugalsku, rosyjsku i turecku brzmi to tak, jak mówią gracze.
- **Odpowiadaj w ich języku.** Piszesz w swoim, a tłumaczenie jest kopiowane, gotowe do wklejenia na czacie. Częste teksty masz pod jednym klawiszem.
- **Wyciszanie graczy** na ekranie i na streamie, jednym skrótem.
- **Także czat głosowy (próba).** To, co mówią koledzy z drużyny, zamienia się na twoim komputerze w przetłumaczony tekst. Sam wybierasz model mowy, a aplikacja może słuchać też Discorda.
- **Wtyczka do OBS.** Pokazuje widzom przetłumaczony czat, także gdy przechwytujesz tylko okno gry. Tekst i głos można osobno wyłączyć albo umieścić na własnych warstwach.
- **Ustaw nakładkę gdziekolwiek**, na dowolnym ekranie.
- **Okno czatu na drugi ekran**, jeśli nic nie ma zasłaniać gry.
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
| Instalacja | Uruchom i wybierz folder. Bez uprawnień administratora | Rozpakuj gdziekolwiek i uruchom `CS2 Chat Translator.exe` |
| Model tłumaczący | Pobierany raz podczas instalacji (800 MB) | Pobierany raz przyciskiem w aplikacji (800 MB) |
| Ustawienia są w | `%LOCALAPPDATA%\CS2ChatTranslator` | Folderze `data` obok programu, razem z modelem |
| Nowe wersje | Instalowane z poziomu aplikacji | Instalowane z poziomu aplikacji (od 1.4) |

Obie znajdziesz na [stronie wydań](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Windows może ostrzec przed nieznanym wydawcą, bo program nie jest podpisany. Jeśli masz go z powyższej strony, wybierz **Więcej informacji**, a potem **Uruchom mimo to**.

## Pierwsze kroki

1. **Uruchom CS2 Chat Translator.** Za pierwszym razem jedna strona ustawia wszystko: język, twoją nazwę (pobraną ze Steam), log czatu, model tłumaczenia i miejsce nakładki.
2. **Włącz log czatu.** Kliknij na tej stronie **Kopiuj i otwórz Steam** i wklej `-condebug` w **Opcjach uruchamiania**. Możesz też zrobić to samodzielnie: w Steam kliknij prawym przyciskiem Counter-Strike 2 i wybierz **Właściwości**. Gra zapisuje wtedy konsolę, razem z czatem, do pliku tekstowego, który czyta aplikacja.
3. **Ustaw pełny ekran w oknie** w ustawieniach wideo CS2. Nad zwykłym pełnym ekranem nie da się niczego pokazać.
4. Kliknij **Pokaż test**, żeby zobaczyć, jak to wygląda, i graj. Te kroki znajdziesz ponownie w **Ustawienia > O aplikacji**.

Włącz **Ustawienia > Działaj dalej po zamknięciu okna**, jeśli chcesz, aby po zamknięciu okna aplikacja działała dalej obok zegara. Aby ją zakończyć, kliknij ikonę prawym przyciskiem. Zatrzymuje to też małego pomocnika, który czeka na CS2, do czasu otwarcia aplikacji lub ponownego uruchomienia Windows. Najedź na ⓘ, aby przeczytać więcej o ustawieniu.
Szukasz czegoś? Wpisz to w polu wyszukiwania u góry menu lub naciśnij Ctrl + F: znajdzie każde ustawienie i cię tam zaprowadzi.
Przełącznik u góry menu włącza lub wyłącza całą aplikację, a jego kolor pokazuje, co ona robi: zielony tłumaczy, niebieski tylko zbiera dane, pomarańczowy oznacza, że nie jest jeszcze gotowa, a czerwony, że jest wyłączona.
Kliknij prawym przyciskiem ikonę obok zegara, aby szybko przełączać nakładkę, czat głosowy i **Tylko zbieraj dane**. Twoje wiadomości są pokazywane tak jak wszystkie inne. Aby je pominąć, wyłącz **Ustawienia > Czat > Pokazuj moje wiadomości**.

## Obsługa

### Skróty klawiszowe

| Domyślnie | Działanie |
|---|---|
| Ctrl + Alt + F7 | Wycisz autora ostatniej wiadomości na ekranie |
| Ctrl + Alt + F8 | Napisz odpowiedź |
| Ctrl + Alt + F9 | Pokaż lub ukryj nakładkę |
| Ctrl + Alt + F10 | Przesuń nakładkę |
| Ctrl + Alt + F11 | Ukryj czat na streamie |

Aby zmienić skrót, otwórz **Ustawienia > Skróty klawiszowe**, kliknij go i naciśnij nowe klawisze. Backspace go wyłącza, Esc anuluje.

### Przesuwanie nakładki

Naciśnij Ctrl + Alt + F10 albo kliknij **Przesuń** na stronie **Nakładka**. Przeciągnij pole z przykładowymi wiadomościami w dowolne miejsce na dowolnym ekranie i kliknij **Gotowe**.
W trakcie meczu otwórz najpierw menu CS2 klawiszem Esc, żeby mieć kursor myszy.

### Zmiana wyglądu

Strona **Nakładka** od razu pokazuje każdą zmianę. Ustawienia są na czterech krótkich stronach: **Pozycja**, **Wygląd**, **Wiadomości** i **Kolory**.

![Strona Nakładka z podglądem na żywo](overlay.png)

### Czat na drugim ekranie

1. Otwórz **Ustawienia > Czat** i włącz **Czat w osobnym oknie**.
2. Przeciągnij okno na drugi ekran i ustaw dowolny rozmiar. Następnym razem otworzy się w tym samym miejscu.
3. Jeśli nie chcesz już nakładki, naciśnij Ctrl + Alt + F9.

Okno pokazuje cały czat i to, co zostało powiedziane, najnowsze na górze. Litery są takie duże jak w nakładce: zmienisz je na stronie **Nakładka** w części **Wygląd**.

### Język aplikacji

Aplikacja uruchamia się w języku Windows, jeśli go ma, a w innym razie po angielsku. Zmienisz to w **Ustawienia > Język aplikacji**.

Teksty są w [`cs2trans/ui`](../cs2trans/ui), jeden plik na język, z angielskim tekstem po lewej. Nie pisali ich rodzimi użytkownicy, więc poprawki są bardzo mile widziane:
otwórz issue albo pull request. Słowa w nawiasach klamrowych, takie jak `{keys}`, zostaw bez zmian.

### Poprawianie tłumaczenia

Strona **Tekst** pokazuje ostatnie 200 wiadomości od uruchomienia aplikacji. Jeśli tłumaczenie jest złe, kliknij obok **Błędne?** i wpisz lepsze. Od tej pory aplikacja używa twojego.
Lista jest w **Moje tłumaczenia**, tam możesz je też usunąć. Sam czat nie jest zapisywany: znika po zamknięciu aplikacji.

Jeśli nie wiesz, co znaczy wiadomość, kliknij **Niepewne**. Trafi na początek listy zwrotów do późniejszego przetłumaczenia w **Ustawienia > Ulepszanie tłumaczeń**. Drugie kliknięcie to cofa.

Jeśli aplikacja źle rozpoznała język krótkiej wiadomości:

1. Otwórz **Ustawienia > Czat** i włącz **Ponów w innym języku**.
2. Na stronie **Tekst** kliknij **Ponów** obok wiadomości i wybierz właściwy język. Zostanie przetłumaczona ponownie.

Aplikacja pamięta język tej wiadomości, dopóki jej nie zamkniesz.

### Odpowiadanie

Naciśnij Ctrl + Alt + F8, napisz w swoim języku i naciśnij Enter. Tłumaczenie zostanie skopiowane. Otwórz czat w grze, naciśnij Ctrl + V i Enter.
Używany jest język ostatniej obcej wiadomości; Tab wybiera inny. Aplikacja nigdy niczego nie pisze ani nie wysyła w grze za ciebie.

Dla częstych tekstów otwórz okno odpowiedzi i naciśnij **F1** do **F8**: tekst od razu zostanie przetłumaczony i skopiowany. Własne wpiszesz w **Ustawienia > Szybkie odpowiedzi**.

### Wyciszanie

Wszyscy, którzy coś napisali, są na stronie **Tekst** w zakładce **Gracze**. Wyłącz gracza, aby ukryć to, co pisze.

### Ukrywanie wyzwisk i obelg

Wstawia *** zamiast tych słów: w tłumaczeniu, w oryginale i w nazwach graczy. Jest wyłączone, dopóki tego nie włączysz, osobno dla ciebie i dla widzów:

- **W grze:** otwórz **Nakładka**, potem **Wiadomości**, i wybierz **Mowa nienawiści** lub **Obelgi i wulgaryzmy** obok **Ukryj wyzwiska i obelgi**.
- **Na streamie:** ten sam wybór jest na stronie **Stream**.

Filtr zna popularne słowa w wielu językach, także pisane z cyframi lub gwiazdkami, ale żaden filtr nie wyłapie wszystkiego. Strony **Tekst** i **Głos** nadal pokazują wszystko.

Aby wyciszać graczy, którzy nie przestają, wybierz liczbę obok **Wyciszaj automatycznie** w **Nakładka** i **Wiadomości**. Liczy się w jednym meczu, a cofniesz to w części **Gracze** na stronie **Tekst**.

### Czat głosowy (próba)

Aplikacja może też pokazywać, co mówią koledzy z drużyny w innych językach. Jest to wyłączone, dopóki tego nie włączysz:

1. Otwórz stronę **Głos** i wybierz model mowy. **Parakeet** jest najlepszy dla większości, **GigaAM**, jeśli spotykasz głównie Rosjan.
2. Kliknij **Pobierz** i poczekaj, aż pojawi się **W użyciu**.
3. Włącz **Tłumacz czat głosowy**.
4. Graj. To, co powiedziano w innym języku, pojawi się w nakładce z [VOICE] na początku oraz na stronie **Głos**.

Gra może przez to działać wolniej: procesor pracuje, gdy ktoś mówi, i potrzeba od 400 MB do 2 GB pamięci, zależnie od modelu. Jeśli to zauważysz, wyłącz tę funkcję.
Aplikacja nie jest przez to większa: bez Twojej zgody nic nie jest pobierane. Słucha tylko dźwięku CS2, a jeśli chcesz, także Discorda, na Twoim komputerze, i niczego nie nagrywa. Nie wie, kto mówi.

| Model | Pobieranie | Błędne słowa na 100 | Opóźnienie | Pamięć | Warto wiedzieć |
|---|---|---|---|---|---|
| Parakeet v3 | 694 MB | 10 | 0,3 s | 1000 MB | Najlepszy dla większości. 25 języków europejskich, bez tureckiego |
| Parakeet Ultra | 692 MB | 11 | 0,6 s | 1050 MB | Lepszy w rosyjskim, słabszy w polskim i niemieckim |
| GigaAM | 269 MB | 6 (rosyjski) | 0,2 s | 400 MB | Najlepszy do rosyjskiego. Tylko rosyjski i angielski |
| Whisper tiny | 126 MB | ponad 70 | 0,5 s | 400 MB | Większość zdań wychodzi błędnie |
| Whisper base | 183 MB | 40 | 0,8 s | 650 MB | 99 języków. Słaby w polskim i tureckim |
| Whisper small | 397 MB | 24 | 3 s | 1300 MB | 99 języków. Spóźniony i mocno obciąża procesor |
| Whisper turbo | 1059 MB | 9 | 4 s | 2000 MB | Najdokładniejszy i najlepszy do tureckiego. Spóźniony i najmocniej obciąża procesor |
| Omnilingual | 314 MB | 34 | 0,8 s | 700 MB | 1600 języków. Co trzecie słowo jest błędne |
| Vosk | 68–180 MB | 23–46 | 0,3 s | 650 MB | 23 języki, tylko jeden naraz. Lekki dla procesora |

Zmierzone na czytanych zdaniach z dźwiękiem gry w tle. Prawdziwy czat głosowy jest trudniejszy.
Modele z kilkoma wersjami mają listę wyboru. Dzięki **Własny model** użyjesz modelu, który już masz: wybierz folder z rozpakowanymi plikami modelu dla sherpa-onnx lub Vosk.
Czat głosowy może mieć w nakładce osobne pole z własnym miejscem i wyglądem: otwórz stronę nakładki i włącz **Czat głosowy w osobnym polu**.

**Pomijanie języków:** na stronie **Głos** kliknij **Wybierz języki** obok **Pomijane języki** i zaznacz dowolną liczbę, na przykład swój własny. To, co w nich powiedziano, nie jest nigdzie tłumaczone ani pokazywane. Czat tekstowy zostaje bez zmian.

**Źle usłyszane?** Na stronie **Głos** kliknij **Źle usłyszane** obok wiersza i napisz, co naprawdę powiedziano. Wiersz zostanie przetłumaczony ponownie, a aplikacja od teraz poprawia te same słowa. To zostaje na twoim komputerze.

**Discord:** włącz **Słuchaj też Discorda** na stronie **Głos**, aby tłumaczyć też rozmowę na Discordzie, gdy działa CS2. Aplikacja słyszy wszystko, co odtwarza Discord, także oglądany tam stream, ale nie ciebie. Procesor ma więcej pracy, gdy mówią i tu, i tu.
Aplikacja sama znajduje Discorda i Vesktop. Jeśli używasz czegoś innego, otwórz to i wybierz obok przełącznika.

### Streamowanie z OBS

1. Zamknij OBS, otwórz stronę **Stream** i kliknij **Dodaj do OBS**. Potrzebujesz OBS 28 lub nowszego.
2. Uruchom OBS. Każda scena z przechwytywaniem gry lub okna dostanie warstwę **CS2 Chat Translation**.
3. Przesuwaj ją, skaluj, ukrywaj lub usuwaj jak każde inne źródło. Ręcznie dodasz ją przez **Tools > Add CS2 chat translation to this scene**.

**Wybierz, co widzą widzowie.** Na stronie **Stream** kliknij **Czat tekstowy** lub **Czat głosowy** obok **Pokaż na streamie**, aby to ukryć albo przywrócić. Działa to także w trakcie streamu.

**Coś złego na ekranie?** Naciśnij Ctrl + Alt + F11 albo kliknij **Ukryj** obok **Ukryj czat teraz** na stronie **Stream**. Wszystko od razu znika ze streamu, dopóki nie naciśniesz ponownie.

**Rozdziel tekst i głos.** Włącz **Czat głosowy w osobnej warstwie**. Po kilku sekundach OBS dostanie drugą warstwę **CS2 Voice Translation** w każdej scenie, która ma warstwę czatu. Każdą możesz w OBS przesuwać, skalować i ukrywać.
Gdy **Taki sam wygląd jak w grze** jest wyłączone, każda ma własny styl: wybierz **Czat tekstowy** lub **Czat głosowy** obok **Ustawienia dla**.

Jeśli wtyczka pochodzi z wcześniejszej wersji, zamknij OBS, uruchom tę aplikację, a potem znów OBS.

Wyłącz **Taki sam wygląd jak w grze**, aby nadać streamowi własny styl, na przykład z obrysem i bez tła.
Podczas streamu aplikacja musi działać. Jeśli przechwytujesz cały ekran, zwykła nakładka jest już widoczna i wtyczka nie jest potrzebna.

### Aktualizacje

Aplikacja powie, gdy pojawi się nowa wersja. Aby sprawdzić samodzielnie, otwórz **Ustawienia** i kliknij **Sprawdź aktualizacje**.

## Warto wiedzieć

- **Języki:** aplikacja rozpoznaje wszystkie 202 języki modelu tłumaczenia. Popularne rozpoznaje najlepiej, rzadkie wymagają kilku słów. Przy bardzo krótkich wiadomościach bierze pod uwagę, w jakich językach dany gracz pisał wcześniej. Jeśli nadal nie ma pewności, zostawia wiadomość bez zmian.
- **Jakość:** to mały model, który ma działać na twoim komputerze. Duże języki wychodzą dobrze, małe bywają niezgrabne. Slang działa najlepiej po angielsku, niemiecku, polsku, portugalsku, rosyjsku i turecku.
- **Czy to bezpieczne?** Aplikacja czyta plik tekstowy zapisywany przez grę i wyświetla zwykłe okno. Nie czyta pamięci gry, nie zmienia jej plików i niczego do niej nie wstrzykuje.
  Nie jest dziełem Valve ani nie ma jego zgody, więc nikt nie może obiecać, jak Valve ją ocenia.
- **Internet:** potrzebny do jednorazowego pobrania modelu i wykrywania języka oraz do sprawdzania raz dziennie, czy jest nowa wersja. To ostatnie wyłączysz w **Ustawienia > Zaawansowane**. Jeśli na to pozwolisz, aplikacja wysyła też zwroty, których nie zrozumiała; patrz niżej.

## Gdy coś nie działa

| Problem | Spróbuj |
|---|---|
| „Włącz log czatu w CS2” | Dodaj `-condebug` do opcji uruchamiania i uruchom raz CS2 |
| Brak wiadomości w grze | Strona **Tekst** pokazuje każdą wiadomość i powód, dla którego nie ma jej na ekranie. Domyślnie widać tylko wiadomości w innych językach; zmienisz to na stronie **Nakładka**. Użyj też pełnego ekranu w oknie |
| Wiadomość testowa działa, a czat nie | Sprawdź folder gry w **Ustawienia > Zaawansowane** |
| Przy skrócie widać „Używany przez inny program” | Kliknij go i naciśnij inne klawisze |
| Warstwa w OBS jest pusta | Uruchom tę aplikację i poczekaj na wiadomość na czacie |
| Niektóre wiadomości nie są tłumaczone | Kliknij obok nich **Przetłumacz** na stronie **Tekst** i dodaj tłumaczenie |
| Coś innego | Kliknij **Zgłoś** w **Ustawienia > O aplikacji**. Otworzy się formularz na GitHubie z wersją aplikacji i ostatnimi błędami, bez wiadomości z czatu i nicków |

## Ulepszanie tłumaczeń

Listy slangu to zwykłe pliki tekstowe w [`cs2trans/slang`](../cs2trans/slang), po jednym na język, a w [`cs2trans/slang/said`](../cs2trans/slang/said) jest to, jak gracze mówią w językach innych niż angielski. Poprawki od rodzimych użytkowników są bardzo mile widziane: otwórz issue albo pull request.

Nowy i poprawiony slang trafia do ciebie raz dziennie bez nowej wersji: aplikacja pobiera jedną małą listę z tej strony na GitHubie. Możesz to wyłączyć: **Ustawienia > Ulepszanie tłumaczeń > Codziennie pobieraj nowy slang**.

Aplikacja może po sesji sama wysyłać zwroty, których nie zrozumiała, aby trafiły do aktualizacji. Najpierw pyta i robi to dopiero za twoją zgodą: **Ustawienia > Ulepszanie tłumaczeń > Wysyłaj automatycznie po każdej sesji**.
Wysyła wiadomość, języki, własne tłumaczenie i wersję aplikacji. Żadnych nazw graczy ani niczego o tobie; wiadomości, które wyglądają, jakby zawierały linki, adresy lub długie numery, są pomijane.

Możesz też wysłać je samodzielnie: **Ustawienia > Ulepszanie tłumaczeń > Wyślij**. Otworzy się wypełnione issue tutaj na GitHubie. Potrzebujesz darmowego
konta, a to, co wyślesz, jest publiczne, więc najpierw to przejrzyj. Nic nie jest wysyłane, dopóki tego nie zatwierdzisz.
Jak działają listy oraz jak samodzielnie uruchomić lub zbudować aplikację, opisuje [DEVELOPING.md](DEVELOPING.md) (po angielsku).

**Pomóż trenować nasz własny model tłumaczenia (domyślnie wyłączone).** Dzięki **Ustawienia > Ulepszanie tłumaczeń > Wysyłaj czat i zapisy rozmów głosowych do trenowania modelu** aplikacja zbiera czat gry i zapisy rozmów głosowych i wysyła je po sesji. Służą do trenowania własnego modelu do tłumaczenia i lokalizacji i do niczego innego.
Aplikacja najpierw to wyjaśnia i zaczyna dopiero po twojej zgodzie. Bez nicków graczy, bez niczego z Discorda; wiadomości, które wyglądają, jakby zawierały linki, adresy lub długie liczby, są pomijane. To słowa twoje i innych graczy, a po wysłaniu nie da się ich usunąć.
Dzięki **Ustawienia > Tylko zbieraj dane**, na samej górze strony, aplikacja robi tylko to: bez nakładki, bez niczego na streamie i bez tłumaczenia. Czat głosowy też jest zapisywany, jeśli pobrano model mowy.

## Autorzy i licencje

- Kod tej aplikacji: [MIT](../LICENSE). Możesz go używać, zmieniać i udostępniać, także we własnych projektach. Model tłumaczący ma własną, surowszą licencję:
- Model tłumaczący: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb) od Meta AI, [przekonwertowany](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) przez JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **tylko do użytku niekomercyjnego**.
- Tabele, które rozróżniają języki, i krótkie codzienne zwroty powstały na podstawie [FLORES-200 and NLLB-Seed](https://github.com/facebookresearch/flores) (Meta AI, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Tatoeba](https://tatoeba.org) ([CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/)), [Wikipedia](https://www.wikipedia.org) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Steam Reviews](https://www.kaggle.com/datasets/kieranpoc/steam-reviews) (kieranpoc, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
- Zbudowano z użyciem [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, LGPL 3.0), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) i [Lingua](https://github.com/pemistahl/lingua-py).
- Czat głosowy, pobierany tylko na życzenie: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Vosk](https://alphacephei.com/vosk/) (Apache 2.0), [Silero VAD](https://github.com/snakers4/silero-vad), [Whisper](https://github.com/openai/whisper) (OpenAI, MIT), [Parakeet](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (NVIDIA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [Parakeet Ultra](https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8) (Moondream, CC BY 4.0), [GigaAM](https://github.com/salute-developers/GigaAM) (MIT), [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) (Meta, Apache 2.0).
- Aplikacja nie jest dziełem Valve ani nie jest z nim powiązana. Counter-Strike jest znakiem towarowym Valve Corporation. Logo jest oryginalne i nie wykorzystuje grafik Valve.
- [Polityka prywatności](PRIVACY.md) · [Zasady podpisywania kodu](CODE_SIGNING.md) (po angielsku)
