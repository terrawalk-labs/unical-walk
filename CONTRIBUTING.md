# Contribuisci a UniCal Walk

Per segnalare un errore, [apri una issue](https://github.com/terrawalk-labs/unical-walk/issues/new) indicando cubo, lato e piano. Allega il link del posto ottenuto da **Condividi** e descrivi la differenza tra la mappa e il luogo reale.

## Fotografie e video

- Riprendi la stessa zona da posizioni diverse. Cammina lentamente lungo le facciate, tieni visibili gli stessi spigoli in più scatti e gira attorno agli angoli. Inquadra sia la base che il tetto, poi ingressi, gradini, rampe e marciapiedi. Evita zoom e movimenti bruschi.
- Se disponibile, usa [OrbisCam](https://github.com/terrawalk-labs/orbiscam). Conserva il pacchetto originale con coordinate, tempi e sensori. Aggiungi una misura reale, per esempio la larghezza della soglia, e specifica quali estremi hai misurato.
- Invia un archivio originale come file a [Pierpaolo Spadafora](mailto:pierpaolospadafora@proton.me) o su [Telegram](https://t.me/pierspad). Per file grandi usa un link Drive ad accesso limitato. La compressione delle chat può eliminare dettagli e metadati.
- Evita volti, targhe, interni privati e percorsi personali. Le issue sono pubbliche. Condividi lì solo materiali pubblicabili, di cui hai i diritti. Specifica quali usi autorizzi.

## Codice e geometrie

Segui la [guida ai dati](docs/CONTRIBUTING_DATA.md). Mantieni separati misure, stime e fonti. Non includere foto private, cache, credenziali o annotazioni locali nella pull request.

Esegui i controlli pertinenti dalla radice.

```sh
.venv/bin/python -m unittest discover -s tests
(cd web && npm ci && npm test && npm run build)
.venv/bin/python tools/validate_assets.py
```

Per le modifiche 3D rigenera il modello con `./0_start.sh --rebuild` e indica nel resoconto le zone verificate.

## Rilievi locali

Avvia `./0_start.sh` e apri **Studio Dati** in modalità locale. Con **Ctrl + clic** (oppure Cmd su Mac) aggiungi o togli sagome dalla coda. Apri **Coda**, scegli **Cubi e mense** per includere tutto il gruppo e premi **Scarica**. La pausa di 40 secondi si aggiunge al tempo di acquisizione. Lascia la scheda aperta e il computer attivo. Un errore interrompe il lotto. Dopo un riavvio controlla il contatore e ripremi **Scarica**. Le viste già presenti o annotate sono escluse. Utilizza solo fonti per cui disponi dei permessi di acquisizione e riuso.

Seleziona un tetto o una parete per mostrare i suoi vertici. Marca lo stesso spigolo certo da almeno due angolazioni diverse. Tre punti ben distribuiti nella stessa foto permettono anche di stimare una piccola correzione di orientamento. Per i punti incerti usa Shift mentre trascini. **Ricalcola predizioni 3D** conserva le misure e ripristina le superfici nascoste. Controlla le proposte su una terza vista prima di confermare. Per una piazza disegna il perimetro sul terreno e conferma la vista di riferimento.

**Proponi aperture e scala 30B** cerca rettangoli scuri nella parete selezionata. Le ombre possono produrre falsi positivi. La scala è una stima geometrica. Per creare un dettaglio con un punto in più usa Ctrl + clic sul bordo in modalità selezione. Per aiuole e prati puoi arrotondare il tracciato prima di salvarlo. Il file conserva il poligono campionato.

## Esportazione

In **Impostazioni** scegli i livelli visibili, poi usa **Esporta**. I quattro pulsanti producono una scena GLB in metri, con gli stessi materiali e texture. In Unity serve un importatore glTF. Le mesh statiche restano raggruppate per zona. Usa il comando separato per i rilievi. Per verificare la scala all’importazione confronta una distanza nota fra due spigoli.
