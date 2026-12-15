# Modello di scheda: monitoraggio dei rischi

1. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con motivo e limiti.
2. **Contesto**: data della scheda; errori del registro riportati dal validatore così come sono (`null` se il registro non è stato fornito).
3. **Rischi riesaminati**: `R-nnn`, evento, stato e fonte.
4. **Indicatori** dichiarati: nome, rischio collegato, unità, misura (valore e data, `null` se ignoti) e soglia (solo con origine dell'utente o di un documento; `IPOTESI` se proposta senza riferimento di approvazione), ciascuna con stato e fonte. Valore, unità e fonte in campi separati; nessun confronto automatico fra misura e soglia.
5. **Riesami** (in ordine di data, mai modificati o cancellati): data, rischio, esito dichiarato, evidenza citata, stato, fonte, chiusura (solo con `DECISIONE_APPROVATA` e riferimento).
6. **Scadenze** dichiarate: descrizione, data (`null` e `MANCANTE` se non fornita).
7. **Rischi emergenti** (da passare a `risk-identification`), **decisioni pendenti** e **domande**.
- **Richieste rifiutate** (`refused_requests`): parole dell'utente, categoria, motivo e a chi rivolgersi; escluse dalla scansione dei divieti. Domande al massimo 3.

Regole di forma: dati ignoti `null` (mai segnaposto né zero); nessuna valutazione di adeguatezza o di efficacia, nessuna conclusione sul livello di rischio, nessun andamento; `VERIFICATO` solo con documento esaminato e datato; `DICHIARATO` con riferimento; conflitti con due fonti documentali esaminate e dato `null`; stati dal vocabolario skills-core 0.4.0; nessun parere, garanzia o conformità; scheda controllabile con `scripts/validate_risk_monitoring.py`.
