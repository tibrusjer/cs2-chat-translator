<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <b>Deutsch</b> · <a href="README.pl.md">Polski</a> · <a href="README.pt.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.tr.md">Türkçe</a></p>
<p align="center">Versteh deine Mitspieler und Gegner. Übersetzt den Chat von Counter-Strike 2 in Echtzeit, in einem Overlay über dem Spiel.<br>
Läuft komplett auf deinem PC: kein Google, kein KI-Dienst, kein Konto.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Für Windows herunterladen</b></a></p>

![Chatnachrichten auf Russisch, Türkisch und Polnisch, daneben ihre Übersetzungen im Overlay](demo.gif)

![Die Seite Chat](chat.png)

## Funktionen

- **Übersetzung in Echtzeit**, in jede von 202 Sprachen.
- **Spricht deine Sprache.** Die App gibt es auf Englisch, Deutsch, Polnisch, brasilianischem Portugiesisch, Russisch und Türkisch.
- **Funktioniert offline.** Das Übersetzungsmodell läuft auf deinem Prozessor. Dein Chat geht an keinen Übersetzungsdienst.
- **Kennt Gamer-Slang** in 17 Sprachen, auch Russisch in lateinischen Buchstaben, dazu Callouts, Waffen und Sätze wie „2 auf B, einer low“.
  Auf Englisch, Deutsch, Polnisch, Portugiesisch, Russisch und Türkisch klingt es so, wie Spieler es sagen.
- **Antworte in ihrer Sprache.** Schreib in deiner; die Übersetzung wird kopiert und kann in den Chat eingefügt werden. Oft gebrauchte Sätze liegen auf einer Taste.
- **Spieler stummschalten**, auf deinem Bildschirm und im Stream, mit einem Tastenkürzel.
- **OBS-Plugin.** Zeigt deinen Zuschauern den übersetzten Chat, auch wenn du nur das Spielfenster aufnimmst.
- **Frei platzierbar**, auf jedem deiner Bildschirme.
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
| Einrichtung | Starten. Keine Administratorrechte nötig | Irgendwo entpacken und `CS2 Chat Translator.exe` starten |
| Übersetzungsmodell | Wird einmal bei der Installation geladen (800 MB) | Wird einmal per Knopf in der App geladen (800 MB) |
| Einstellungen liegen in | `%LOCALAPPDATA%\CS2ChatTranslator` | Ordner `data` neben dem Programm, zusammen mit dem Modell |
| Neue Versionen | Werden aus der App installiert | Werden aus der App installiert (ab 1.4) |

Beides gibt es auf der [Release-Seite](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Windows warnt vielleicht vor einem unbekannten Herausgeber, weil das Programm nicht signiert ist. Wenn du es von der Seite oben hast, wähle **Weitere Informationen** und dann **Trotzdem ausführen**.

## Erste Schritte

1. **Schalte das Chat-Log ein.** Klicke in Steam mit rechts auf Counter-Strike 2, wähle **Eigenschaften** und gib unter **Startoptionen** `-condebug` ein. Das Spiel schreibt dann seine Konsole samt Chat in eine Textdatei, die die App liest.
2. **Nutze randloses Vollbild** in den Videoeinstellungen von CS2. Über echtem Vollbild lässt sich nichts anzeigen.
3. **Starte CS2 Chat Translator.** Beim ersten Mal führt er dich durch diese Schritte und fragt nach deiner Sprache. Die portable Version bittet dich auch, das Übersetzungsmodell zu laden.
4. Klicke auf **Testnachricht zeigen**, um zu sehen, wie es aussieht, und spiel los. Die Schritte findest du wieder unter **Einstellungen > Info**.

Wenn du das Fenster schließt, läuft die App neben der Uhr weiter. Zum Beenden klicke mit rechts auf das Symbol. Das beendet auch den kleinen Helfer, der auf CS2 wartet, bis du die App öffnest oder Windows neu startest. Zeige auf ein ⓘ, um mehr über eine Einstellung zu lesen.

## Benutzung

### Tastenkürzel

| Standard | Funktion |
|---|---|
| Strg + Alt + F7 | Den Verfasser der letzten Nachricht auf dem Bildschirm stummschalten |
| Strg + Alt + F8 | Antwort schreiben |
| Strg + Alt + F9 | Overlay ein- oder ausblenden |
| Strg + Alt + F10 | Overlay verschieben |

Zum Ändern öffne **Einstellungen > Tastenkürzel**, klicke darauf und drücke die neuen Tasten. Rücktaste schaltet es ab, Esc bricht ab.

### Overlay verschieben

Drücke Strg + Alt + F10 oder klicke auf der Seite **Overlay** auf **Verschieben**. Zieh das Feld mit den Beispielnachrichten an eine beliebige Stelle auf einem beliebigen Bildschirm und klicke auf **Fertig**.
Öffne im Match zuerst mit Esc das Menü von CS2, damit du einen Mauszeiger hast.

### Aussehen ändern

Die Seite **Overlay** zeigt jede Änderung sofort. Farben, Layout und Inhalt stehen unter **Weitere Optionen**.

![Die Seite Overlay mit Live-Vorschau](overlay.png)

### Sprache der App

Die App startet in der Sprache von Windows, wenn sie sie kennt, sonst auf Englisch. Ändern kannst du das unter **Einstellungen > Sprache der App**.

Die Texte liegen in [`cs2trans/ui`](../cs2trans/ui), eine Datei pro Sprache, links der englische Text. Sie stammen nicht von Muttersprachlern, Korrekturen sind sehr willkommen:
öffne ein Issue oder einen Pull Request. Lass Wörter in geschweiften Klammern wie `{keys}` unverändert.

### Übersetzungen korrigieren

Die Seite **Chat** zeigt die letzten 200 Nachrichten seit dem Start der App. Ist eine Übersetzung falsch, klicke daneben auf **Bearbeiten** und schreib eine bessere. Die App nutzt ab dann deine.
**Meine Übersetzungen** listet sie auf, dort kannst du sie auch entfernen. Der Chat selbst wird nicht gespeichert: Er ist weg, wenn du die App schließt.

Weißt du nicht, was eine Nachricht bedeutet, klicke auf **Unsicher**. Sie kommt ganz oben auf die Liste der später zu übersetzenden Sätze unter **Einstellungen > Übersetzungen verbessern**. Ein zweiter Klick nimmt sie zurück.

### Antworten

Drücke Strg + Alt + F8, schreib in deiner Sprache und drücke Enter. Die Übersetzung wird kopiert. Öffne den Spielchat, drücke Strg + V und Enter.
Genommen wird die Sprache der letzten fremden Nachricht; mit Tab wählst du eine andere. Die App tippt oder sendet im Spiel nie etwas für dich.

Für oft gebrauchte Sätze öffne das Antwortfenster und drücke **F1** bis **F8**: Der Satz wird sofort übersetzt und kopiert. Eigene schreibst du unter **Einstellungen > Schnellantworten**.

### Stummschalten

Alle, die geschrieben haben, stehen auf der Seite **Chat** unter **Spieler**. Schalte einen Spieler aus, um seine Nachrichten zu verbergen.

### Streamen mit OBS

1. Schließe OBS, öffne die Seite **Stream** und klicke auf **Zu OBS hinzufügen**. Du brauchst OBS 28 oder neuer.
2. Starte OBS. Jede Szene mit einer Spiel- oder Fensteraufnahme bekommt eine Ebene namens **CS2 Chat Translation**.
3. Verschiebe, skaliere, verstecke oder lösche sie wie jede andere Quelle. Selbst hinzufügen: **Tools > Add CS2 chat translation to this scene**.

Schalte **Gleiches Aussehen wie im Spiel** aus, um deinem Stream einen eigenen Stil zu geben, zum Beispiel mit Umriss und ohne Hintergrund.
Lass die App beim Streamen laufen. Bei einer Bildschirmaufnahme ist das normale Overlay schon zu sehen, dann brauchst du das Plugin nicht.

### Aktualisieren

Die App meldet neue Versionen. Selbst nachsehen kannst du unter **Einstellungen** mit **Nach Updates suchen**.

## Gut zu wissen

- **Sprachen:** Die App erkennt nicht lateinische Schriften und 27 Sprachen in lateinischen Buchstaben. Bei sehr kurzen Nachrichten achtet sie darauf, welche Sprachen der Spieler vorher geschrieben hat. Ist es trotzdem unklar, bleibt die Nachricht, wie sie ist.
- **Qualität:** Es ist ein kleines Modell, das auf deinem PC läuft. Große Sprachen sind gut, kleine können holprig sein. Slang klappt am besten auf Englisch, Deutsch, Polnisch, Portugiesisch, Russisch und Türkisch.
- **Ist es sicher?** Die App liest eine Textdatei, die das Spiel schreibt, und zeichnet ein normales Fenster. Sie liest nicht den Speicher des Spiels, ändert keine Spieldateien und schleust nichts ein.
  Sie ist nicht von Valve gemacht oder genehmigt, deshalb kann niemand versprechen, wie Valve sie sieht.
- **Internet:** nur, um einmal das Modell und die Spracherkennung zu laden und einmal am Tag nach einer neuen Version zu suchen. Letzteres lässt sich unter **Einstellungen > Erweitert** abschalten. Wenn du es erlaubst, sendet die App auch Sätze, die sie nicht verstanden hat; siehe unten.

## Wenn etwas nicht klappt

| Problem | Versuch das |
|---|---|
| „Chat-Log in CS2 einschalten“ | Trage `-condebug` in die Startoptionen ein und starte CS2 einmal |
| Keine Nachrichten im Spiel | Die Seite **Chat** zeigt jede Nachricht und warum sie nicht zu sehen ist. Normalerweise erscheinen nur Nachrichten in anderen Sprachen; ändern kannst du das auf der Seite **Overlay**. Nutze außerdem randloses Vollbild |
| Die Testnachricht geht, der Chat nicht | Prüfe den Spielordner unter **Einstellungen > Erweitert** |
| Bei einem Tastenkürzel steht „Von anderem Programm belegt“ | Klicke darauf und drücke andere Tasten |
| Die Ebene in OBS ist leer | Starte diese App und warte auf eine Chatnachricht |
| Manche Nachrichten werden nicht übersetzt | Klicke auf der Seite **Chat** daneben auf **Bearbeiten** und schreib eine Übersetzung |
| Etwas anderes | Klicke auf **Melden** unter **Einstellungen > Info**. Es öffnet sich ein Formular auf GitHub mit der App-Version und den letzten Fehlern, ohne Chatnachrichten oder Namen |

## Übersetzungen verbessern

Die Slang-Listen sind einfache Textdateien in [`cs2trans/slang`](../cs2trans/slang), eine pro Sprache. In [`cs2trans/slang/said`](../cs2trans/slang/said) steht, wie Spieler es in anderen Sprachen als Englisch sagen. Korrekturen von Muttersprachlern sind sehr willkommen: öffne ein Issue oder einen Pull Request.

Die App kann Sätze, die sie nicht verstanden hat, nach einem Match selbst schicken, damit sie in ein Update kommen. Sie fragt vorher und tut es erst, wenn du zustimmst: **Einstellungen > Übersetzungen verbessern > Nach jedem Match automatisch senden**.
Gesendet werden die Nachricht, die Sprachen, die eigene Übersetzung und die App-Version. Keine Spielernamen und nichts über dich; Nachrichten, die Links, Adressen oder lange Zahlen zu enthalten scheinen, werden ausgelassen.

Du kannst sie auch selbst schicken: **Einstellungen > Übersetzungen verbessern > Senden**. Das öffnet hier auf GitHub ein ausgefülltes Issue. Du brauchst ein kostenloses Konto,
und was du schickst, ist öffentlich, also sieh es dir vorher an. Gesendet wird erst, wenn du es abschickst.
Wie die Listen funktionieren und wie du die App selbst startest oder baust, steht in [DEVELOPING.md](DEVELOPING.md) (Englisch).

## Danksagung und Lizenzen

- Der Code dieser App: [MIT](../LICENSE). Du darfst ihn nutzen, ändern und weitergeben, auch in eigenen Projekten. Das Übersetzungsmodell hat eine eigene, strengere Lizenz:
- Übersetzungsmodell: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb) von Meta AI, [konvertiert](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) von JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **nur für nicht kommerzielle Nutzung**.
- Gebaut mit [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) und [Lingua](https://github.com/pemistahl/lingua-py).
- Nicht von Valve gemacht oder mit Valve verbunden. Counter-Strike ist eine Marke der Valve Corporation. Das Logo ist ein eigener Entwurf und nutzt nichts von Valve.
- [Datenschutz](PRIVACY.md) · [Code-Signing-Richtlinie](CODE_SIGNING.md) (Englisch)
