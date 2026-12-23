# Ben physics: 2-Bit-MaxSim, kleiner Kreuzscorer, Klick-Gedächtnis

Versuch hinter dem Cargo-Merkmal `experimental-ben-physics` (Standard aus). Gemessen am 23.12.2026. Schwellen vorab festgelegt
in [`PROTOKOLL.md`](PROTOKOLL.md).

## Urteil

**Ziel verfehlt: Ben schlägt Jev 1.14.0 nicht auf allen sechs Plätzen.** Ohne Rückmeldungen liegt Ben gesichert nur auf BEAM vorn
(+6,9). Auf SciFact, LoCoMo und FiQA liegt Jev gesichert vorn, auf NFCorpus und CoSQA ist es offen. Die Lücke auf LoCoMo
(rund 9 Punkte) bekommt keine der drei Ideen zu.

**Lohnend ist das Klick-Gedächtnis.** Kommen Fragen wieder, bringt es im Mittel +7,6 Punkte, und fremde Fragen verlieren nichts.

| | Idee | Ergebnis | Empfehlung |
|---|---|---|---|
| H1 | Hadamard-Drehung, 2 Bit | schnell (0,28 ms) und fast verlustfrei, aber auf Ben v2 nur +0,26 | nicht einbauen; Bausteine trägt H3 |
| H2 | kleiner Kreuzscorer | **gescheitert:** LoCoMo höchstens +1,3 von 9,8, und zu langsam | nicht weiterverfolgen |
| H3 | Klick-Gedächtnis | **wirkt**, verfehlt aber zwei der eigenen Tore | weiterverfolgen, mit echten Klicks prüfen |

## Alle Tore

| Tor | Schwelle | Gemessen | erreicht |
|---|---|---|---|
| H1a SciFact, 2 Bit gegen f32 | höchstens −0,3 | −0,10 | ja |
| H1a Mittel, 2 Bit gegen f32 | höchstens −0,3 | −0,3007 | **nein**, um 0,0007 |
| H1b Zeit | p50 unter 1,0 ms | 0,28 ms | ja |
| H1c Nutzen auf Ben v2 | mindestens +0,5 | +0,26 | **nein** |
| H2a Abstand zu Jev | SciFact ≤ 1,0, LoCoMo ≤ 2,0 | 3,4 und 8,5 | **nein** |
| H2b Zeit | p50 unter 4 ms | 27,6 ms; selbst mit 64 Token 6,5 ms | **nein** |
| H2c Schaden | kein Platz unter −0,5 | TinyBERT −0,3, MiniLM −2,0 (BEAM) | nur TinyBERT |
| H3a Wirkung im Mittel | mindestens +5 | +7,6 | ja |
| H3a jeder Platz | mindestens +3 | NFCorpus +2,5, BEAM +2,5 | **nein** |
| H3b gegen trivialen Speicher | mindestens +2 | +1,25; bei neuem Wortlaut +5,4 | **nein**, nur bei neuem Wortlaut |
| H3c kein Vergessen | höchstens −0,3 | schlechtester Platz −0,0 | ja |
| H3d 20 % falsche Klicks | nicht schlechter als Ben v2 | +5,4 | ja |
| H3e Nachschlagen, 1 000 Erinnerungen | p50 höchstens 0,05 ms | 0,012 ms | ja |

## Kaltstart gegen Jev

nDCG@10 in Punkten, 1 798 Fragen, für alle derselbe Pool (BM25+ Top 20), niemand hat Rückmeldungen gesehen. Jev und bge sind aus
PR #1925 gelesen, nicht neu gemessen. Dessen Werte für BM25+, bge-small, bge und Jev kamen hier genau wieder heraus.

| | SciFact | LoCoMo | NFCorpus | FiQA | CoSQA | BEAM 100K | Mittel |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25+ | 65,7 | 36,9 | 29,9 | 22,1 | 32,2 | 28,8 | 35,9 |
| bge-reranker-v2-m3 (568M) | 72,6 | 55,3 | 32,3 | 29,8 | 40,2 | 33,8 | 44,0 |
| **Jev 1.14.0** | 75,6 | 56,9 | 34,4 | 31,4 | 41,4 | 36,2 | 46,0 |
| Ben v2, ohne Lehrer | 72,2 | 47,1 | 34,0 | 29,5 | 43,8 | 43,1 | 45,0 |
| Ben v2 + 2-Bit-MaxSim (H1) | 72,6 | 48,0 | 34,3 | 29,7 | 43,6 | 43,1 | 45,2 |
| Ben v2 + TinyBERT-L2 (H2) | 72,2 | 48,3 | 34,0 | 29,6 | 43,7 | 42,8 | 45,1 |
| Ben v2 + MiniLM-L2 (H2) | 72,2 | 48,4 | 34,0 | 29,7 | 43,4 | 41,1 | 44,8 |
| Ben v2 + gelernter Kopf (H2) | 72,2 | 46,9 | 34,0 | 29,5 | 43,8 | 43,1 | 44,9 |

Abstand zu Jev 1.14.0 mit 95-%-Intervall, fett heißt gesichert:

| | SciFact | LoCoMo | NFCorpus | FiQA | CoSQA | BEAM 100K |
|---|---:|---:|---:|---:|---:|---:|
| Ben v2 | **−3,4 [−5,3; −1,5]** | **−9,8 [−12,1; −7,5]** | −0,3 [−1,2; +0,5] | **−1,9 [−3,4; −0,5]** | +2,4 [−0,1; +4,9] | **+6,9 [+4,6; +9,4]** |
| Ben v2 + H1 | **−3,0 [−5,0; −1,0]** | **−8,9 [−11,2; −6,7]** | −0,1 [−0,9; +0,8] | **−1,7 [−3,3; −0,3]** | +2,2 [−0,4; +4,8] | **+6,9 [+4,8; +9,1]** |

- Das ist Jevs Hauptarm. Die zweite Fragestellung von Jev liegt auf SciFact (76,3), LoCoMo (57,1) und FiQA (32,0) noch höher.
- **Die Lücken aus dem Auftrag (SciFact −4,1, LoCoMo −6,3) habe ich in keinem Bericht im Repo gefunden.** Auf diesem Pool sind
  es −3,4 und −9,8.

**Ben 100x (#37, PR #1944) steht nicht in der Tabelle,** weil es auf anderen Fragen und einem tieferen Pool (Top 50) lief. Dort:
Stufe 1 46,7, Ben v1 40,1, Fusion mit Encoder 47,9, p50 0,43 ms. Diese Zahlen sind mit denen oben nicht vergleichbar.

## H1: Drehung und 2 Bit

**Rechnung.** Der Fehler des Schätzers ist `√((1−a²)/a²)/√(D−1)`, mit `a² = 2/π` bei 1 Bit und rund 0,88 bei 4 Stufen: 0,039 und
0,019 für D = 384. Ein Test prüft beides auf künstlichen Vektoren, und dass die Drehung auf achsenlastigen Daten hilft.

**MaxSim allein**, Differenz zu f32 in Punkten:

| | SciFact | LoCoMo | NFCorpus | FiQA | CoSQA | BEAM | Mittel | Mittel auf 5 600 Strom-Fragen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 Bit | −0,4 | −1,0 | −0,2 | −0,5 | −0,8 | −1,1 | −0,67 | −0,47 |
| 1 Bit, gedreht | +0,8 | −0,7 | −0,2 | −0,5 | −0,5 | −0,5 | −0,30 | −0,13 |
| 2 Bit | −0,4 | −0,2 | −0,1 | −0,4 | −0,5 | −0,6 | −0,38 | −0,21 |
| **2 Bit, gedreht** | −0,1 | −0,2 | −0,1 | −0,5 | −0,6 | −0,4 | −0,30 | +0,11 |

- **Der Verlust von 1,1 Punkten auf SciFact mit 1 Bit zeigt sich hier nicht.** Mit Drehung verliert 1 Bit dort nichts.
- Beides hilft etwa gleich: die Drehung oder das zweite Bit. Zusammen kommt im Mittel kaum etwas dazu.
- **Der Engpass ist nicht die Genauigkeit.** Selbst f32 bringt auf Ben v2 nur +0,34. Mehr als das kann keine Quantisierung retten.

**Speicher.** 96 Byte Stufen und 4 Byte Faktor je Token. Ein Text mit 168 Token (Mittel) belegt 16,8 KB und passt in den L1 (48 KB),
20 Texte belegen 336 KB und passen in den L2 (2 MB). 18 974 Texte brauchen 317 MiB, rund 17 KB je Text. In f32 wären es 15-mal so viel.

**Zeit** für alle 20 Texte einer Frage, ein Thread, Xeon 2,3 GHz, in ms:

| Kern | p50 | p99 | je Dokument-Token |
|---|---:|---:|---:|
| portabel | 7,19 | 24,96 | 2 350 ns |
| AVX2 | 0,36 | 1,14 | 96 ns |
| AVX-512 VNNI | **0,28** | **0,92** | 71 ns |

- Je Dokument-Token und 16 Fragetoken sind es 96 Befehle `vpdpbusd`, also mindestens 96 Takte (42 ns) bei einem Befehl je Takt.
- Dazu kommt der Encoder der Frage (3,2 ms p50 laut `ben-v2-2026-12.md`). Er ist hier nicht neu gemessen.
- Alle Kerne liefern dieselbe ganze Zahl. **NEON lief nur in einem Emulator (qemu):** richtig, aber ohne Zeitmessung.

## H2: kleiner Kreuzscorer

**Verneinung erklärt die Lücke nicht.** Diese Annahme aus dem Auftrag trifft auf die Datensätze nicht zu:

- In SciFact zählt auch ein Beleg, der die Behauptung **widerlegt**, als relevant. „Verursacht nicht“ und „verursacht“ haben
  dieselben richtigen Treffer.
- Nur 32 von 298 Behauptungen auf SciFact enthalten eine Verneinung. Die erste Fusion lag dort 3,4 Punkte hinter Jev, bei den übrigen
  4,0.
- Auf LoCoMo sind es 4 von 300 Fragen.

**Zeit, vorab gerechnet.** Ein Token kostet je Schicht `4h² + 8h²` Multiplikationen, dazu die Aufmerksamkeit. Zehn Texte zu
256 Token, zwei Schichten, bei höchstens 64 Multiplikationen je Takt und 2,3 GHz:

| Modell | h | Mio. Multiplikationen | Untergrenze | gemessen p50 | p50 mit 64 Token |
|---|---:|---:|---:|---:|---:|
| TinyBERT-L2, int8 | 128 | 1 340 | 9 ms | 27,6 ms | 6,5 ms |
| MiniLM-L2, int8 | 384 | 10 070 | 68 ms | 137,9 ms | 16,9 ms |
| gelernter Kopf auf fertigen Token | 32 | 7 | unter 0,1 ms | 0,36 ms, dazu die Token-Auswahl | – |

Die gemessenen Zeiten enthalten das Zerlegen in Token. Die Güte ist mit 256 Token gemessen, also mit mehr Zeit als erlaubt.

**Güte.** Die Mischung ändert nur die Ordnung der besten zehn. Ihr Gewicht kommt nie vom gemessenen Platz.

- **Kreuzscorer:** gesichert ist nur LoCoMo, +1,1 (TinyBERT) und +1,3 (MiniLM). Auf den Strom-Fragen bringt auch das
  nachträglich beste Gewicht höchstens +0,1 auf SciFact und +2,3 auf LoCoMo.
- **Gelernter Kopf (17 574 Gewichte):** lernt seine Trainingsplätze auswendig und schadet auf fremden. Je länger er lernt, desto mehr.
- **Warum es nicht gehen konnte:** Selbst bge-reranker-v2-m3 mit 568M Gewichten liegt auf SciFact 3,0 und auf LoCoMo 1,6 Punkte
  hinter Jev.

## H3: Klick-Gedächtnis

Jeder Klick bleibt eine eigene Erinnerung von 128 Byte: die Frage in 2 Bit, der angeklickte Text, bis zu fünf übersprungene. Eine
neue Frage holt sich nur Erinnerungen, deren Kosinus über 0,85 liegt. Ohne solche Nachbarn ändert sich kein Bit der Rangfolge.

**Lies diese Tabelle nicht als Vergleich mit Jev.** Bewertet wird mit denselben Belegen, aus denen die Klicks stammen. Jev
bekam keine Klicks, und auch hinter Jev ließe sich ein solches Gedächtnis schalten.

1 200 Anfragen je Strom über 300 Anliegen (Zipf), drei Ströme, bewertet vor dem Klick. Gewinn gegen Ben v2:

| | SciFact | LoCoMo | NFCorpus | FiQA | CoSQA | BEAM | Mittel |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Anliegen schon gesehen** | | | | | | | |
| bisheriges Lernen (`online`) | +4,6 | +13,3 | +0,8 | +2,8 | +5,0 | +1,3 | +4,6 |
| trivialer Speicher, nur wortgleich | +8,1 | +13,2 | +2,2 | +4,2 | +8,3 | +2,1 | +6,3 |
| **Klick-Gedächtnis** | +10,1 | +15,1 | +2,5 | +5,1 | +10,2 | +2,5 | **+7,6** |
| Gedächtnis und `online` | +10,3 | +16,7 | +1,9 | +5,3 | +10,2 | +2,6 | +7,8 |
| **davon: Wortlaut neu** | | | | | | | |
| bisheriges Lernen (`online`) | +1,0 | +5,9 | +0,1 | +1,3 | +1,7 | +0,8 | +1,8 |
| trivialer Speicher | +0,0 | +0,0 | +0,5 | +0,0 | +0,0 | +0,0 | +0,1 |
| **Klick-Gedächtnis** | +8,5 | +7,8 | +1,8 | +4,1 | +8,4 | +2,0 | **+5,4** |
| **alle Anfragen, 20 % falsche Klicks** | | | | | | | |
| trivialer Speicher | +2,8 | +6,9 | +1,0 | +2,2 | +4,3 | −0,1 | +2,9 |
| **Klick-Gedächtnis** | +7,6 | +10,9 | +1,5 | +3,7 | +7,3 | +1,6 | **+5,4** |
| **fremde Fragen nach 200 Klicks** | | | | | | | |
| bisheriges Lernen (`online`) | −0,1 | +2,2 | −0,1 | +0,2 | +0,6 | +0,5 | +0,5 |
| **Klick-Gedächtnis** | +1,2 | +0,0 | −0,0 | +0,0 | +0,2 | +0,0 | +0,2 |

Jeder Gewinn des Klick-Gedächtnisses in den ersten drei Blöcken ist gesichert.

- **Der Vorteil gegenüber einem simplen Speicher ist der neue Wortlaut** (+5,4 gegen +0,1) und die Ruhe bei falschen Klicks. Stellt
  jemand dieselbe Frage Wort für Wort, reicht der simple Speicher fast.
- **NFCorpus und BEAM bleiben unter +3.** Dort gibt es viele Belege je Frage, ein Klick hebt aber nur einen.
- **Auf fremde Fragen überträgt sich fast nichts.** Der Gewinn auf SciFact (+1,2) kommt vermutlich von Behauptungen, die sich
  denselben Beleg teilen; einzeln nachgesehen ist das nicht. Andere Fragen **desselben** Gesprächs gewinnen nichts (LoCoMo −0,1).
- **Beides zusammen ist am besten:** `online` lernt allgemein, das Gedächtnis merkt sich den Einzelfall.

**Zeit und Speicher:**

| Erinnerungen | Speicher | Nachschlagen p50 | p99 |
|---:|---:|---:|---:|
| 100 | 12 KiB | 4,5 µs | 8,9 µs |
| 1 000 | 125 KiB | 12,3 µs | 30,9 µs |
| 4 000 | 500 KiB | 38,3 µs | 60,3 µs |

Merken kostet 5,9 µs. Dauerhaft in openCacheDB sind es 0,06 ms (p50, 60 Schreibvorgänge). Ein Test belegt: Nach einem Neustart ordnet
das Gedächtnis bitgleich, und Mandanten sehen einander nicht. Das Speicherformat blieb unverändert: eine Erinnerung liegt als Hex-Text
in zwei Ereignissen.

## Grenzen

- **Nicht blind.** Frühere Werte von Jev, bge und Ben auf ähnlichen Pools waren bekannt.
- **Die Last in H3 ist künstlich:** gezogene Wiederholungen, maschinelle Umformulierungen (Wörter weggelassen oder umgedreht) und aus
  den Belegen abgeleitete Klicks. Echte Nutzer formulieren freier und klicken unsauberer. Der Gewinn im Betrieb ist damit nicht belegt.
- **Datenschutz:** Ein Fragevektor lässt Rückschlüsse auf den Text zu. Vor einem Einbau braucht das Gedächtnis Löschung je Mandant
  und eine Aufbewahrungsfrist. `Memory::forget` wirkt nur im Arbeitsspeicher, nicht auf gespeicherte Zeilen.
- Ben v2 lief ohne Lehrer; der brachte laut `ben-v2-2026-12.md` im Mittel +0,1.
- Die Intervalle sind nicht für die Zahl der Vergleiche korrigiert. LoCoMo hat nur 10 Gespräche.
- Nur Englisch, nur Sortieren. Keine CI-Stufe schaltet das Merkmal ein.

## Abweichungen vom Protokoll

- **H2, Iteration 2:** Das Gewicht kommt nur noch aus Plätzen derselben Art (Chat oder Dokumente). Festgelegt auf Strom-Fragen, bevor
  die Auswertungsfragen für H2 liefen. In Iteration 1 hatte das gemeinsame Gewicht CoSQA 0,9 Punkte gekostet.
- **H3 lief zweimal:** Der erste Lauf maß das Nachschlagen neben anderen Prozessen (67 µs). Danach bekam es einen eigenen Kern. Die
  Ausgaben beider Läufe sind Byte für Byte gleich, ebenso bei H1.
- **Kern-Einstellung:** der höchste Gewinn unter den 60 Einstellungen, die fremde Fragen nirgends um mehr als 0,3 Punkte verschlechtern
  ([`ergebnisse/wahl.md`](ergebnisse/wahl.md)).

## Nachrechnen

Nur die Tabellen, ohne Modelle (Rangfolgen von Jev und bge aus PR #1925):

```bash
B=bench/experimental-ben-physics
python3 -I $B/auswerten.py guete $B/ergebnisse/rangfolgen-auswertung.jsonl.gz --jev rangfolgen.jsonl.gz --gegen v2,f32,jev_api
python3 -I $B/auswerten.py klicks $B/ergebnisse/klicks.jsonl.gz --jev rangfolgen.jsonl.gz
```

Von Grund auf, rund eine Stunde auf 4 vCPU. Die Schritte liefen einzeln, `run.sh` am Stück noch nicht:

```bash
bench/experimental-ben-physics/run.sh <ordner> rangfolgen.jsonl.gz
cd cortex-rs && cargo test -p cortex-ltr -p opencachedb-hot --features experimental-ben-physics
```

Alle Tabellen: [`guete.md`](ergebnisse/guete.md), [`klicks.md`](ergebnisse/klicks.md).
