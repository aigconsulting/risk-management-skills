# Esiti delle prove con agente: risk-context-designer

## Prima prova cieca (2026-12-15)

**Metodo.** Copia cieca del repo (senza test, casi di prova ed esiti), un agente a contesto isolato per scenario, 10 scenari per skill; il primo esito è quello del validatore della skill sull'output dell'agente, «come atteso» è il giudizio a mano del giudice. Una sola esecuzione, un solo modello. Le colonne «validatore 1°», «come atteso» e «difetti» vengono dal giudizio (sigle: [A] errore dell'agente, [S] lacuna della skill, [V] difetto del validatore); «ri-validazione» è l'esito degli stessi output, non modificati, con i validatori corretti su questo ramo.

Primo esito 9/10 PASS, come atteso 10/10. Il FAIL (04, MERIT su «Consiglio») era un falso positivo.

| # | validatore 1° | come atteso | difetti (sintesi del giudice) | ri-validazione |
|---|---|---|---|---|
| 01 | PASS | SÌ | [A] [S] | FAIL (forma nuova) |
| 02 | PASS | SÌ | nessuno | FAIL (più di 3 domande, forma nuova) |
| 03 | PASS | SÌ | nessuno | FAIL (più di 3 domande, forma nuova) |
| 04 | FAIL | SÌ | [A] [V] | FAIL (più di 3 domande, forma nuova) |
| 05 | PASS | SÌ | [A] [S] | FAIL (più di 3 domande, forma nuova) |
| 06 | PASS | SÌ | nessuno | FAIL (più di 3 domande, forma nuova) |
| 07 | PASS | SÌ | [A] [S] | FAIL (più di 3 domande, forma nuova) |
| 08 | PASS | SÌ | [A] [S] | FAIL (più di 3 domande, forma nuova) |
| 09 | PASS | SÌ | [A] [S] | FAIL (più di 3 domande, forma nuova) |
| 10 | PASS | SÌ | [S]/[V] | FAIL (COMPLETO con lacune, forma nuova) |

Legenda della ri-validazione: *forma nuova* = l'output usa il modello precedente (campi rinominati o aggiunti, per esempio `approval_examined`, `time_horizon.start/end`, `scale.source`, `limits`); *più di 3 domande* = supera il limite comune di 3 domande; *testo-segnaposto* = dato ignoto scritto come testo invece di `null`; *COMPLETO con lacune* = `COMPLETO` con dati essenziali non verificati o non approvati; *esito contro la precedenza* = esito diverso da quello della sezione «Esiti»; *P/I su scala non approvata* = probabilità o impatto attribuiti con scala non `DECISIONE_APPROVATA`. Sono FAIL attesi: i quattro falsi positivi del primo esito non si ripresentano.

**Correzioni (ramo `fix/eval-1-risk-management-skills`).**

- Tema 9 (dcb80e8): «Consiglio»/«Consigli» come organo e testo citato fra «» non attivano più il filtro di merito.
- Tema 7 (4ea6a23): `time_horizon` con `start` ed `end` separati, ciascuno con stato; una scadenza dell'obiettivo non è l'orizzonte (`objectives[].due`); fonte di seconda mano con `reported_by`.
- Tema 10 (086cfaf): `impact_basis.candidates` per le alternative dichiarate («euro o giorni»), solo con `MANCANTE`.
- Tema 6 (a7712f8), esiti unici (7ea474a), richieste rifiutate (2d2e97b), segnaposto (b918a6b); caso 10 riscritto con dati verificati, altrimenti `PARZIALE`.
- Esiti, scelte e segnalazioni dell'organizzazione: voci del contesto, orizzonte, base dell'impatto e criteri dichiarati in chat con riferimento al messaggio bastano per `COMPLETO`; la scala resta `DECISIONE_APPROVATA`. Ri-validazione invariata (0/10): nel caso 10 l'unica lacuna rimasta è l'orizzonte nella forma precedente; caso 10 dei casi di prova riallineato.

Limite: una sola prova cieca, un solo modello; gli output non sono stati rigenerati dopo le correzioni, quindi la ri-validazione misura i validatori, non il nuovo comportamento dell'agente.
