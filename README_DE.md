# Olist Verkaufsleistung: Interaktives Dashboard

Projekt 4 der Power-BI-Dashboard-Serie. Es untersucht den **Brazilian
E-Commerce Public Dataset von Olist**: 13,2 Mio. R$ Artikelumsatz bei
96.478 gelieferten Bestellungen, 27 Bundesstaaten, 74 Produktkategorien
und 2.970 Verkäufern, von den ersten Bestellungen im September 2016 bis
August 2018. Es ist zugleich die Datengrundlage von Forschungsbericht Nr. 08
der Serie (siehe unten).

## Web-Version (live, ohne Installation)
`dashboard/index.html` in einem Browser öffnen (oder über GitHub Pages).
Funktionen:

- **Zeitraum-Schaltflächen**: Alle / 2016 / 2017 / 2018, mit
  KPI-Veränderungen gegenüber dem Vorjahr (Alle vergleicht 2018 mit 2017)
- **Bundesstaat- und Kategorie-Filter**: jede Kennzahl und jedes Diagramm
  folgt der Auswahl; ein Klick auf einen Bundesstaat- oder
  Kategorie-Balken filtert die gesamte Seite
- **Kennzahlen-Umschalter**: das Trenddiagramm wechselt zwischen
  Artikelumsatz, gelieferten Bestellungen und durchschnittlichem
  Bestellwert
- **6 KPI-Karten**: Umsatz, Bestellungen, durchschnittlicher Bestellwert,
  durchschnittliche Lieferzeit, durchschnittliche Bewertung,
  Frachtanteil am Umsatz
- Der **Black-Friday-Spitzenwert** (Nov 2017: 987.765 R$, +63 % mehr
  Bestellungen als im Oktober), Umsatz nach Bundesstaat und nach Kategorie,
  saisonale Muster nach Kalendermonat, ein **Blasendiagramm
  Liefergeschwindigkeit gegen Bewertung**, der Zahlungsmix (Kreditkarte =
  78,5 % des gezahlten Betrags), Bestellmuster nach Wochentag und Uhrzeit
  sowie die kumulative Umsatzkurve (10 Mio. R$ im Mai 2018 überschritten)
- **RFM-Panel**: ein horizontales Balkendiagramm plus eine
  Segmenttabelle zu Frage 21: 93.358 Kunden in sechs RFM-Segmenten, von
  936 Champions (1,0 % der Kunden, durchschnittliche Ausgaben 326,85 R$)
  bis zu 35.207 hochwertigen Einmalkäufern, die 71,2 % des Umsatzes tragen
- **Eine Statistikzeile unter jedem Panel**: live aus der Auswahl
  berechnet (Trendsteigung und R², Bundesstaat-Rang und -Anteil,
  Korrelation zwischen Lieferzeit und Bewertung, Änderung des
  Zahlungsmixes, Wochentag-/Uhrzeit-Spitze, Überschreiten der
  10-Mio.-R$-Marke und mehr), jeweils mit einer einzeiligen Kernaussage

## Filterumfang (was den Filtern folgt und was nicht)

Die meisten Panels folgen allen drei Filtern (Zeitraum, Bundesstaat des
Kunden, Produktkategorie). Drei Panels sind feste Vergleiche über den
gesamten Datensatz und tragen eine sichtbare Kennzeichnung mit dem Text
"Fixed comparison — ignores slicers by design": der Bestelltrichter (alle
99.441 Bestellungen), die Wortwolke der Bewertungen (der gesamte
Bewertungskorpus) und das RFM-Panel (alle 93.358 Kunden). Zwei weitere
Panels folgen nur einigen Filtern und geben dies auf dem Panel an: das
Wasserfalldiagramm folgt nur dem Bundesstaat-Filter (Zeitraum und Kategorie
gelten nicht), und der Zahlungs-Donut, das Wochentag-/Uhrzeit-Diagramm und
die Heatmap folgen nur den Zeitraum- und Bundesstaat-Filtern (die Kategorie
gilt nicht, da ihre Daten nach Jahr und Bundesstaat geschlüsselt sind).

## Power-BI-Version (Bauanleitung)
Alles, was für den Nachbau als nativer Power-BI-Bericht nötig ist, liegt
in `dashboard/powerbi/`:

- `powerbi/data/`: Star-Schema-CSVs (3 Fakten, 5 Dimensionen; siehe
  `powerbi/model_diagram.md` und `powerbi/DATA_DICTIONARY.md`):
  **FactOrderItems 112.650 Zeilen** (eine Zeile pro Bestellposition, mit
  Preis und Fracht), FactOrders 99.441 (eine Zeile pro Bestellung, mit
  Liefer- und Bewertungskennzahlen), FactPayments 103.886, **315.977
  Faktenzeilen insgesamt, das bisher größte Modell der Serie**, plus
  DimCustomer, DimSeller, DimProduct, DimDate und DimState.
- `powerbi/DAX_measures.md`: alle Measures, kopierfertig (Umsatz,
  Frachtanteil, durchschnittlicher Bestellwert, Liefer- und Pünktlichkeits-
  prozentsatz, Bewertung, Zahlungsmix und Raten, Vorjahres- und kumulative
  Zeitintelligenz, Bundesstaat-/Kategorie-Ränge, Wiederkäuferquote)
- `powerbi/QUESTIONS.md`: 21 Geschäftsfragen, jede mit einem anderen
  Power-BI-Visual gelöst (KPI-Karten, Linie, gruppierte Säule, Balken,
  Donut, Streudiagramm, Wasserfall, Treemap, gefüllte Karte, Matrix,
  Messgerät, Fläche, Band, Zerlegungsbaum, dazu ein Retrofit vom
  23.11.2026: Choropleth, Kategorie-Treemap, Wochentag×Uhrzeit-Heatmap,
  Trichter, Kategorie-Wasserfall und Bewertungs-Wortwolke, sowie das
  horizontale RFM-Balkendiagramm mit Segmenttabelle), mit den geprüften
  Antworten
- `powerbi/queries.sql`: 16 SQLite-Abfragen über die Star-Schema-CSVs
  zu den Kernfragen, mit Ergebnissen in `powerbi/sql_results.md`
- `powerbi/DATA_DICTIONARY.md`: jede Tabelle, Spalte, Typ, Bedeutung und
  geprüfte Zeilenzahl, mit Schlüsseln und Beziehungen
- `powerbi/layout_spec.md`: seitenweise Layoutbeschreibung im modernen
  End-to-End-Projektstil: Filterkopf, KPI-Zeile, Kennzahlen-Umschaltung
  per Lesezeichen, Drillthrough-Bundesstaat-Seite, Navigationsschaltflächen,
  exakte Farbpalette

Auf einem Windows-PC mit Power BI Desktop: CSVs laden, Beziehungen gemäß
`model_diagram.md` setzen, DAX einfügen und die Visuals nach dem Layout
platzieren.

## Hinter dem Dashboard

- `notebooks/sales_key_numbers.ipynb`: ein Notebook, das jede
  Kennzahl (Kopfzahlen, nach Jahr, Black Friday, Bundesstaat-/
  Kategorie-Spitzenreiter, Zahlungsmix, Lieferung gegen Bewertung,
  Trichter, RFM-Segmente) aus den Rohdaten neu berechnet, ausgeführt mit
  0 Fehlern
- `outputs/Sales_KPI_Workbook.xlsx`: eine Excel-Arbeitsmappe mit 5
  Blättern (KPIs, nach Jahr mit monatlichem Trend, Top 10 Bundesstaaten,
  Top 10 Kategorien, RFM-Segmente), jede Zahl stimmt mit dem Dashboard
  überein
- `PIPELINE.md` und `src/etl_pipeline.py`: die ETL-Dokumentation und
  ein Validierungs-Neubau: die Ausführung reproduziert `data.json`
  (ohne den `rfm`-Schlüssel, der danach ergänzt wird) und alle
  8 Star-Schema-CSVs byte-identisch aus den Rohdaten

## Forschungsbericht

Dieses Dashboard ist die Datengrundlage von Bericht Nr. 08 der
wissenschaftlichen Berichtsserie: **"Customer Behaviour and Sales
Performance in Brazilian E-Commerce: A Data Analysis of the Olist
Marketplace, 2016–2018"** (in `paper/`, als `paper.md` und als
LaTeX-Zweispaltenversion). Der Bericht behandelt denselben Datensatz, die
RFM-Segmentierung und die vollständige Analyse; er ist noch nicht auf
Zenodo veröffentlicht.

## Daten
Brazilian E-Commerce Public Dataset von Olist (Kaggle,
`olistbr/brazilian-ecommerce`, CC BY-NC-SA 4.0), echte, anonymisierte
Bestellungen des Olist-Marktplatzes, 4. Sep 2016 – 17. Okt 2018. Kaggle
erfordert ein Konto, daher wurden die CSVs von einem öffentlichen
GitHub-Spiegel heruntergeladen (AC020907/olist-ecommerce-analytics-bi,
`data/raw/`) und **Tabelle für Tabelle gegen die kanonischen Größen
geprüft**: Bestellungen 99.441 · Bestellpositionen 112.650 · Zahlungen
103.886 · Bewertungen 99.224 · Kunden 99.441 · Verkäufer 3.095 · Produkte
32.951 · Kategorieübersetzung 71 · Geolokalisierung 1.000.163. Die
Rohdateien liegen im `data/`-Ordner dieses Projekts; `prep.py` baut alle
Ergebnisse aus ihnen neu auf.

**Umfang und Einschränkungen, offen dargelegt:**
- Alle Verkaufszahlen verwenden **nur gelieferte Bestellungen**,
  96.478 von 99.441 Bestellungen (97,0 %). Die 625 stornierten
  Bestellungen und die Bestellungen, die zum Zeitpunkt der
  Datenerfassung (Okt 2018) noch unterwegs waren, sind ausgeschlossen;
  in diesem Umfang laufen die Kaufmonate **Sep 2016 – Aug 2018**;
  Sep–Okt-2018-Käufe existieren in den Rohdaten, waren aber noch nicht
  geliefert.
- **2016 ist ein Stub-Jahr** (Sep–Dez, 267 gelieferte Bestellungen) und
  enthält einen fast leeren November, eine bekannte Lücke in den
  Quelldaten, unverändert übernommen.
- Umsatz ist **Artikelpreis**; Fracht wird separat gemessen (16,6 %
  zusätzlich). Die Gesamtzahlungen über gelieferte Bestellungen
  (15.422.462 R$) stimmen mit Artikeln + Fracht auf 0,02 % überein.
- Liefer-/Bewertungszahlen sind auf Bestellebene; eine Bestellung mit
  mehreren Kategorien zählt einmal in jeder von ihnen (und einmal in
  Alle). Die Bewertung pro Bestellung ist der Mittelwert ihrer
  Bewertungszeilen, 543 Bestellungen haben zwei Zeilen und 4 haben drei.
- Die Geolokalisierungstabelle (1.000.163 Zeilen) sind
  PLZ-Präfix-Aggregate mit vielen Breiten-/Längengrad-Stichproben pro
  Präfix; sie liegt in `data/` zur Vollständigkeit bei, ist aber nicht
  Teil des Star-Schemas und wird nicht dargestellt.
- Die Lieferzeit-Bänder haben Lücken (5,6), (10,11), (15,16), (20,21),
  (30,31): 16.752 gelieferte Bestellungen fallen in kein Band; siehe
  `PIPELINE.md`.

## Verzeichnisstruktur

```
.
├── README.md                    # englische Version dieser Datei (auch in dashboard/)
├── README_DE.md                 # diese Datei
├── PIPELINE.md                  # ETL-Dokumentation
├── prep.py                      # baut data.json + Star-Schema + stats_report.txt
├── stats_report.txt             # geprüfte Kopfzahlen
├── data/                        # Roh-CSVs von Olist (9 Dateien)
├── dashboard/
│   ├── index.html               # gebaute Web-Version (aus template.html)
│   ├── template.html            # Dashboard-Quelle
│   ├── data.json                # Web-Aggregate, inkl. rfm-Schlüssel
│   ├── model.html               # Datenmodell-Seite (Star-Schema-Diagramm)
│   ├── README.md                # wie die englische README im Stammverzeichnis
│   └── powerbi/
│       ├── data/                # Star-Schema-CSVs (8 Dateien, 315.977 Faktenzeilen)
│       ├── QUESTIONS.md         # 21 Geschäftsfragen mit geprüften Antworten
│       ├── queries.sql          # 16 SQLite-Abfragen
│       ├── sql_results.md       # Abfrageergebnisse
│       ├── DATA_DICTIONARY.md   # Tabellen-/Spaltenverzeichnis
│       ├── DAX_measures.md      # kopierfertige DAX-Measures
│       ├── layout_spec.md       # Power-BI-Layoutbeschreibung
│       └── model_diagram.md     # Star-Schema-Diagramm
├── notebooks/
│   └── sales_key_numbers.ipynb  # ausgeführtes Notebook, 0 Fehler
├── outputs/
│   └── Sales_KPI_Workbook.xlsx  # KPI-Arbeitsmappe mit 5 Blättern
├── paper/                       # Bericht Nr. 08 (paper.md + LaTeX-Version)
└── src/
    └── etl_pipeline.py          # ETL-Validierungs-/Neubau-Skript
```
