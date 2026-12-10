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
