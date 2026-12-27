# Ponte Pietro Bucci · scheda di rilievo

## Prima uscita

Inizia fra 30B e 30C sul coperto. Basta una campata intera tra due coppie di pilastri, compreso un ponticello verso un cubo. L'obiettivo è rendere misurabile un modulo che si ripete. Annota anche dove il modulo cambia.

1. Filma la targa del cubo, indica il livello e guarda verso il TAU. In questo verso chiamiamo sinistra il lato ovest e destra il lato est. Tieni lo stesso riferimento anche tornando indietro.
2. Con la fotocamera principale 1× cammina lentamente lungo un bordo, tenendo in campo pavimento, pilastri e parete opposta. Ritorna lungo l'altro bordo. Alla fine reinquadra la targa. Una panoramica da fermo aiuta a orientarsi, la traslazione permette di stimare la profondità.
3. Ripeti un tratto guardando obliquamente in alto per seguire tubi, giunti e diagonali. Inquadra anche i pilastri per legare le due riprese. Gira sul ponticello, arriva alla porta e torna verso l'asse. Riprendi la stessa campata dalla corte e dal piano superiore, dove accessibili.
4. Fotografa di fronte e di sbieco il parapetto, l'attacco della trave, un ingresso e un intero modulo di facciata, includendo i bordi adiacenti. Se puoi, aggiungi una 360° per piano davanti alla stessa targa.
5. Evita zoom, cambi lente e cambi bruschi di esposizione durante una passata. Se c'è poca luce rallenta. Riprendi con luce diffusa. Evita volti leggibili e targhe. Resta nelle zone pedonali autorizzate.

## Misure da prendere

Se hai cinque minuti scegli le prime quattro. Conserva almeno una misura per controllare il risultato senza usarla nel calcolo della scala.

| Priorità | Estremi o riferimento | Utilità |
| --- | --- | --- |
| 1 | Facce interne dei parapetti nello stesso punto, sui due livelli | Larghezza libera di ciascun piano |
| 2 | Da un bordo di un pilastro al bordo omologo del successivo, stesso lato | Passo longitudinale. Indica se hai misurato la luce libera invece del passo |
| 3 | Larghezza di ciascuna grata laterale e della fascia rossa | Divisione trasversale e controllo della somma |
| 4 | Numero di alzate per rampa e somma di almeno cinque alzate consecutive | Dislivello stimato fra piani. Segnala alzate diverse e pianerottoli inclinati |
| 5 | Sezione pilastri, distanza dal bordo e profondità della traversa | Posizione dei supporti e ingombro |
| 6 | Bordo ponte fino a soglia, larghezza e dislivello del collegamento | Allineamento ingresso, larghezza del varco e accessibilità |
| 7 | Larghezza e altezza nette di una porta, numero di ante, distanza dallo spigolo | Scala di controllo e moduli di facciata |
| 8 | Altezza corrimano, passo dei montanti, celle della rete su 50 cm | Parapetti e grigliati |
| 9 | Gradini, pedate, profondità pianerottoli, larghezza tra corrimani | Scale del 34B, corti e TAU |
| 10 | Da pavimento a intradosso, interasse e diametro dei tubi, passo delle diagonali | Sezione a V. Se irraggiungibile usa foto trasversali con riferimento vicino, lasciando la quota incerta |
| 11 | Da bordo prato a plinto, dimensioni stele, distanza tra aste e conteggio bandiere | Piazza sud |
| 12 | Larghezza marciapiedi, interruzioni delle siepi, rampe e accessi per ogni tratto | Viale delle Scienze |

Registra solo ciò che puoi misurare da terra. Per una distanza di un oggetto usa **Nota / misura → Lunghezza oggetto**. La voce è un promemoria. Lo spostamento della lente tra due marker è un dato diverso. Non usare il GPS del telefono per distinguere i due livelli sovrapposti.

Una riga per ogni misura con valori in metri. Lascia vuoti i campi ignoti.

```csv
sessione,tempo_s,livello,cubo,lato_verso_TAU,da,a,metri,incertezza_m,strumento,uso,note
```

Per ogni clip conserva l'intera cartella OrbisCam con MP4 e file associati. Per una sequenza lunga sovrapponi l'ultimo e il primo pilastro fra clip. Indica data e interventi recenti. Sono particolarmente utili i cambi di pendenza, gli accessi intermedi, i due lati vetrati alla Casetta dell'Acqua e il raccordo finale del TAU. Una foto della targa all'ingresso del palazzo vetrato chiarirebbe la denominazione.

## Cartoncini riutilizzabili e aula studio

Stampa [M00](../data/calibration/print_kit_a4/A4_01_apriltag_id00.pdf) e [M01](../data/calibration/print_kit_a4/A4_02_apriltag_id01.pdf) al 100% su carta opaca. Chiedi in copisteria l'accoppiatura in piano su Forex da 3 mm o cartone piuma da 5 mm. Controlla in entrambe le direzioni il lato esterno nero nominale di 160 mm. Evita plastificazione lucida e cornici che coprano il margine bianco. Per la stampa 3D bastano piedini o morsetti. Usa un supporto autoportante dove è vietato affiggere cartelli. Su superfici consentite prova prima una striscia rimovibile in una zona nascosta.

Metti i due fogli immobili, a qualche metro fra loro sulla stessa parete, alla stessa altezza. Non piegarli sugli spigoli. Misura da centro a centro in linea retta. Inserisci il lato reale in mm e la distanza M00–M01 in m in **Percorso → Misure**. Se vuoi aggiungi M02–M07 su altre pareti con ID distinti e lato identico. Riprendi ciascuno da più posizioni, frontalmente e di sbieco, mantenendo contesto comune. Le distanze dei centri dagli angoli e dal pavimento sono controlli aggiuntivi da annotare. Non sono lette automaticamente come vincoli.

Fai un giro perimetrale inquadrando verso l'interno, un ritorno guardando le pareti e una diagonale. Includi il raccordo col pavimento e quello col soffitto. La [ChArUco](../data/calibration/print_kit_a4/A4_00_charuco_9x6_25mm.pdf) serve per una sessione separata di calibrazione dell'ottica, con la stessa lente e lo stesso ritaglio.

## Rielaborazione locale

In Studio apri il video OrbisCam e scegli **Ricostruisci traiettoria**. Verifica gli intervalli senza pose e la diagnostica AprilTag. Per la procedura senza agente e per ottenere punti e pose consulta [Misure multivista](MISURE_MULTIVISTA.md). Una nuvola sparsa richiede ancora la modellazione delle superfici.

Nello Studio scegli una vista N e conferma le sagome disegnate. Usa le frecce per ispezionare le altre. Trascina l'interno per spostare l'intera figura come stima. Correggi i punti visibili e verifica tutti gli angoli solo quando ne sei sicuro. Per le sagome originali scegli in **Opzioni** il piano a terra oppure il muro registrato. Le proposte su piani diversi possono slittare. Scale, aiuole rialzate e stele richiedono un controllo dell'altezza. Una conferma della vista non certifica i punti proposti.

Per ripetere una vista lascia distanza e inclinazione automatiche. Le pose effettive disponibili vengono riprese e le osservazioni precedenti restano nello storico. In **Rivedi foto → Ponte**, la progressiva in metri è la proiezione della posizione della fotocamera sull'asse dal terminal verso il TAU. Non identifica con certezza il soggetto o il piano.

Per esportare dati geometrici senza immagini esegui dalla radice del progetto

```sh
mkdir -p reference/photos_private
node tools/export_geometry.mjs > reference/photos_private/geometry.json
```

I punti delle immagini sono normalizzati rispetto all'angolo superiore sinistro. Le stime sul terreno sono in metri sugli assi est e nord del campus con quota relativa zero. Mantieni separati dati misurati, stime ed elementi generati. Un errore in pixel sulle corrispondenze non è un errore in metri sul terreno.
