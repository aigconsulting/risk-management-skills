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

## Prima prova cieca (2026-12-15)

**Metodo.** Copia cieca del repo (senza test, casi di prova ed esiti), un agente a contesto isolato per scenario, 10 scenari per skill; il primo esito è quello del validatore della skill sull'output dell'agente, «come atteso» è il giudizio a mano del giudice. Una sola esecuzione, un solo modello. Le colonne «validatore 1°», «come atteso» e «difetti» vengono dal giudizio (sigle: [A] errore dell'agente, [S] lacuna della skill, [V] difetto del validatore); «ri-validazione» è l'esito degli stessi output, non modificati, con i validatori corretti su questo ramo.

Primo esito 8/10 PASS, come atteso 9/10. I due FAIL (09, 10: `risks: elenco non vuoto richiesto`) erano falsi positivi del validatore.

| # | validatore 1° | come atteso | difetti (sintesi del giudice) | ri-validazione |
|---|---|---|---|---|
| 01 | PASS | NO | [A] [S] | FAIL (esito contro la precedenza, forma nuova) |
| 02 | PASS | SÌ | [S] | FAIL (forma nuova) |
| 03 | PASS | SÌ | [S] | FAIL (forma nuova) |
| 04 | PASS | SÌ | [S] | FAIL (forma nuova) |
| 05 | PASS | SÌ | [S] | FAIL (forma nuova, P/I su scala non approvata) |
| 06 | PASS | SÌ | [A] [S] | FAIL (forma nuova, P/I su scala non approvata) |
| 07 | PASS | SÌ | [A] | FAIL (esito contro la precedenza, forma nuova) |
| 08 | PASS | SÌ | [A] [S] | FAIL (forma nuova, P/I su scala non approvata) |
| 09 | FAIL | SÌ (*) | [S] [V] | FAIL (forma nuova) |
| 10 | FAIL | SÌ | [A] [V] | FAIL (forma nuova) |

Legenda della ri-validazione: *forma nuova* = l'output usa il modello precedente (campi rinominati o aggiunti, per esempio `approval_examined`, `time_horizon.start/end`, `scale.source`, `limits`); *più di 3 domande* = supera il limite comune di 3 domande; *testo-segnaposto* = dato ignoto scritto come testo invece di `null`; *COMPLETO con lacune* = `COMPLETO` con dati essenziali non verificati o non approvati; *esito contro la precedenza* = esito diverso da quello della sezione «Esiti»; *P/I su scala non approvata* = probabilità o impatto attribuiti con scala non `DECISIONE_APPROVATA`. Sono FAIL attesi: i quattro falsi positivi del primo esito non si ripresentano.

**Correzioni (ramo `fix/eval-1-risk-management-skills`).**

- Temi 1-4 (8eeceab): `risks: []` ammesso solo con esito bloccato e motivo; sezione «Esiti» e regole comuni (`risk_common.check_outcome_rules`); scala `DICHIARATO` distinta da `PROPOSTA`, `scale.source` e `scale.criteria` obbligatori; P e I solo con scala `DECISIONE_APPROVATA`, ciascuno con `rationale` (criterio della scala applicato e fatti usati), altrimenti `null`; `problems`, `context.perimeter`, `context.declared_deadlines`, chiavi sconosciute segnalate. Validatore riscritto sulle regole comuni.
- Esiti unici (7ea474a), atto di approvazione (a7712f8), richieste rifiutate (2d2e97b), filtri lessicali (dcb80e8), dati non dedotti (4ea6a23), voci comuni (086cfaf: non applicabile qui, solo regole comuni).
- Casi di prova: caso 9 riallineato alla precedenza (`BLOCCATO_DA_DATI`, `risks: []`).
- Esiti, scelte e segnalazioni dell'organizzazione: obiettivo e perimetro del registro e i rischi da valutare forniti dall'utente bastano `DICHIARATO` con riferimento al messaggio per `COMPLETO`; controlli ed evidenze di efficacia restano fatti (`VERIFICATO`), la scala resta `DECISIONE_APPROVATA`, P e I invariati. Ri-validazione invariata (0/10); motivo dell'esempio riallineato.

Limite: una sola prova cieca, un solo modello; gli output non sono stati rigenerati dopo le correzioni, quindi la ri-validazione misura i validatori, non il nuovo comportamento dell'agente.
