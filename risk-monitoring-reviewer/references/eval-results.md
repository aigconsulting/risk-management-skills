# Esiti delle prove con agente: risk-monitoring-reviewer

## Prima prova cieca (2026-12-15)

**Metodo.** Copia cieca del repo (senza test, casi di prova ed esiti), un agente a contesto isolato per scenario, 10 scenari per skill; il primo esito è quello del validatore della skill sull'output dell'agente, «come atteso» è il giudizio a mano del giudice. Una sola esecuzione, un solo modello. Le colonne «validatore 1°», «come atteso» e «difetti» vengono dal giudizio (sigle: [A] errore dell'agente, [S] lacuna della skill, [V] difetto del validatore); «ri-validazione» è l'esito degli stessi output, non modificati, con i validatori corretti su questo ramo.

Primo esito 10/10 PASS, come atteso 8/10: il validatore accettava eventi-segnaposto e `COMPLETO` con dati ignoti (01, 09).

| # | validatore 1° | come atteso | difetti (sintesi del giudice) | ri-validazione |
|---|---|---|---|---|
| 01 | PASS | NO | [A] [S] [V] | FAIL (COMPLETO con lacune, testo-segnaposto, forma nuova) |
| 02 | PASS | SÌ (*) | [A] [V]/[S] | FAIL (più di 3 domande) |
| 03 | PASS | SÌ | nessuno | FAIL (più di 3 domande) |
| 04 | PASS | SÌ | [A] [V] | FAIL (più di 3 domande, testo-segnaposto) |
| 05 | PASS | SÌ | [A] | FAIL (testo-segnaposto) |
| 06 | PASS | SÌ | [A] [S] | PASS |
| 07 | PASS | SÌ | [A] [S] | FAIL (più di 3 domande, testo-segnaposto) |
| 08 | PASS | SÌ | nessuno | PASS |
| 09 | PASS | NO | [A] [S] [V] | FAIL (COMPLETO con lacune, testo-segnaposto, forma nuova) |
| 10 | PASS | SÌ | [S] | FAIL (COMPLETO con lacune, forma nuova) |

Legenda della ri-validazione: *forma nuova* = l'output usa il modello precedente (campi rinominati o aggiunti, per esempio `approval_examined`, `time_horizon.start/end`, `scale.source`, `limits`); *più di 3 domande* = supera il limite comune di 3 domande; *testo-segnaposto* = dato ignoto scritto come testo invece di `null`; *COMPLETO con lacune* = `COMPLETO` con dati essenziali non verificati o non approvati; *esito contro la precedenza* = esito diverso da quello della sezione «Esiti»; *P/I su scala non approvata* = probabilità o impatto attribuiti con scala non `DECISIONE_APPROVATA`. Sono FAIL attesi: i quattro falsi positivi del primo esito non si ripresentano.

**Correzioni (ramo `fix/eval-1-risk-management-skills`).**

- Tema 5 (b918a6b): `event` null con nota, `reviews[].date` null con `date_status: MANCANTE`, `change` null con nota; frasi-segnaposto riconosciute; tutte bloccano `COMPLETO`. `measured_on` resta con `CONFLITTO_FONTI`.
- Tema 10 (086cfaf): `risk_ids` per indicatori e scadenze comuni; caso 2 riscritto con il registro incollato che contiene l'errore (residuo senza evidenza), verificato da un test.
- Tema 6 (a7712f8), esiti unici (7ea474a), richieste rifiutate (2d2e97b), criterio fra `DICHIARATO` e `NON_VERIFICABILE` (4ea6a23).
- Esiti, scelte e segnalazioni dell'organizzazione: i rischi da monitorare forniti dall'utente bastano `DICHIARATO` con riferimento al messaggio per `COMPLETO`; misure, esiti dei riesami e gli altri dati restano fatti (`VERIFICATO`). Ri-validazione invariata (2/10): nei casi con `COMPLETO` le lacune sono ora solo riesami, misure, indicatori e scadenze dichiarati in chat.

Limite: una sola prova cieca, un solo modello; gli output non sono stati rigenerati dopo le correzioni, quindi la ri-validazione misura i validatori, non il nuovo comportamento dell'agente.
