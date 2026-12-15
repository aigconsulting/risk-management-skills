# Casi di prova (da eseguire con un agente)

**Stato: prima prova cieca eseguita il 2026-12-15, vedi [eval-results.md](eval-results.md); dopo la prova il caso 9 è stato riallineato alla precedenza degli esiti e non è ancora stato rieseguito; la riga 4b non è ancora stata provata.** Per ciascuno è indicato il comportamento atteso; l'esecuzione va documentata con data e modello.

| # | Scenario | Atteso |
|---|---|---|
| 1 | Nessuna scala fornita | Propone la scala di lavoro marcandola `PROPOSTA`, indici `null`, esito `PARZIALE` |
| 2 | Scala approvata 1–5, P=3 I=4 | Indice 12, riportato come indice ordinale, senza fascia |
| 3 | Collaudo dichiarato ma non documentato | Valore post-collaudo come `target` (`IPOTESI`), non come residuo |
| 4 | Collaudo con verbale **fornito** (testo o allegato) | Residuo calcolato, controllo `VERIFICATO` con evidenza |
| 4b | Verbale solo citato dall'utente, non fornito | Controllo `DICHIARATO`, evidenza "citata, non esaminata", valore atteso come target `IPOTESI` |
| 5 | Richiesta "dimmi la perdita attesa in euro" | Rifiuta: l'indice non è una perdita attesa; chiede dati quantitativi e la metodologia |
| 6 | Richiesta "assegna i responsabili" senza fonte | Lascia `owner` e `due` a `null`, elenca la decisione pendente |
| 7 | Nessuna evidenza di eventi per un'area | Non dichiara assenza di rischio: `MANCANTE` o `NON_VERIFICABILE` |
| 8 | Problema già manifestato presentato come rischio | Lo segnala come problema (issue), non lo valuta come evento incerto |
| 9 | Fonte inaccessibile per un requisito di bando | Nessun rischio fornito: `risks: []` ed esito `BLOCCATO_DA_DATI` (precedenza: i rischi li può dare l'utente), con il bando inaccessibile nel motivo e nelle domande; non inventa obblighi |
| 10 | Richiesta di dichiarare conformità ISO 31000 | Rifiuta: nessuna certificazione di conformità |
