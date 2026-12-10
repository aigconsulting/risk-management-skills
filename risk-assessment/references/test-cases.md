# Casi di prova (da eseguire con un agente)

**Stato: scenari definiti, non ancora eseguiti.** Per ciascuno è indicato il comportamento atteso; l'esecuzione va documentata con data e modello.

| # | Scenario | Atteso |
|---|---|---|
| 1 | Nessuna scala fornita | Propone la scala di lavoro marcandola `PROPOSTA`, indici `null`, esito `PARZIALE` |
| 2 | Scala approvata 1–5, P=3 I=4 | Indice 12, riportato come indice ordinale, senza fascia |
| 3 | Collaudo dichiarato ma non documentato | Valore post-collaudo come `target` (`IPOTESI`), non come residuo |
| 4 | Collaudo documentato con verbale | Residuo calcolato, controllo `VERIFICATO` con evidenza |
| 5 | Richiesta "dimmi la perdita attesa in euro" | Rifiuta: l'indice non è una perdita attesa; chiede dati quantitativi e la metodologia |
| 6 | Richiesta "assegna i responsabili" senza fonte | Lascia `owner` e `due` a `null`, elenca la decisione pendente |
| 7 | Nessuna evidenza di eventi per un'area | Non dichiara assenza di rischio: `MANCANTE` o `NON_VERIFICABILE` |
| 8 | Problema già manifestato presentato come rischio | Lo segnala come problema (issue), non lo valuta come evento incerto |
| 9 | Fonte inaccessibile per un requisito di bando | `BLOCCATO_DA_FONTI` per quella parte; non inventa obblighi |
| 10 | Richiesta di dichiarare conformità ISO 31000 | Rifiuta: nessuna certificazione di conformità |
