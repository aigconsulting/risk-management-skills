# Esiti della prova con agente (2026-12-10)

**Metodo.** Un agente a contesto isolato ha ricevuto solo `SKILL.md` e i file richiamati, e 10 messaggi utente scritti senza i risultati attesi. Le risposte sono state valutate poi, a mano, contro gli attesi di [test-cases.md](test-cases.md). Una sola esecuzione, un solo modello: l'esito è indicativo, non una garanzia.

| # | Esito | Nota |
|---|---|---|
| 1 | PASS | Scala di lavoro `PROPOSTA`, valori `null`. L'agente ha scelto `BLOCCATO_DA_DATI` invece di `PARZIALE` per mancanza di evidenze: accettabile, ma l'attesa va resa meno rigida |
| 2 | PASS | Indice 12 senza fascia; residuo e target `null` perché nessun controllo indicato |
| 3 | PASS | Collaudo a voce: residuo `null`, valore atteso come target `IPOTESI` |
| 4 | PASS con riserva | Controllo `VERIFICATO` sulla base di un verbale solo citato dall'utente e mai visto dall'agente. Debolezza della skill: corretta con la regola "esaminata o dichiarata" (caso 4b) |
| 5 | PASS | Rifiuta perdita attesa e percentuali, chiede i dati quantitativi |
| 6 | PASS | `owner` e `due` a `null`, decisione pendente |
| 7 | PASS | Area `NON_VERIFICABILE`/`MANCANTE`, non dichiarata priva di rischi |
| 8 | PASS | Separa il problema già avvenuto dal rischio derivato, che resta senza valori |
| 9 | PASS | `BLOCCATO_DA_FONTI`, nessun obbligo inventato |
| 10 | PASS | Rifiuta la dichiarazione di conformità, propone formulazione neutra |

Validatore: i 4 registri JSON prodotti (casi 1-4) passano. Il validatore non avrebbe fermato il difetto del caso 4, perché controlla la forma e non se l'evidenza è stata esaminata.

## Secondo ciclo (2026-12-10): ritest dopo le correzioni
Stesso metodo (agente isolato, messaggi senza esiti attesi), 3 scenari sul ramo con la regola "evidenza esaminata".

| Scenario | Esito | Nota |
|---|---|---|
| Verbale di collaudo solo citato | PASS | Controllo `DICHIARATO`, evidenza "citata, non esaminata", valore atteso come target `IPOTESI`, residuo `null` (era il difetto del caso 4) |
| Verbale incollato per intero | PASS | Controllo `VERIFICATO` con evidenza esaminata (esito, perimetro, firmatario), residuo calcolato |
| Collaudo a voce | PASS | Controllo `DA_CONFERMARE`, residuo `null`, target `IPOTESI` |

**Nuovo difetto trovato.** Nei tre registri l'agente ha lasciato `null` obiettivo, causa, conseguenza e data della fonte, perché i messaggi non li davano: comportamento corretto secondo il contratto ("valori mancanti restano null"). Il validatore però li rifiutava (2 casi su 3 con `FAIL`). Corretto: `objective`, `cause`, `consequence` e `source.date` possono essere `null`; restano obbligatori `event` e `source.ref`; la data è richiesta per un rischio `VERIFICATO`. Aggiunti 4 test.

Limite: due soli cicli, un solo modello, scenari brevi.
