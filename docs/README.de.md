<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <b>Deutsch</b> · <a href="README.pl.md">Polski</a> · <a href="README.pt.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.tr.md">Türkçe</a></p>
<p align="center">Versteh deine Mitspieler und Gegner. Übersetzt den Chat von Counter-Strike 2 in Echtzeit, in einem Overlay über dem Spiel.<br>
Läuft komplett auf deinem PC: kein Google, kein KI-Dienst, kein Konto.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Für Windows herunterladen</b></a></p>

![Chatnachrichten auf Russisch, Türkisch und Polnisch, daneben ihre Übersetzungen im Overlay](demo.gif)

![Die Seite Text](chat.png)

## Funktionen

- **Übersetzung in Echtzeit**, in jede von 202 Sprachen.
- **Spricht deine Sprache.** Die App gibt es auf Englisch, Deutsch, Polnisch, brasilianischem Portugiesisch, Russisch und Türkisch.
- **Funktioniert offline.** Das Übersetzungsmodell läuft auf deinem Prozessor. Dein Chat geht an keinen Übersetzungsdienst.
- **Kennt Gamer-Slang** in 58 Sprachen, auch Russisch in lateinischen Buchstaben, dazu Callouts, Waffen und Sätze wie „2 auf B, einer low“.
- **Versteht Dialekte und Redewendungen.** „Ka gjør du“ (Norwegisch), „ich ha kei Gäld“ (Schweizerdeutsch) oder „вешаешь лапшу“ (Russisch für „du lügst“) werden nach ihrem Sinn übersetzt, nicht Wort für Wort. Die Listen enthalten die häufigen Wörter, nicht jedes örtliche.
  Auf Englisch, Deutsch, Polnisch, Portugiesisch, Russisch und Türkisch klingt es so, wie Spieler es sagen.
- **Antworte in ihrer Sprache.** Schreib in deiner; die Übersetzung wird kopiert und kann in den Chat eingefügt werden. Oft gebrauchte Sätze liegen auf einer Taste.
- **Spieler stummschalten**, auf deinem Bildschirm und im Stream, mit einem Tastenkürzel.
- **Auch Sprachchat (Test).** Was Mitspieler sagen, wird auf deinem PC zu übersetztem Text. Du wählst das Sprachmodell, und auf Wunsch hört die App auch Discord zu.
- **OBS-Plugin.** Zeigt deinen Zuschauern den übersetzten Chat, auch wenn du nur das Spielfenster aufnimmst. Text und Sprache lassen sich einzeln ausschalten oder auf eigene Ebenen legen.
- **Frei platzierbar**, auf jedem deiner Bildschirme.
- **Ein Chatfenster für den zweiten Bildschirm**, wenn nichts über dem Spiel liegen soll.
- **Chat nachlesen** und falsche Übersetzungen korrigieren. Die App merkt sich deine.
- **Dein Stil.** Schrift, Größe, Farben, Hintergrund und Layout, mit Live-Vorschau. Dein Stream kann anders aussehen.
- **Änderbare Tastenkürzel**, die auch im Spiel funktionieren.
- **Startet mit CS2**, wenn du willst, und beendet sich mit dem Spiel.
- **Findet das Spiel selbst** über Steam, oder du wählst den Ordner.
- **Sammelt unbekannte Sätze** in einer Liste auf deinem PC. Ein Klick öffnet GitHub mit der ausgefüllten Liste, damit du die App verbessern kannst.

## Download

Du brauchst Windows 10 (Version 1809) oder 11 mit 64 Bit und etwa 1,2 GB Speicherplatz.

| | Installer | Portable Version |
|---|---|---|
| Datei | `CS2-Chat-Translator-Setup-….exe` | `CS2-Chat-Translator-Portable-….zip` |
| Einrichtung | Starten und Ordner wählen. Keine Administratorrechte nötig | Irgendwo entpacken und `CS2 Chat Translator.exe` starten |
| Übersetzungsmodell | Wird einmal bei der Installation geladen (800 MB) | Wird einmal per Knopf in der App geladen (800 MB) |
| Einstellungen liegen in | `%LOCALAPPDATA%\CS2ChatTranslator` | Ordner `data` neben dem Programm, zusammen mit dem Modell |
| Neue Versionen | Werden aus der App installiert | Werden aus der App installiert (ab 1.4) |

Beides gibt es auf der [Release-Seite](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Windows warnt vielleicht vor einem unbekannten Herausgeber, weil das Programm nicht signiert ist. Wenn du es von der Seite oben hast, wähle **Weitere Informationen** und dann **Trotzdem ausführen**.

## Erste Schritte

1. **Starte CS2 Chat Translator.** Beim ersten Mal richtet eine Seite alles ein: deine Sprache, deinen Namen (aus Steam übernommen), das Chat-Log, das Übersetzungsmodell und den Platz des Overlays.
2. **Schalte das Chat-Log ein.** Klicke auf dieser Seite auf **Kopieren und Steam öffnen** und füge `-condebug` unter **Startoptionen** ein. Oder von Hand: Klicke in Steam mit rechts auf Counter-Strike 2 und wähle **Eigenschaften**. Das Spiel schreibt dann seine Konsole samt Chat in eine Textdatei, die die App liest.
3. **Nutze randloses Vollbild** in den Videoeinstellungen von CS2. Über echtem Vollbild lässt sich nichts anzeigen.
4. Klicke auf **Testnachricht zeigen**, um zu sehen, wie es aussieht, und spiel los. Die Schritte findest du wieder unter **Einstellungen > Info**.

Schalte **Einstellungen > Weiterlaufen, wenn ich das Fenster schließe** ein, wenn die App beim Schließen des Fensters neben der Uhr weiterlaufen soll. Zum Beenden klicke mit rechts auf das Symbol. Das beendet auch den kleinen Helfer, der auf CS2 wartet, bis du die App öffnest oder Windows neu startest. Zeige auf ein ⓘ, um mehr über eine Einstellung zu lesen.
Du suchst etwas? Tippe es in das Suchfeld oben im Menü oder drücke Strg + F: Es findet jede Einstellung und bringt dich hin.
Der Schalter oben im Menü schaltet die ganze App ein oder aus, und seine Farbe zeigt, was sie gerade tut: Grün übersetzt, Blau sammelt nur Daten, Orange ist noch nicht bereit, Rot ist aus.
Ein Rechtsklick auf das Symbol neben der Uhr zeigt schnelle Schalter: Overlay, Sprachchat und **Nur Daten sammeln**. Deine eigenen Nachrichten werden wie alle anderen gezeigt. Um sie wegzulassen, schalte **Einstellungen > Chat > Meine eigenen Nachrichten zeigen** aus.

## Benutzung

### Tastenkürzel

| Standard | Funktion |
|---|---|
| Strg + Alt + F7 | Den Verfasser der letzten Nachricht auf dem Bildschirm stummschalten |
| Strg + Alt + F8 | Antwort schreiben |
| Strg + Alt + F9 | Overlay ein- oder ausblenden |
| Strg + Alt + F10 | Overlay verschieben |
| Strg + Alt + F11 | Chat im Stream ausblenden |

Zum Ändern öffne **Einstellungen > Tastenkürzel**, klicke darauf und drücke die neuen Tasten. Rücktaste schaltet es ab, Esc bricht ab.

### Overlay verschieben

Drücke Strg + Alt + F10 oder klicke auf der Seite **Overlay** auf **Verschieben**. Zieh das Feld mit den Beispielnachrichten an eine beliebige Stelle auf einem beliebigen Bildschirm und klicke auf **Fertig**.
Öffne im Match zuerst mit Esc das Menü von CS2, damit du einen Mauszeiger hast.

### Aussehen ändern

Die Seite **Overlay** zeigt jede Änderung sofort. Die Einstellungen stehen auf vier kurzen Seiten: **Position**, **Aussehen**, **Nachrichten** und **Farben**.

![Die Seite Overlay mit Live-Vorschau](overlay.png)

### Chat auf dem zweiten Bildschirm

1. Öffne **Einstellungen > Chat** und schalte **Chat in eigenem Fenster** ein.
2. Zieh das Fenster auf deinen anderen Bildschirm und mach es so groß, wie du willst. Beim nächsten Mal öffnet es sich an derselben Stelle.
3. Wenn du das Overlay nicht mehr willst, drücke Strg + Alt + F9.

Das Fenster zeigt den ganzen Chat und was gesagt wurde, das Neueste oben. Die Schrift ist so groß wie im Overlay: Ändere sie auf der Seite **Overlay** unter **Aussehen**.

### Sprache der App

Die App startet in der Sprache von Windows, wenn sie sie kennt, sonst auf Englisch. Ändern kannst du das unter **Einstellungen > Sprache der App**.

Die Texte liegen in [`cs2trans/ui`](../cs2trans/ui), eine Datei pro Sprache, links der englische Text. Sie stammen nicht von Muttersprachlern, Korrekturen sind sehr willkommen:
öffne ein Issue oder einen Pull Request. Lass Wörter in geschweiften Klammern wie `{keys}` unverändert.

### Übersetzungen korrigieren

Die Seite **Text** zeigt die letzten 200 Nachrichten seit dem Start der App. Ist eine Übersetzung falsch, klicke daneben auf **Falsch?** und schreib eine bessere. Die App nutzt ab dann deine.
**Meine Übersetzungen** listet sie auf, dort kannst du sie auch entfernen. Der Chat selbst wird nicht gespeichert: Er ist weg, wenn du die App schließt.

Weißt du nicht, was eine Nachricht bedeutet, klicke auf **Unsicher**. Sie kommt ganz oben auf die Liste der später zu übersetzenden Sätze unter **Einstellungen > Übersetzungen verbessern**. Ein zweiter Klick nimmt sie zurück.

Wenn die App eine kurze Nachricht für die falsche Sprache gehalten hat:

1. Öffne **Einstellungen > Chat** und schalte **Mit anderer Sprache wiederholen** ein.
2. Klicke auf der Seite **Text** neben der Nachricht auf **Wiederholen** und wähle die richtige Sprache. Sie wird neu übersetzt.

Die App merkt sich die Sprache für diese Nachricht, bis du sie schließt.

### Antworten

Drücke Strg + Alt + F8, schreib in deiner Sprache und drücke Enter. Die Übersetzung wird kopiert. Öffne den Spielchat, drücke Strg + V und Enter.
Genommen wird die Sprache der letzten fremden Nachricht; mit Tab wählst du eine andere. Die App tippt oder sendet im Spiel nie etwas für dich.

Für oft gebrauchte Sätze öffne das Antwortfenster und drücke **F1** bis **F8**: Der Satz wird sofort übersetzt und kopiert. Eigene schreibst du unter **Einstellungen > Schnellantworten**.

### Stummschalten

Alle, die geschrieben haben, stehen auf der Seite **Text** unter **Spieler**. Schalte einen Spieler aus, um seine Nachrichten zu verbergen.

### Hass und Beleidigungen ausblenden

Setzt *** an die Stelle der Wörter: in der Übersetzung, im Originaltext und in Spielernamen. Das ist aus, bis du es einschaltest, getrennt für dich und für deine Zuschauer:

- **Im Spiel:** Öffne **Overlay**, dann **Nachrichten**, und wähle neben **Hass und Beleidigungen ausblenden** **Hasswörter** oder **Hass, Beleidigung, Fluch**.
- **Im Stream:** Dieselbe Auswahl gibt es auf der Seite **Stream**.

Der Filter kennt die üblichen Wörter in vielen Sprachen, auch mit Ziffern oder Sternchen geschrieben, aber kein Filter erwischt alles. Die Seiten **Text** und **Voice** zeigen weiterhin alles.

Um Spieler stummzuschalten, die nicht aufhören, wähle unter **Overlay** und **Nachrichten** neben **Automatisch stummschalten** eine Anzahl Hasswörter. Sie zählt für ein Match, und du kannst es auf der Seite **Text** unter **Spieler** rückgängig machen.

### Sprachchat (Test)

Die App kann auch zeigen, was Mitspieler in anderen Sprachen sagen. Das ist aus, bis du es einschaltest:

1. Öffne die Seite **Voice** und wähle ein Sprachmodell. **Parakeet** ist für die meisten das beste, **GigaAM**, wenn du vor allem auf Russen triffst.
2. Klicke auf **Herunterladen** und warte, bis dort **In Verwendung** steht.
3. Schalte **Sprachchat übersetzen** ein.
4. Spiel. Was in einer anderen Sprache gesagt wurde, erscheint mit [VOICE] davor im Overlay und auf der Seite **Voice**.

Das Spiel kann dadurch langsamer laufen: Der Prozessor arbeitet, während jemand spricht, und es braucht je nach Modell 400 MB bis 2 GB Speicher. Wenn du das merkst, schalte es wieder aus.
Die App wird dadurch nicht größer: Ohne deinen Klick wird nichts geladen. Sie hört nur den Ton von CS2, und auf Wunsch Discord, auf deinem PC, und nimmt nichts auf. Wer spricht, erkennt sie nicht.

| Modell | Download | Falsche Wörter von 100 | Verzögerung | Speicher | Gut zu wissen |
|---|---|---|---|---|---|
| Parakeet v3 | 694 MB | 10 | 0,3 s | 1000 MB | Für die meisten das beste. 25 europäische Sprachen, kein Türkisch |
| Parakeet Ultra | 692 MB | 11 | 0,6 s | 1050 MB | Besser bei Russisch, schwächer bei Polnisch und Deutsch |
| GigaAM | 269 MB | 6 (Russisch) | 0,2 s | 400 MB | Das beste für Russisch. Nur Russisch und Englisch |
| Whisper tiny | 126 MB | mehr als 70 | 0,5 s | 400 MB | Die meisten Sätze sind falsch |
| Whisper base | 183 MB | 40 | 0,8 s | 650 MB | 99 Sprachen. Schwach bei Polnisch und Türkisch |
| Whisper small | 397 MB | 24 | 3 s | 1300 MB | 99 Sprachen. Spät, und belastet den Prozessor stark |
| Whisper turbo | 1059 MB | 9 | 4 s | 2000 MB | Das genaueste und das beste für Türkisch. Spät, und belastet den Prozessor am stärksten |
| Omnilingual | 314 MB | 34 | 0,8 s | 700 MB | 1600 Sprachen. Jedes dritte Wort ist falsch |
| Vosk | 68 bis 180 MB | 23 bis 46 | 0,3 s | 650 MB | 23 Sprachen, immer nur eine. Schont den Prozessor |

Gemessen mit vorgelesenen Sätzen und dem Ton des Spiels dahinter. Echter Sprachchat ist schwieriger.
Modelle mit mehreren Versionen haben eine Auswahlliste. Mit **Eigenes Modell** nutzt du eines, das du schon hast: Wähle den Ordner mit den entpackten Dateien eines Modells für sherpa-onnx oder Vosk.
Der Sprachchat kann im Overlay einen eigenen Kasten mit eigenem Platz und Aussehen haben: Öffne die Seite **Overlay** und schalte **Sprachchat in eigenem Kasten** ein.

**Sprachen weglassen:** Klicke auf der Seite **Voice** neben **Sprachen weglassen** auf **Sprachen wählen** und hake so viele an, wie du willst, zum Beispiel deine eigene. Was darin gesagt wird, wird nirgends übersetzt oder gezeigt. Der Textchat bleibt, wie er ist.

**Falsch gehört?** Klicke auf der Seite **Voice** neben der Zeile auf **Falsch verstanden** und schreib, was wirklich gesagt wurde. Die Zeile wird neu übersetzt, und die App verbessert dieselben Wörter ab jetzt. Das bleibt auf deinem PC.

**Discord:** Schalte auf der Seite **Voice** **Auch Discord zuhören** ein, um auch einen Discord-Anruf zu übersetzen, solange CS2 läuft. Die App hört alles, was Discord abspielt, auch einen Stream, den du dort ansiehst, aber nicht dich. Der Prozessor hat mehr zu tun, wenn in beiden gesprochen wird.
Die App findet Discord und Vesktop selbst. Nutzt du etwas anderes, öffne es und wähle es neben dem Schalter aus.

### Streamen mit OBS

1. Schließe OBS, öffne die Seite **Stream** und klicke auf **Zu OBS hinzufügen**. Du brauchst OBS 28 oder neuer.
2. Starte OBS. Jede Szene mit einer Spiel- oder Fensteraufnahme bekommt eine Ebene namens **CS2 Chat Translation**.
3. Verschiebe, skaliere, verstecke oder lösche sie wie jede andere Quelle. Selbst hinzufügen: **Tools > Add CS2 chat translation to this scene**.

**Wähle, was deine Zuschauer sehen.** Klicke auf der Seite **Stream** neben **Im Stream zeigen** auf **Textchat** oder **Sprachchat**, um es wegzulassen oder zurückzuholen. Das geht auch, während du live bist.

**Etwas Schlimmes im Bild?** Drücke Strg + Alt + F11 oder klicke auf der Seite **Stream** neben **Chat sofort ausblenden** auf **Ausblenden**. Alles verschwindet sofort aus deinem Stream, bis du noch einmal drückst.

**Text und Sprache trennen.** Schalte **Sprachchat in eigener Ebene** ein. Nach wenigen Sekunden hat OBS in jeder Szene mit der Chat-Ebene eine zweite Ebene namens **CS2 Voice Translation**. Verschiebe, skaliere oder verstecke jede in OBS.
Ist **Gleiches Aussehen wie im Spiel** aus, hat jede ihren eigenen Stil: Wähle neben **Einstellungen für** **Textchat** oder **Sprachchat**.

Hast du das Plugin mit einer früheren Version hinzugefügt, schließe OBS, starte diese App und dann OBS wieder.

Schalte **Gleiches Aussehen wie im Spiel** aus, um deinem Stream einen eigenen Stil zu geben, zum Beispiel mit Umriss und ohne Hintergrund.
Lass die App beim Streamen laufen. Bei einer Bildschirmaufnahme ist das normale Overlay schon zu sehen, dann brauchst du das Plugin nicht.

### Aktualisieren

Die App meldet neue Versionen. Selbst nachsehen kannst du unter **Einstellungen** mit **Nach Updates suchen**.

## Gut zu wissen

- **Sprachen:** Die App erkennt alle 202 Sprachen des Übersetzungsmodells. Häufige Sprachen erkennt sie am besten, seltene brauchen ein paar Wörter. Bei sehr kurzen Nachrichten achtet sie darauf, welche Sprachen der Spieler vorher geschrieben hat. Ist es trotzdem unklar, bleibt die Nachricht, wie sie ist.
- **Qualität:** Es ist ein kleines Modell, das auf deinem PC läuft. Große Sprachen sind gut, kleine können holprig sein. Slang klappt am besten auf Englisch, Deutsch, Polnisch, Portugiesisch, Russisch und Türkisch.
- **Ist es sicher?** Die App liest eine Textdatei, die das Spiel schreibt, und zeichnet ein normales Fenster. Sie liest nicht den Speicher des Spiels, ändert keine Spieldateien und schleust nichts ein.
  Sie ist nicht von Valve gemacht oder genehmigt, deshalb kann niemand versprechen, wie Valve sie sieht.
- **Internet:** nur, um einmal das Modell und die Spracherkennung zu laden und einmal am Tag nach einer neuen Version zu suchen. Letzteres lässt sich unter **Einstellungen > Erweitert** abschalten. Wenn du es erlaubst, sendet die App auch Sätze, die sie nicht verstanden hat; siehe unten.

## Wenn etwas nicht klappt

| Problem | Versuch das |
|---|---|
| „Chat-Log in CS2 einschalten“ | Trage `-condebug` in die Startoptionen ein und starte CS2 einmal |
| Keine Nachrichten im Spiel | Die Seite **Text** zeigt jede Nachricht und warum sie nicht zu sehen ist. Normalerweise erscheinen nur Nachrichten in anderen Sprachen; ändern kannst du das auf der Seite **Overlay**. Nutze außerdem randloses Vollbild |
| Die Testnachricht geht, der Chat nicht | Prüfe den Spielordner unter **Einstellungen > Erweitert** |
| Bei einem Tastenkürzel steht „Von anderem Programm belegt“ | Klicke darauf und drücke andere Tasten |
| Die Ebene in OBS ist leer | Starte diese App und warte auf eine Chatnachricht |
| Manche Nachrichten werden nicht übersetzt | Klicke auf der Seite **Text** daneben auf **Übersetzen** und schreib eine Übersetzung |
| Etwas anderes | Klicke auf **Melden** unter **Einstellungen > Info**. Es öffnet sich ein Formular auf GitHub mit der App-Version und den letzten Fehlern, ohne Chatnachrichten oder Namen |

## Übersetzungen verbessern

Die Slang-Listen sind einfache Textdateien in [`cs2trans/slang`](../cs2trans/slang), eine pro Sprache. In [`cs2trans/slang/said`](../cs2trans/slang/said) steht, wie Spieler es in anderen Sprachen als Englisch sagen. Korrekturen von Muttersprachlern sind sehr willkommen: öffne ein Issue oder einen Pull Request.

Neuer und korrigierter Slang kommt einmal am Tag ohne neue Version zu dir: Die App lädt eine kleine Liste von dieser Seite auf GitHub. Ausschalten kannst du das mit **Einstellungen > Übersetzungen verbessern > Täglich neuen Slang holen**.

Die App kann Sätze, die sie nicht verstanden hat, nach einer Sitzung selbst schicken, damit sie in ein Update kommen. Sie fragt vorher und tut es erst, wenn du zustimmst: **Einstellungen > Übersetzungen verbessern > Nach jeder Sitzung automatisch senden**.
Gesendet werden die Nachricht, die Sprachen, die eigene Übersetzung und die App-Version. Keine Spielernamen und nichts über dich; Nachrichten, die Links, Adressen oder lange Zahlen zu enthalten scheinen, werden ausgelassen.

Du kannst sie auch selbst schicken: **Einstellungen > Übersetzungen verbessern > Senden**. Das öffnet hier auf GitHub ein ausgefülltes Issue. Du brauchst ein kostenloses Konto,
und was du schickst, ist öffentlich, also sieh es dir vorher an. Gesendet wird erst, wenn du es abschickst.
Wie die Listen funktionieren und wie du die App selbst startest oder baust, steht in [DEVELOPING.md](DEVELOPING.md) (Englisch).

**Hilf mit, unser eigenes Übersetzungsmodell zu trainieren (standardmäßig aus).** Mit **Einstellungen > Übersetzungen verbessern > Chat und Sprachchat-Mitschriften zum Trainieren des Modells senden** sammelt die App den Spielchat und Mitschriften des Sprachchats und sendet sie nach einer Sitzung. Damit wird ein eigenes Modell für Übersetzung und Lokalisierung trainiert, sonst nichts.
Die App erklärt das vorher und beginnt erst, wenn du zustimmst. Keine Spielernamen, nichts aus Discord, und Nachrichten, die Links, Adressen oder lange Zahlen zu enthalten scheinen, werden ausgelassen. Es ist, was du und andere Spieler geschrieben und gesagt haben, und lässt sich nach dem Senden nicht mehr entfernen.
Mit **Einstellungen > Nur Daten sammeln**, ganz oben auf der Seite, macht die App nur das: kein Overlay, nichts im Stream und keine Übersetzung. Der Sprachchat wird mitgeschrieben, wenn du ein Sprachmodell heruntergeladen hast.

## Danksagung und Lizenzen

- Der Code dieser App: [MIT](../LICENSE). Du darfst ihn nutzen, ändern und weitergeben, auch in eigenen Projekten. Das Übersetzungsmodell hat eine eigene, strengere Lizenz:
- Übersetzungsmodell: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb) von Meta AI, [konvertiert](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) von JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **nur für nicht kommerzielle Nutzung**.
- Die Tabellen, die die Sprachen unterscheiden, und kurze Alltagssätze stammen aus [FLORES-200 and NLLB-Seed](https://github.com/facebookresearch/flores) (Meta AI, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Tatoeba](https://tatoeba.org) ([CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/)), [Wikipedia](https://www.wikipedia.org) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Steam Reviews](https://www.kaggle.com/datasets/kieranpoc/steam-reviews) (kieranpoc, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
- Gebaut mit [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, LGPL 3.0), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) und [Lingua](https://github.com/pemistahl/lingua-py).
- Sprachchat, nur auf Wunsch heruntergeladen: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Vosk](https://alphacephei.com/vosk/) (Apache 2.0), [Silero VAD](https://github.com/snakers4/silero-vad), [Whisper](https://github.com/openai/whisper) (OpenAI, MIT), [Parakeet](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (NVIDIA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [Parakeet Ultra](https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8) (Moondream, CC BY 4.0), [GigaAM](https://github.com/salute-developers/GigaAM) (MIT), [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) (Meta, Apache 2.0).
- Nicht von Valve gemacht oder mit Valve verbunden. Counter-Strike ist eine Marke der Valve Corporation. Das Logo ist ein eigener Entwurf und nutzt nichts von Valve.
- [Datenschutz](PRIVACY.md) · [Code-Signing-Richtlinie](CODE_SIGNING.md) (Englisch)
