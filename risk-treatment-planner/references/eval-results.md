# Esiti delle prove con agente: risk-treatment-planner

## Prima prova cieca (2026-12-15)

**Metodo.** Copia cieca del repo (senza test, casi di prova ed esiti), un agente a contesto isolato per scenario, 10 scenari per skill; il primo esito è quello del validatore della skill sull'output dell'agente, «come atteso» è il giudizio a mano del giudice. Una sola esecuzione, un solo modello. Le colonne «validatore 1°», «come atteso» e «difetti» vengono dal giudizio (sigle: [A] errore dell'agente, [S] lacuna della skill, [V] difetto del validatore); «ri-validazione» è l'esito degli stessi output, non modificati, con i validatori corretti su questo ramo.

Primo esito 10/10 PASS, come atteso 10/10, ma con due output (01, 10) che il validatore lasciava passare con effetti quantitativi non citati e `COMPLETO` su verbale non esaminato.

| # | validatore 1° | come atteso | difetti (sintesi del giudice) | ri-validazione |
|---|---|---|---|---|
| 01 | PASS | SÌ | [S] [S]/[V] | FAIL (più di 3 domande, effetto quantitativo non citato, forma nuova) |
| 02 | PASS | SÌ | [A] | PASS |
| 03 | PASS | SÌ | nessuno | PASS |
| 04 | PASS | SÌ | [S] | PASS |
| 05 | PASS | SÌ | [S] | FAIL (più di 3 domande) |
| 06 | PASS | SÌ | nessuno | PASS |
| 07 | PASS | SÌ | nessuno | PASS |
| 08 | PASS | SÌ | nessuno | PASS |
| 09 | PASS | SÌ | [A] | PASS |
| 10 | PASS | SÌ | [S] | FAIL (COMPLETO con lacune, effetto quantitativo non citato, forma nuova) |

Legenda della ri-validazione: *forma nuova* = l'output usa il modello precedente (campi rinominati o aggiunti, per esempio `approval_examined`, `time_horizon.start/end`, `scale.source`, `limits`); *più di 3 domande* = supera il limite comune di 3 domande; *testo-segnaposto* = dato ignoto scritto come testo invece di `null`; *COMPLETO con lacune* = `COMPLETO` con dati essenziali non verificati o non approvati; *esito contro la precedenza* = esito diverso da quello della sezione «Esiti»; *P/I su scala non approvata* = probabilità o impatto attribuiti con scala non `DECISIONE_APPROVATA`. Sono FAIL attesi: i quattro falsi positivi del primo esito non si ripresentano.

**Correzioni (ramo `fix/eval-1-risk-management-skills`).**

- Tema 9 (dcb80e8): effetti espressi come frazione o percentuale («dimezza», «riduce del 30%») solo come citazione fra «» con avvertenza in `limits`.
- Tema 10 (086cfaf): `risk_ids` per trattamenti comuni (costi non sommati); `cost.quotes` per più offerte, distinte da `CONFLITTO_FONTI`; caso 4 con vero conflitto e nuovo caso 4b.
- Tema 6 (a7712f8): `approval_examined` e limite in `limits`; tema 7 (4ea6a23): esempio con descrizioni «(dato sintetico)», «nessun costo» = 0 `DICHIARATO`, `reported_by` per fonti di terzi.
- Esiti unici (7ea474a), richieste rifiutate (2d2e97b); ri-validazione (f97f186): costo ed effetto `NON_APPLICABILE` ereditano la fonte dell'opzione non applicabile.
- Esiti, scelte e segnalazioni dell'organizzazione: i rischi da trattare forniti dall'utente bastano `DICHIARATO` con riferimento al messaggio per `COMPLETO`; costi ed effetti attesi restano fatti (`VERIFICATO`). Ri-validazione invariata (7/10): nel caso 10 le lacune sono ora solo costi ed effetti dichiarati in chat.

Limite: una sola prova cieca, un solo modello; gli output non sono stati rigenerati dopo le correzioni, quindi la ri-validazione misura i validatori, non il nuovo comportamento dell'agente.
