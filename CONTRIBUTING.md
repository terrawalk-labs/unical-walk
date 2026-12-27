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
