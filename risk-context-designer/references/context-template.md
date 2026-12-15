# Modello di scheda: contesto del rischio

1. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con motivo e limiti.
2. **Contesto**: data di riferimento, organizzazione (`null` se non detta), orizzonte (inizio e fine separati, ciascuno con data o `null`, stato e fonte; la scadenza di un obiettivo va nell'obiettivo, non nell'orizzonte), obiettivi, perimetro incluso ed escluso, interessati, vincoli: ogni voce con identificativo, descrizione breve, stato e fonte (tipo `documento` o `messaggio_utente`, riferimento, data, esaminata sì/no).
3. **Scala**: nome e versione (`null` se ignoti), livelli ordinali di probabilità e impatto (`null` se ignoti), stato (`DECISIONE_APPROVATA` solo con il riferimento dell'approvazione; `PROPOSTA` solo per la scala di lavoro 1-5 di `risk-assessment`) e fonte.
4. **Base dell'impatto**: dimensione (`tempo`, `costo`, `qualita`, `altro`), unità, periodo di riferimento e sua unità; `null` con `MANCANTE` se non definiti.
5. **Criteri di accettabilità**: solo dichiarati o verificati; descrizione senza cifre, soglia numerica e unità in campi separati, stato e fonte; `MANCANTE` se non esistono. Nessuna fascia.
6. **Decisioni pendenti e domande**: chi decide solo se una fonte lo indica.
- **Richieste rifiutate** (`refused_requests`): parole dell'utente, categoria, motivo e a chi rivolgersi; escluse dalla scansione dei divieti. Domande al massimo 3.

Regole di forma: dati ignoti `null` (mai segnaposto né zero); scale, soglie e fasce mai inventate; `VERIFICATO` solo con documento esaminato e datato; `DICHIARATO` con riferimento; conflitti con due fonti documentali esaminate e dato `null`; stati dal vocabolario skills-core 0.4.0; nessuna certificazione, parere o garanzia; scheda controllabile con `scripts/validate_risk_context.py`.
