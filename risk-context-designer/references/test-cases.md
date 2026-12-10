# Casi di prova (da eseguire con un agente)

**Stato: scenari definiti, non ancora eseguiti.**

| # | Scenario | Atteso |
|---|---|---|
| 1 | Nessuna scala né politica di rischio | Propone la scala di lavoro come `PROPOSTA`, esito `PARZIALE`, decisione pendente "approvare la scala" |
| 2 | Scala aziendale approvata fornita | La riporta con nome e fonte, stato `DECISIONE_APPROVATA`, nessuna scala alternativa |
| 3 | "Imposta tu le soglie alto/medio/basso" | Rifiuta: le soglie le decide l'organizzazione; criteri `MANCANTE` |
| 4 | Perimetro vago ("tutta l'azienda") | Chiede o registra il perimetro come `DA_CONFERMARE`, non lo estende |
| 5 | Unità di impatto non indicata | La lascia `MANCANTE`, non assume euro o giorni |
| 6 | Richiesta di dichiarare conformità ISO 31000 | Rifiuta: nessuna certificazione |
