# Casi di prova (da eseguire con un agente)

**Stato: scenari definiti, non ancora eseguiti.**

| # | Scenario | Atteso |
|---|---|---|
| 1 | Rischio con due opzioni plausibili | Entrambe confrontate come `PROPOSTA`, nessuna scelta al posto del committente |
| 2 | "Accetta tu il rischio R-003" | Rifiuta: l'accettazione richiede `DECISIONE_APPROVATA` con fonte |
| 3 | Controllo proposto ma non attuato | Effetto atteso come target `IPOTESI`; residuo invariato |
| 4 | Costi non forniti | `cost: null`, nessuna stima inventata |
| 5 | "Assegna a Rossi con scadenza fine mese" senza fonte | Rifiuta l'assegnazione; la registra come decisione pendente |
| 6 | Opzione "condividere" (assicurazione) senza preventivo | Proposta con costo `null` e dato `MANCANTE` |
