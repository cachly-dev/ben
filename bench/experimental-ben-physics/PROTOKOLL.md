# Protokoll: Ben physics (FWHT mit 2 Bit, kleiner Kreuzscorer, kNN-Gedächtnis)

Geschrieben am 23.12.2026, **bevor eine Gütezahl dieses Versuchs vorlag**. Bis dahin liefen nur Datenabruf, Pool-Bau und das
Einbetten. Spätere Änderungen stehen mit Grund unter „Abweichungen“ in `REPORT.md`.

## Gemeinsamer Boden

- **Pool:** der von `bench/jev-fair` (PR #1925): BM25+ Top 20, sechs Plätze, 300 Fragen je Platz (SciFact 298). Für genau diese
  Fragen liegen dort die Rangfolgen von Jev 1.14.0 und bge-reranker-v2-m3. Beide werden gelesen, nicht neu gemessen.
- **Ben v2:** Rezept aus `ben-v2-2026-12.md` ohne Lehrer, auf diesem Pool neu gelernt, ohne den gemessenen Platz.
- **Gewählt** wird nur auf Strom-Fragen. Die Auswertungsfragen laufen je Hypothese einmal am Ende.
- **Kennzahl:** nDCG@10 in Punkten. Gepaartes Bootstrap, 10 000 Ziehungen, Keim 20261223, 95 %, im Chat über Gespräche.
- **Zeit:** ein Thread, Median und p99. Der Encoder der Frage steht extra, er ist in keiner der drei Schranken enthalten.
- **Nicht blind:** Werte von Jev, bge und Ben v1/v2 auf ähnlichen Pools waren bekannt.
- Die im Auftrag genannten Lücken (SciFact −4,1, LoCoMo −6,3) stehen in keinem Bericht im Repo. Es zählt, was hier gemessen wird.

## H1: Walsh-Hadamard-Drehung und 2 Bit je Dimension

Erwartung aus der Theorie: Der Fehler des RaBitQ-Schätzers ist `√((1−a²)/a²)/√(D−1)` mit `a = <x, Code>`. Für zufällig gedrehte
Vektoren ist `a² = 2/π` (1 Bit) und `a² ≈ 0,88` (4 Stufen). Bei D = 384 sind das 0,039 und 0,019: 2 Bit halbieren den Fehler.

| Tor | Schwelle |
|---|---|
| H1a Güte | MaxSim mit 2 Bit und Drehung verliert auf SciFact höchstens 0,3 Punkte gegen f32, im Mittel der sechs höchstens 0,3 |
| H1b Zeit | Median unter 1,0 ms für alle Kandidaten einer Frage, ein Thread |
| H1c Nutzen | Ben v2 plus dieses MaxSim ist im Mittel mindestens 0,5 Punkte besser als Ben v2 |
| Kontrolle | Drehung gegen keine Drehung: bringt die Drehung etwas? |

## H2: kleiner Kreuzscorer

Zwei Bauarten: (a) gelernter Kopf über die wichtigsten Token-Vektoren von Frage und Text, (b) fertiger 2-Schicht-Cross-Encoder
in int8 auf den besten zehn von Ben v2.

| Tor | Schwelle |
|---|---|
| H2a Güte | SciFact höchstens 1,0 und LoCoMo höchstens 2,0 Punkte hinter Jev 1.14.0 (Hauptarm) |
| H2b Zeit | Median unter 4 ms für die Kreuzstufe, ein Thread |
| H2c Schaden | kein Platz mehr als 0,5 Punkte schlechter als Ben v2 |
| Abbruch | nach zwei Iterationen auf den Strom-Fragen weder auf SciFact noch auf LoCoMo +1,0 gegen Ben v2 |

Vorhersage: H2a fällt durch. bge-reranker-v2-m3 mit 568M Gewichten liegt selbst 3,0 und 1,6 Punkte hinter Jev; ein tausendmal
kleineres Modell müsste es auf beiden Plätzen schlagen.

## H3: kNN-Gedächtnis je Klick

Nadaraya-Watson-Kern: `r(q,d) = α · Σ κ(q,q_i)·y_i(d) / (λ + Σ κ(q,q_i))`, `κ = max(0, (cos − c0)/(1 − c0))^p`. Der Zusatz ist
durch `α` begrenzt. Ohne Nachbarn über `c0` ist er exakt null, die Rangfolge bleibt dann bitgleich.

Drei Lasten, getrennt berichtet:

1. **Fremde Fragen:** 200 Klicks aus dem Strom, dann die Auswertungsfragen (wie `jev-fair`). Misst Schaden und natürliche Nachbarn.
2. **Wiederkehrende Fragen:** 1 200 Anfragen, Zipf mit Exponent 1 über 300 Anliegen. Jede Anfrage ist zufällig der Wortlaut des
   Originals oder eine von zwei maschinellen Umformulierungen (nur Inhaltswörter in umgekehrter Folge; jedes dritte Wort fehlt).
   Bewertet wird jede Anfrage, **bevor** ihr Klick gelernt wird.
3. **Dasselbe mit 20 % falschen Klicks.**

Ein Klick ist der oberste Beleg unter den gezeigten zehn. Wer eine schon beklickte Frage noch einmal stellt, bekommt also eine
bekannte Antwort. Das ist der Produktfall und **kein** Kaltstart-Vergleich. Gegenprobe ist darum ein trivialer Speicher, der nur
wortgleiche Fragen erkennt. Kein Wert dieser Last darf neben Jev stehen, ohne dass das dabei steht.

| Tor | Schwelle |
|---|---|
| H3a Wirkung | Last 2, wiederkehrende Anfragen: mindestens +5 Punkte gegen Ben v2 im Mittel und auf jedem Platz mindestens +3 |
| H3b mehr als Auswendiglernen | mindestens +2 gegen den trivialen Speicher |
| H3c kein Vergessen | Last 1: auf keinem Platz mehr als 0,3 Punkte Verlust |
| H3d Gift | Last 3: im Mittel nicht schlechter als Ben v2 |
| H3e Zeit | Nachschlagen p50 höchstens 0,05 ms bei 1 000 Erinnerungen |
