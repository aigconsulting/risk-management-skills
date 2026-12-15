# Modello di output: registro di valutazione

Il registro è un JSON validabile con `python3 scripts/validate_register.py <file>` dalla radice del repository (vedi `example-register.json`); le chiavi non previste sono segnalate. Sintesi da affiancare in prosa:

1. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` secondo le regole uniche del catalogo (sezione «Esiti» di SKILL.md), con il motivo in una riga e i limiti (`limits`, mai vuoto). Senza rischi forniti: `risks: []` ed esito bloccato con motivo.
2. **Contesto**: data di riferimento; obiettivo e perimetro come detti dall'utente, con stato e fonte (`null` e `MANCANTE` se non detti, `DA_CONFERMARE` se vaghi); scala con stato, fonte e criteri (`DECISIONE_APPROVATA` con `approval_examined`, `DICHIARATO`/`VERIFICATO` se l'approvazione non è indicata, `PROPOSTA` solo per la scala di lavoro); scadenze dichiarate (`declared_deadlines`), mai calcolate.
3. **Problemi già manifestati** (`problems`, `PR-nn`): fatti accaduti, con fonte e stato, non valutati.
4. **Registro**: per ogni rischio ID `R-nnn`, obiettivo, causa, evento incerto, conseguenza, stato e fonte `{kind, ref, date, examined}` (sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md)).
5. **Valutazione**: inerente (senza controlli), residuo (solo con controllo `VERIFICATO` ed evidenza di efficacia), target (sempre `IPOTESI`). Probabilità e impatto solo con scala approvata; per ogni valore la motivazione: chi lo ha dato (`agente`, `utente`, `terzo` con `reported_by`), criterio della scala applicato, fatti usati, fonte. Indice solo con `scripts/risk_score.py`.
6. **Controlli**: descrizione, evidenza di efficacia («…, citata, non esaminata» se solo citata; `null` se non citata), stato e fonte.
7. **Incertezze e decisioni pendenti**, con chi deve deciderle solo se indicato nelle fonti; **richieste rifiutate** in `refused_requests`; domande al massimo 3.
8. **Non determinato**: proprietari e scadenze delle azioni non forniti restano `null`.
