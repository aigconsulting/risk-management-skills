# Modello di output: registro di valutazione

Il registro è un JSON validabile con `python3 scripts/validate_register.py <file>` (vedi `example-register.json`). Sintesi da affiancare in prosa:

1. **Contesto**: obiettivi, perimetro, data di riferimento, scala usata e suo stato (`DECISIONE_APPROVATA` o `PROPOSTA`).
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con il motivo in una riga.
3. **Registro**: per ogni rischio ID `R-nnn`, obiettivo, causa, evento incerto, conseguenza, fonte e data, stato (sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md)).
4. **Valutazione**: inerente (senza controlli), residuo (solo con controlli documentati ed evidenza di efficacia), target (sempre `IPOTESI`).
5. **Controlli**: descrizione, evidenza di efficacia o `null`, stato.
6. **Incertezze e decisioni pendenti**, con chi deve deciderle solo se indicato nelle fonti.
7. **Non determinato**: proprietari e scadenze non forniti restano `null`.
