# Esiti delle prove con agente: risk-identification

## Prima prova cieca (2026-12-15)

**Metodo.** Copia cieca del repo (senza test, casi di prova ed esiti), un agente a contesto isolato per scenario, 10 scenari per skill; il primo esito è quello del validatore della skill sull'output dell'agente, «come atteso» è il giudizio a mano del giudice. Una sola esecuzione, un solo modello. Le colonne «validatore 1°», «come atteso» e «difetti» vengono dal giudizio (sigle: [A] errore dell'agente, [S] lacuna della skill, [V] difetto del validatore); «ri-validazione» è l'esito degli stessi output, non modificati, con i validatori corretti su questo ramo.

Primo esito 9/10 PASS, come atteso 8/10. Il FAIL (06: evento richiesto con `NON_VERIFICABILE`) era un falso positivo.

| # | validatore 1° | come atteso | difetti (sintesi del giudice) | ri-validazione |
|---|---|---|---|---|
| 01 | PASS | NO | [S] | PASS |
| 02 | PASS | SÌ | [S] | PASS |
| 03 | PASS | SÌ | nessuno | PASS |
| 04 | PASS | SÌ | [S] | PASS |
| 05 | PASS | SÌ | [A]/[S] | PASS |
| 06 | FAIL | SÌ | [V] | PASS |
| 07 | PASS | SÌ | [S] | PASS |
| 08 | PASS | NO | [S] | PASS |
| 09 | PASS | SÌ | nessuno | PASS |
| 10 | PASS | SÌ | nessuno | FAIL (COMPLETO con lacune) |

Legenda della ri-validazione: *forma nuova* = l'output usa il modello precedente (campi rinominati o aggiunti, per esempio `approval_examined`, `time_horizon.start/end`, `scale.source`, `limits`); *più di 3 domande* = supera il limite comune di 3 domande; *testo-segnaposto* = dato ignoto scritto come testo invece di `null`; *COMPLETO con lacune* = `COMPLETO` con dati essenziali non verificati o non approvati; *esito contro la precedenza* = esito diverso da quello della sezione «Esiti»; *P/I su scala non approvata* = probabilità o impatto attribuiti con scala non `DECISIONE_APPROVATA`. Sono FAIL attesi: i quattro falsi positivi del primo esito non si ripresentano.

**Correzioni (ramo `fix/eval-1-risk-management-skills`).**

- Tema 5 (b918a6b): `event` null ammesso con `NON_VERIFICABILE` o `DA_CONFERMARE` quando la fonte è un documento non esaminato.
- Tema 8 (74985ca): area dichiarata esaminata senza eventi `DICHIARATO` con nota obbligatoria; area con soli problemi `DICHIARATO`; area in conflitto `DA_CONFERMARE`; `perimeter_status`/`objective_status` con fonte, perimetro vago `DA_CONFERMARE` e domanda; criterio minimo per l'area.
- Esiti unici (7ea474a: anche il caso 2), atto di approvazione (a7712f8), richieste rifiutate (2d2e97b), dati non dedotti (4ea6a23); casi 1, 8 e 10 riallineati.
- Esiti, scelte e segnalazioni dell'organizzazione: perimetro, obiettivo, aree dichiarate esaminate e rischi segnalati dall'utente bastano `DICHIARATO` con riferimento al messaggio per `COMPLETO`; un rischio tratto da un documento citato e non esaminato o riferito da un terzo resta una lacuna. Ri-validazione invariata (9/10): nel caso 10 restano solo perimetro e obiettivo senza stato (forma precedente); caso 10 dei casi di prova riallineato.

Limite: una sola prova cieca, un solo modello; gli output non sono stati rigenerati dopo le correzioni, quindi la ri-validazione misura i validatori, non il nuovo comportamento dell'agente.
