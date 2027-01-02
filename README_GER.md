*[English version](README.md)*

# co-director

Dein eigener kurzer Animationsfilm mit Blender und Claude.

<p align="center">
  <img src="media/demo.webp" width="720" alt="Stummer Ausschnitt aus drei Filmen: ein Dorf aus Klötzchen bei Nacht, ein Filzwesen neben einer riesigen Pusteblume, ein Junge aus Papier im Wald">
  <br>
  <em>Bilder aus drei Filmen, die mit co-director entstanden sind: Klötzchen, Filz und Scherenschnitt (hier noch ohne Ton).</em>
</p>

<p align="center">
  <img src="media/insects.webp" width="640" alt="Stummer Ausschnitt im Stil Anime 1: vier Insekten geben ein Rockkonzert im Stadion">
  <br>
  <em>Aus dem Kurzfilm „Insects“, dem ersten im Stil <a href="styles/anime1/README.md">Anime 1</a> (Ausschnitt, hier stumm).
  <a href="https://www.youtube.com/watch?v=M04EUoycScw">Den ganzen Film auf YouTube ansehen</a>.
  Die Figuren beruhen auf Zeichnungen von <a href="https://www.instagram.com/gelwert">@gelwert</a>, verwendet mit Erlaubnis.</em>
</p>

<p align="center">
  <img src="media/red_thread.webp" width="640" alt="Stummer Ausschnitt im Aquarell-Stil: ein Kind und eine getigerte Katze spielen mit einem roten Wollknäuel, erst im Zimmer, dann auf einer Wiese, und ruhen abends unter einem Baum">
  <br>
  <em>Aus dem Kurzfilm „The Red Thread“, dem ersten im Stil <a href="styles/watercolor/README.md">Aquarell</a> (Ausschnitt, hier stumm).
  <a href="https://www.youtube.com/watch?v=scfT83E4Dr8">Den ganzen Film auf YouTube ansehen</a>.</em>
</p>

**Filme ansehen:** Fertige Filme, die mit co-director entstanden sind, findest du auf dem YouTube-Kanal
[co-director-films](https://www.youtube.com/channel/UCutqEZuKvbpaDhNIdZMmI8A). Weitere folgen:

- [„The Bell Tower“](https://www.youtube.com/watch?v=IPLFfbQ6nZU) (Klötzchen)
- [„Insects“](https://www.youtube.com/watch?v=M04EUoycScw) (Anime)
- [„The Firefly“](https://www.youtube.com/watch?v=_9xqjuztflk) (Scherenschnitt)
- [„The Dandelion“](https://www.youtube.com/watch?v=EJdpJiJUeSc) (Filz)
- [„The Red Thread“](https://www.youtube.com/watch?v=scfT83E4Dr8) (Aquarell)
- [„Kairen vs. Vorath“](https://www.youtube.com/watch?v=9F5m9B8Yvx8) (Anime-Kampf)

Du sagst, was du sehen willst. Claude baut den Film, zeigt dir Bilder und fragt, bevor es weitergeht.
Du musst **nicht programmieren, keinen Code lesen und Blender nicht bedienen**. Du führst Regie, Claude ist dein Co-Regisseur.

**Mit ChatGPT statt Claude:** Derselbe Ablauf funktioniert auch mit Codex, dem Teil von ChatGPT, der auf deinem Computer arbeitet. Wo auf dieser
Seite Claude steht, lies ChatGPT. Wie du anfängst, steht unter [Mit ChatGPT (Codex)](#mit-chatgpt-codex), mit einer
[Schritt-für-Schritt-Anleitung für Windows und eigene Zeichnungen](#schritt-für-schritt-eigene-figuren-mit-chatgpt-unter-windows).
Das ist neu, ein ganzer Film ist so noch nicht entstanden.

Für den ersten Film gilt: **eine Szene, höchstens 30 Sekunden** (der „kurze Weg“). Sechs Stile sind dabei: Klötzchen (Voxel, der
leichteste Einstieg), Scherenschnitt, Filz, zwei Anime-Stile und Aquarell.
Der zweite Anime-Stil (`anime2`, Kämpfe mit Auren und Energiestrahlen) ist schwieriger als die anderen: Rechne mit mehr Feinarbeit. Für einen
eigenen Stil oder einen wie in einem Film, den du kennst, bietet dir Claude Referenzbilder zur Auswahl an und stellt sie neben die eigenen Bilder, bis
du zufrieden bist ([docs/NEW_STYLE.md](docs/NEW_STYLE.md), bisher für einen ganzen Film benutzt, „The Red Thread“). Der Film selbst kann in
jeder Sprache sein.

> **Stand:** in Arbeit. Du musst nicht programmieren, aber für die einmalige Installation der Programme brauchst du vielleicht noch das Terminal.
> Der Ablauf ist an einem deutschen Film entstanden und wurde danach ins Englische übersetzt. Filme sind damit bisher nur auf macOS und mit Claude
> entstanden, Windows und ChatGPT (Codex) sind neu. Weder die englische Fassung noch das Plugin hat bisher ein Neuling ganz durchgespielt.
>
> **Ton ist in der Beta-Phase:** Das Erzeugen und Finden von Geräuschen wird noch ausprobiert. Ein Kurzfilm bekommt noch keinen Ton, er ist stumm.
> Du bekommst aber eine **Tonliste** (`./film cue-sheet`) zum Abhaken: jedes Geräusch aus der Shotliste, mit Zeit und dem, was zu sehen ist.

Die Dokumente hinter den Links sind auf Englisch. Mit dir spricht der Assistent in deiner Sprache.

## Was du unterwegs siehst
Bilder aus einem 30 Sekunden langen Testfilm in Filz. Du schaust, sagst, was du möchtest, und Claude macht weiter.

**Figuren prüfen**, ein Bild je Figur (auf Wunsch mit zwei Varianten zur Auswahl):

<img src="media/characters.webp" width="720" alt="Zwei Filzfiguren nebeneinander: eine kleine rosa mit langen Schlappohren und eine große, schlafende blaue">

**Storyboard prüfen**, bevor etwas im Detail gebaut wird: ein grobes Bild je Einstellung, dazu, was passiert und was man hört.

<img src="media/storyboard.webp" width="720" alt="Storyboard-Bogen mit sieben Einstellungen des Films, jede mit Handlung und Ton">

**Direkt ins Bild kommentieren**, wenn die Vorschau da ist:

<img src="media/review.webp" width="720" alt="Review-Werkzeug im Browser: ein Filmbild mit Kommentar-Markierungen und einem Kommentar, der gerade getippt wird">

## Warum es das gibt
Ich wollte etwas Neues lernen, ohne vorher Blender beherrschen zu müssen, denn das ist eine anspruchsvolle Fähigkeit für sich. co-director ist das
Ergebnis dieses Versuchs. Du installierst es als Claude-Plugin, aber es ist **mehr als ein klassischer Skill**: Jeder Film bekommt einen eigenen
Ordner mit Ablauf, Werkzeugen, Film-Agenten und ein paar Skills.

Was sich beim Bauen gezeigt hat:

- **Ihr erschafft den Film zusammen.** Du bringst die Idee und das Auge mit, Claude baut. Du schaust, sagst, was nicht stimmt, und der Film wird
  Runde für Runde besser.
- **Früh zeigen.** Ein grobes Storyboard zu ändern ist viel billiger, als eine fertige Szene zu ändern.
- **Frische Augen sehen mehr.** Ein Kritiker, der deine Geschichte nicht kennt, schaut die Bilder an und sagt, was er wirklich versteht.
- **Tokens sparen lohnt sich.** Siehe unten.

### Wie der Ablauf Tokens spart
Bei jedem Schritt in einem Chat wird das ganze Gespräch noch einmal gelesen. Am teuersten sind deshalb lange Chats voller Bilder. Während der Ablauf
entstand, flossen zeitweise etwa 95 % aller Tokens in das erneute Lesen des Verlaufs. Das tut der Ablauf dagegen:

- **Kurze Sitzungen:** ein Schritt oder eine Szene je Sitzung, dann eine neue, die mit einer kurzen Übergabe (`HANDOVER.md`) beginnt.
- **Erst Zahlen, dann Bilder:** Skripte prüfen zuerst Bildausschnitt, Sichtbarkeit und Helligkeit und melden nur Probleme. Erst danach schaut
  Claude Bilder an, gebündelt auf einem Kontaktbogen.
- **Erst billige Vorschauen:** einzelne Standbilder, dann eine kleine Vorschau, und die volle Auflösung nur für freigegebene Szenen.
- **Warten kostet fast nichts:** Gerendert wird auf deinem Computer, das kostet keine Tokens. Claude wartet darauf, ohne ständig nachzufragen.
- **Kritiker sparsam einsetzen:** Eine Runde mit Kritikern ist teuer, deshalb gibt es sie nur dort, wo sie sich lohnt.
- **Kleine Dokumente und ein passendes Modell:** Was Claude lesen muss, bleibt kurz, und Routinearbeit macht ein günstigeres Modell.

Einzelheiten: [docs/LOOP.md](docs/LOOP.md) und [docs/WORKING_RULES.md](docs/WORKING_RULES.md).

## Inhalt
1. [Was du brauchst](#1-was-du-brauchst-einmal)
2. [Plugin hinzufügen](#2-plugin-hinzufügen-einmal)
3. [Einen Kurzfilm starten](#3-einen-kurzfilm-starten)
4. [Was dann passiert](#4-was-dann-passiert)
5. [Einen längeren Film als Projekt starten](#5-einen-längeren-film-als-projekt-starten)

Außerdem: [Was du unterwegs siehst](#was-du-unterwegs-siehst) · [Warum es das gibt](#warum-es-das-gibt) · [Ohne das Plugin](#ohne-das-plugin) ·
[Mit ChatGPT (Codex)](#mit-chatgpt-codex) · [Eigene Figuren mit ChatGPT unter Windows](#schritt-für-schritt-eigene-figuren-mit-chatgpt-unter-windows) ·
[Wenn etwas klemmt](#wenn-etwas-klemmt) · [Was in diesem Ordner liegt](#was-in-diesem-ordner-liegt) · [Lizenz](#lizenz)

Menüs und Knöpfe stehen hier mit ihren englischen Namen. In deiner App können sie übersetzt sein.

## 1. Was du brauchst (einmal)
- Einen Mac oder einen Windows-PC (neu: Die Werkzeuge sind dort getestet, ein ganzer Film nicht. Schritte in
  [docs/INSTALLATION.md](docs/INSTALLATION.md#windows)). Linux ist nicht getestet.
- Für ChatGPT siehe [unten](#mit-chatgpt-codex), sonst ein bezahltes Claude-Konto (Pro oder höher) und die **Claude-App** für den Mac: <https://claude.ai/download>
- **Git**, bevor du das Plugin hinzufügst: Öffne die App „Terminal“ (Cmd+Leertaste, „Terminal“ tippen), füge `xcode-select --install` ein, drücke
  Enter und bestätige das Fenster. Wenn dort steht, dass die Werkzeuge schon installiert sind, bist du fertig. Meist kommt **Python 3** gleich mit.
- **Blender** (getestet mit 5.2 LTS) von <https://www.blender.org/download/>, in den Ordner **Programme** gezogen.
- **Pillow** (eine Erweiterung für Python) und **ffmpeg**, beide mit [Homebrew](https://brew.sh): `brew install pillow ffmpeg`

Außer Git musst du nichts davon vorher installieren: Wenn du deinen ersten Film startest, prüft Claude, was fehlt, und hilft dir.
Einzelheiten: [docs/INSTALLATION.md](docs/INSTALLATION.md). Ton (Beta, nur bei längeren Filmen) braucht zusätzlich einen kostenlosen
[API-Schlüssel von Freesound](https://freesound.org/apiv2/apply) und die Python-Erweiterung numpy.

## 2. Plugin hinzufügen (einmal)
**In der Claude-App:** Wähle **Plugins** in der Seitenleiste (oder **Customize**, dann **Plugins**), dann **Add** → **Add marketplace**, gib
`Phil5888/co-director` ein und füge daraus **co-director** hinzu.

**Oder im Terminal**, wenn `claude` dort installiert ist:
```bash
claude plugin marketplace add Phil5888/co-director && claude plugin install co-director@co-director
```

Später eine neuere Version holen: auf der Seite Plugins **Check for updates** wählen, oder im Terminal
`claude plugin marketplace update co-director && claude plugin update co-director@co-director`.

## 3. Einen Kurzfilm starten
Eine Szene, höchstens 30 Sekunden, immer nur ein Chat auf einmal. Nimm diesen Weg für deinen ersten Film.

1. Lege einen neuen, leeren Ordner für deinen Film an, ohne Leerzeichen und Umlaute im Namen, zum Beispiel `mein_erster_film`.
2. Starte die Claude-App, wähle oben den Reiter **Code** (nicht Chat, nicht Cowork) und beginne eine neue Sitzung.
3. Wähle „Local“ (dein Mac) und diesen Ordner **direkt am Eingabefeld**, bevor du die erste Nachricht schickst. Je nach Version der App:
   - **Eingabefeld in der Mitte des Fensters:** Wähle im ersten Menü darunter (Ordner) **Open a folder** und nimm deinen Ordner.
     Im zweiten Menü, **Runs on**, wähle **Local**.
   - **Eingabefeld unten:** Klicke in der Zeile darunter (ältere Versionen: darüber) ganz links auf die Umgebung, dort steht vielleicht „Cloud“,
     und wähle den obersten Eintrag der Gruppe **Local**. Daneben, beim Projektordner, wähle **Open folder…** und deinen Ordner.
4. Modell **Sonnet**. Falls es eine Einstellung für den Effort gibt: **Medium**.
5. Schreib:
```text
/co-director:new-film Ich möchte einen kurzen Animationsfilm machen. Ich kann nicht programmieren und kenne Blender nicht.
Meine Idee: <erzähl in ein paar Sätzen, was du sehen willst>
```

Claude prüft deinen Computer, fragt nach der Sprache deines Films und baut den Filmordner. Ein **claude.ai-Projekt brauchst du nicht**.

Wenn Claude um Erlaubnis bittet, einen Befehl auszuführen, ist das normal. Wirst du gefragt, ob etwas außerhalb deines Filmordners gelöscht oder
geändert werden darf, frag zuerst nach, wofür.

## 4. Was dann passiert
| Schritt | Du bekommst | Du sagst |
|---|---|---|
| Briefing | eine Seite mit dem Plan | „passt“ oder was nicht stimmt |
| Figuren (falls es welche gibt) | ein Bild je Figur | „passt“ oder was nicht stimmt |
| Einstellungen | eine Liste: was wann zu sehen ist | „passt“ oder was nicht stimmt |
| Storyboard | ein grobes Bild je Einstellung | „passt“ oder was nicht stimmt |
| Vorschau | den Film in kleiner Auflösung | Änderungswünsche oder „passt“ |
| Endrender | den fertigen Film (`renders/final/S01.mp4` in deinem Filmordner) | fertig |

**Nach dem Storyboard entscheidest du**, wie der Film bis zur Vorschau gebaut wird:
- **Schritt für Schritt** (wie bisher): Du kannst früh eingreifen, musst aber dabei sein.
- **In einem Rutsch mit `/goal`:** Claude arbeitet allein, bis die Vorschau da ist, und du kannst weggehen. Ob sie fertig ist, prüft ein zweites
  Modell, das nur den Chat liest und keine Bilder sieht. Bildfehler fallen also erst auf, wenn du schaust, und sie zu beheben kann mehr Tokens
  kosten. Claude gibt dir den Befehl zum Einfügen. An einem echten Film noch nicht ausprobiert.

In beiden Fällen wird nichts in voller Qualität gerendert, bevor du „passt“ sagst.

**Neue Chats:** Ein langer Chat wird teuer. Bei einem Kurzfilm bittet dich Claude deshalb nach dem Storyboard, nach der ersten Vorschau und nach jeder
zweiten Änderungsrunde, eine neue Sitzung zu starten. Den Satz, den du schicken sollst, bekommst du dazu.

**Hör auf, wann du willst.** Schreib einfach zum Beispiel: „Wir hören hier auf, ich muss schlafen.“ Claude hält dann in der Übergabe (`HANDOVER.md`)
fest, wo ihr steht und was als Nächstes kommt. Zum Weitermachen an einem anderen Tag: denselben Ordner im Reiter Code öffnen, neue Sitzung,
„Lies HANDOVER.md und mach weiter.“

Claude rendert die Bilder selbst und sagt dir vorher Bescheid. Wenn du lieber die Render-Warteschlange benutzt, sag das.

**Direkt ins Bild kommentieren** (freiwillig, Claude weist dich nach der Vorschau darauf hin): Doppelklicke im Finder in deinem Filmordner auf
„Start film.command“, lass das Fenster offen, kommentiere im Browser und schreib dann „Ich habe kommentiert“ an Claude.
Anleitung: [docs/REVIEW.md](docs/REVIEW.md).

## 5. Einen längeren Film als Projekt starten
Für mehrere Szenen oder mehr als 30 Sekunden gilt der volle Ablauf ([docs/NEW_PROJECT.md](docs/NEW_PROJECT.md)). Ein langer Chat wird teuer, weil
Claude den ganzen Verlauf immer wieder liest. In einem **Projekt mit Koordinator** sprichst du mit einem Chat, dem Koordinator. Er startet für jeden
Schritt einen eigenen Thread und behält den Überblick.

Projekte sind eine Beta von Claude und noch nicht in jedem Konto freigeschaltet. Menüs können anders heißen, maßgeblich ist die
[offizielle Anleitung](https://code.claude.com/docs/en/claude-projects). Mit einem Neuling ist dieser Weg noch nicht ausprobiert.

Blender läuft nur auf deinem Mac, deshalb müssen die Threads **auf deinem Computer** arbeiten, nicht in der Cloud. Ein GitHub-Konto brauchst du dafür nicht.

[Füge zuerst das Plugin hinzu](#2-plugin-hinzufügen-einmal) und lege in deinem Benutzerordner unter `repos` einen neuen, leeren Ordner
`mein_langer_film` an. Dann:

1. Stelle in der Claude-App unter **Settings**, bei Claude Code, **Remote Control** auf **Only start new sessions** und füge `mein_langer_film` der
   Liste **Folders** hinzu. Ebenfalls dort: Stelle **Keep computer awake for Claude Code** auf **While Remote Control is on**.
2. Wähle im Reiter **Code** links **Projects** (sonst unter **More**), dann **New project**. Gib einen Namen ein, lass **Project coordinator**
   eingeschaltet und wähle kein Repository.
3. Füge im Projekt, am Zahnrad unter **Project settings → General → Project instructions**, das hier ein:
   ```text
   Wir machen einen Animationsfilm. Der Filmordner ist ~/repos/mein_langer_film auf meinem Mac.
   Jeder Thread arbeitet auf meinem Mac in diesem Ordner, nicht in der Cloud, und liest zuerst HANDOVER.md und AGENTS.md.
   Immer nur ein Thread auf einmal. Am Ende überschreibt er HANDOVER.md.
   Ein Thread sagt, wie lange ein Render dauert. Der Koordinator prüft laufende Threads, wenn ich schreibe und wenn einer länger braucht als angesagt.
   Ich kann nicht programmieren und kenne Blender nicht: erkläre Fachwörter, führe Befehle selbst aus.
   Freigaben kommen nur von mir.
   ```
4. Schick diesen Startprompt in den Projektchat (ergänze die letzte Zeile):
   ```text
   Ich möchte einen längeren Animationsfilm machen. Starte einen Thread auf meinem Mac im Ordner ~/repos/mein_langer_film.
   Benutze in diesem Thread den Skill co-director:new-film: Er legt den Film in diesem Ordner an, als längeren Film (nicht der kurze Weg),
   und beginnt mit dem Briefing, immer nur eine Frage auf einmal.
   Zeig mir nach jedem Schritt, was ich ansehen oder freigeben soll, und warte auf mein OK, bevor der nächste beginnt.

   Meine Idee: <erzähl in ein paar Sätzen, was du sehen willst>
   ```

Tippe `/co-director:new-film` nicht in den Projektchat: Der Koordinator läuft in der Cloud, und dort gibt es kein Blender. Die Arbeit macht der Thread
auf deinem Mac. Wenn er sagt, dass er den Skill nicht kennt, füge das Plugin wie in [Schritt 2](#2-plugin-hinzufügen-einmal) im Terminal hinzu und bitte
den Koordinator, einen neuen Thread zu starten.

Wenn Claude fragt, ob es in dem Ordner arbeiten darf, wähle **Allow once** oder erlaube den Ordner dauerhaft. Threads auf deinem Mac führen Befehle
meist **ohne Rückfrage** aus (Auto-Modus). Die App muss offen und der Mac wach bleiben.

**Ohne Projekt (einfacher):** Fang an wie in [Schritt 3](#3-einen-kurzfilm-starten), sag, dass du einen längeren Film willst, wenn Claude nach der
Länge fragt, und starte dann je Schritt oder Szene eine **neue Sitzung** im selben Ordner: „Lies HANDOVER.md und mach weiter.“

## Ohne das Plugin
Dasselbe mit ein paar Befehlen im **Terminal** (Cmd+Leertaste, „Terminal“ tippen, Enter): Zeile kopieren, einfügen, Enter drücken.

### Ein Kurzfilm
1. Hol dir den Ordner mit den Werkzeugen, hier `~/repos/co-director` (`~` ist dein Benutzerordner), und prüfe deinen Computer:
   ```bash
   mkdir -p ~/repos && cd ~/repos && git clone https://github.com/Phil5888/co-director.git
   cd ~/repos/co-director && ./film doctor
   ```
   Steht am Ende „Everything important is there.“, mach weiter. Sonst sagt jede Zeile mit `MISSING`, was zu tun ist. Führe danach `./film doctor`
   noch einmal aus. Zeilen mit `NOTE` kannst du überspringen.
2. Lege deinen Film an. Den Ordner darf es noch nicht geben, oder er muss leer sein.
   ```bash
   cd ~/repos/co-director && git pull && ./film new-project ~/repos/mein_erster_film --short --lang de
   ```
3. Öffne `mein_erster_film` im Reiter Code wie in [Schritt 3](#3-einen-kurzfilm-starten) und schick stattdessen das hier (ergänze die letzte Zeile):
   ```text
   Ich möchte einen kurzen Animationsfilm machen. Ich kann nicht programmieren und kenne Blender nicht.
   Lies HANDOVER.md und AGENTS.md und beginne mit dem Briefing.
   Führe mich Schritt für Schritt: immer nur eine Frage auf einmal, erkläre Fachwörter, führe Befehle selbst aus.
   Wenn ich etwas ansehen oder freigeben soll, öffne mir das Bild oder Video und sag mir, was ich antworten kann.

   Meine Idee: <erzähl in ein paar Sätzen, was du sehen willst>
   ```

### Ein längerer Film als Projekt
Lege den Film **ohne** `--short` an:
```bash
cd ~/repos/co-director && git pull && ./film new-project ~/repos/mein_langer_film --lang de
```
Richte dann das Projekt ein wie in [Schritt 5](#5-einen-längeren-film-als-projekt-starten) und schick stattdessen diesen Startprompt:
```text
Ich möchte einen längeren Animationsfilm machen. Starte einen Thread auf meinem Mac im Ordner ~/repos/mein_langer_film.
Er soll HANDOVER.md und AGENTS.md lesen und mit dem Briefing beginnen: immer nur eine Frage auf einmal.
Zeig mir nach jedem Schritt, was ich ansehen oder freigeben soll, und warte auf mein OK, bevor der nächste beginnt.

Meine Idee: <erzähl in ein paar Sätzen, was du sehen willst>
```

## Mit ChatGPT (Codex)
Du brauchst die **ChatGPT-App für den Computer** (Mac oder Windows) und ein Konto mit Codex, für einen Film Plus oder mehr.
1. Installiere die Programme: [docs/INSTALLATION.md](docs/INSTALLATION.md), für Windows steht es auf Deutsch [weiter unten](#a-programme-installieren-einmal).
   Mindestens **Git** zuerst, beim Rest kann Codex helfen.
2. Lege einen neuen, leeren Ordner an, zum Beispiel `mein_erster_film`, öffne ihn in der App unter **Codex** als Projekt und sag, dass du ihm vertraust.
   Berechtigung: **Ask for approval**, oder **Approve for me** für weniger Rückfragen. Nicht „Full access“.
3. Schick das hier (ergänze die letzte Zeile). Es holt co-director, ein Plugin ist also nicht nötig:
   ```text
   Ich möchte einen kurzen Animationsfilm machen. Ich kann nicht programmieren und kenne Blender nicht.
   Hole https://github.com/Phil5888/co-director mit git in den Ordner "repos/co-director" in meinem Benutzerordner (wenn er schon da ist: git pull).
   Lies dann darin skills/new-film/SKILL.md und docs/ASSISTANTS.md und folge dem Skill. Der Film kommt in den Ordner, der hier geöffnet ist.
   Führe mich Schritt für Schritt: immer nur eine Frage auf einmal, erkläre Fachwörter, führe Befehle selbst aus.

   Meine Idee: <erzähl in ein paar Sätzen, was du sehen willst>
   ```

Oder installiere das Plugin im Terminal, `codex plugin marketplace add Phil5888/co-director` und `codex plugin add co-director@co-director`, und wähle
in einem neuen Chat den Skill **new-film**. Was anders ist als bei Claude: [docs/ASSISTANTS.md](docs/ASSISTANTS.md). Beide dürfen abwechselnd am
selben Film arbeiten.

## Schritt für Schritt: eigene Figuren mit ChatGPT unter Windows
Für alle, die eigene, von Hand gezeichnete Figuren zum Leben erwecken wollen. Du zeichnest und entscheidest, ChatGPT baut. Dieser Weg ist neu und noch
nicht mit einem ganzen Film erprobt. Wenn etwas hakt, kopiere die Fehlermeldung einfach in den Chat.

### A. Programme installieren (einmal)
1. Öffne das Startmenü, tippe **PowerShell** und öffne „Windows PowerShell“.
2. Kopiere diese Zeilen hinein und drücke Enter. Beantworte Fragen mit **J** (englisch: Y) und Nachfragen von Windows mit „Ja“.
   ```powershell
   winget install --id Git.Git -e
   winget install --id Python.Python.3.13 -e
   winget install --id Gyan.FFmpeg -e
   winget install --id BlenderFoundation.Blender -e
   ```
3. Schließe PowerShell und öffne es neu. Sonst findet es die neuen Programme nicht.
4. Trage hier deinen Namen und deine Mail-Adresse ein. Sie bleiben auf deinem Computer, solange du nichts hochlädst.
   ```powershell
   py -m pip install pillow
   git config --global user.name "Dein Name"
   git config --global user.email "deine@mail.example"
   ```
5. Installiere die **ChatGPT-App** aus dem Microsoft Store und melde dich an. War sie schon offen, starte sie jetzt neu.

### B. Zeichnungen vorbereiten
- Fotografiere oder scanne jede Figur gerade von oben, bei gleichmäßigem Licht, ohne Schatten.
- Eine Datei je Figur, mit einfachem Namen, zum Beispiel `fuchs.jpg`.
- Hilfreich, aber kein Muss: die Figur von der Seite, ein zweiter Gesichtsausdruck, deine Wunschfarben.

### C. Ordner anlegen und öffnen
1. Lege in deinem Benutzerordner (`C:\Users\DEIN_NAME`) einen leeren Ordner `meine_figuren` an. Nicht in OneDrive, und ohne Leerzeichen oder
   Umlaute im Namen.
2. Öffne in der ChatGPT-App **Codex** und dort diesen Ordner als Projekt. Wenn die App fragt, ob du dem Ordner vertraust: ja.
3. Stelle unter dem Eingabefeld die Berechtigung auf **Ask for approval** (jedes Mal fragen). „Full access“ bitte nicht.
4. Wenn die App die Windows-Sandbox mit Administratorrechten einrichten will, lass es zu. Ohne diese Einrichtung laufen die Film-Befehle nur mit
   Extra-Erlaubnis.

### D. Startprompt senden
```text
Ich möchte aus meinen eigenen, von Hand gezeichneten Figuren einen Stil für kurze Animationsfilme entwickeln. Ich kann nicht programmieren und kenne Blender nicht.

Hole https://github.com/Phil5888/co-director mit git in den Ordner "repos/co-director" in meinem Benutzerordner (wenn er schon da ist: git pull).
Lies darin skills/new-film/SKILL.md und docs/ASSISTANTS.md (auch den Teil zu Windows) und folge dem Skill.
Der Film kommt in den Ordner, der hier geöffnet ist. Filmsprache Deutsch, kurzer Film (--short), eigener Stil (--style own).
Nach dem Anlegen geht es nach docs/NEW_STYLE.md weiter, Abschnitt "Own drawings". Ich lege dir meine Zeichnungen in references/characters.
Beginne mit einer einzigen Figur. Ziel ist ein Testbild der Figur neben meiner Zeichnung und danach ein kurzer Bewegungstest, noch kein ganzer Film.
Führe mich Schritt für Schritt: immer nur eine Frage auf einmal, erkläre Fachwörter, führe Befehle selbst aus. Wenn ich etwas ansehen oder freigeben soll, öffne mir das Bild oder Video.
```

ChatGPT fragt am Anfang mehrmals, ob es etwas außerhalb des Ordners tun darf, zum Beispiel co-director herunterladen, den Film anlegen oder Blender
starten. Das ist normal. Wenn dir etwas komisch vorkommt, frag erst: „Wofür brauchst du das?“

### E. So geht es weiter
1. ChatGPT legt das Projekt an und stellt dir Fragen zu deiner Idee.
2. Du legst deine Zeichnungen in den Ordner `references\characters`.
3. Du entscheidest, ob die Figur wie deine Zeichnung aussehen oder räumlich werden soll.
4. Du bekommst deine Zeichnung und das gebaute Bild nebeneinander und sagst, was nicht stimmt, zum Beispiel „Zeile 2: Augen zu klein“.
5. Wenn es passt, kommt ein kurzer Bewegungstest.

### F. Aufhören, weitermachen, neuer Chat
Zum Aufhören schreibst du: „Wir hören für heute auf.“ Zum Weitermachen öffnest du denselben Ordner, startest einen neuen Chat und schreibst:
```text
Lies HANDOVER.md und mach weiter.
```
Lange Chats verbrauchen viel von deinem Kontingent. Deshalb bittet dich ChatGPT an festen Stellen, einen neuen Chat zu starten. Öffne ihn im selben
Ordner und schick denselben Satz, es geht nichts verloren. Wird ein Chat sehr lang und es kommt kein Hinweis, schreib: „Mach die Übergabe für einen
neuen Chat.“

### G. Wenn unter Windows etwas klemmt
- **Ein Programm wird nicht gefunden:** ChatGPT-App schließen und neu öffnen.
- **Prüfen, ob alles da ist:** Schreib „Führe ./film doctor aus und hilf mir bei allem, was fehlt.“
- **Fehler mit „signal pipe“ oder „Win32 error 5“:** Schreib „Führe den Befehl bitte noch einmal außerhalb der Sandbox aus“ und erlaube es.
- **Der PC schläft beim Rechnen ein:** Schalte unter Einstellungen → System → Strom den Ruhezustand aus.

## Wenn etwas klemmt
- Schreib an Claude: „Das verstehe ich nicht, erklär es einfacher“ oder „Stopp“.
- `./film doctor` im Filmordner sagt, ob etwas fehlt: `cd ~/repos/mein_erster_film && ./film doctor`
- Kopiere Fehlermeldungen einfach in den Chat.
- Etwas war umständlich oder könnte besser sein? Sag dem Assistenten „Notier das für co-director“. Er sammelt solche Punkte in
  `docs/IMPROVEMENTS.md` in deinem Film (`./film improve`), von selbst wird nichts verschickt. Gib sie gern als
  [Issue](https://github.com/Phil5888/co-director/issues) weiter.

## Was in diesem Ordner liegt
| Ordner | Inhalt |
|---|---|
| `docs/` | der Ablauf: Phasen und Freigaben, Kritik, Überarbeitung, Render-Schleife ([docs/README.md](docs/README.md)) |
| `tools/` | `film` (alle Befehle) und die Werkzeuge dahinter |
| `template/` | das Grundgerüst eines neuen Films |
| `styles/` | Stil-Pakete: `voxel` (Klötzchen), `papercut` (Scherenschnitt), `felt` (Filz), `anime1`, `anime2`, `watercolor` (Aquarell) ([styles/README.md](styles/README.md)) |
| `film-agents/`, `film-skills/` | Agenten und Skills (`film-*`), die jeder Film bekommt |
| `media/` | die Ausschnitte und Bilder dieser Seite (kommen nicht in die Filme) |
| `.claude-plugin/`, `skills/` | das Plugin für Claude und Codex: ein Skill, der einen neuen Film startet (`/co-director:new-film`) |

Jeder neue Film bekommt eine Kopie dieses Ordners (ohne die Dateien des Plugins und `media/`) als `co-director/` und einen Befehl `./film`. Ein Update
des Plugins ändert deshalb nur Filme, die du danach anlegst, nicht die, die du schon hast. Was zu einem einzelnen Film gehört (Geschichte, Shotliste,
Kritik, Protokolle, eigene Werkzeuge), gehört nie hierher. Ändere den Ablauf hier, nicht in der Kopie eines Films.

## Lizenz
MIT, siehe [LICENSE](LICENSE).
