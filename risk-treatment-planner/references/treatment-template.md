# Modello di piano: opzioni di trattamento

1. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con motivo e limiti.
2. **Contesto**: data di riferimento, valuta (`null` se non detta).
3. **Rischi da trattare**: identificativo `R-nnn`, evento, stato e fonte (dal registro o dalla dichiarazione dell'utente).
4. **Opzioni** (una per opzione e per rischio, mai «migliore»): `evitare`, `ridurre`, `condividere`, `accettare`, ciascuna con descrizione breve e stato `PROPOSTA`, `DECISIONE_APPROVATA` (solo con il riferimento dichiarato dall'utente) o `NON_APPLICABILE` (con la fonte che lo dice).
5. **Costo** e **effetto atteso** di ogni opzione: valore (`null` se ignoto), unità o descrizione, stato e fonte (tipo `documento` o `messaggio_utente`, riferimento, data, esaminata sì/no). Mai stime della skill, mai residuo o target.
6. **Proprietario e scadenza**: solo con il riferimento della decisione; altrimenti `null`. Dipendenze come elenco di testi o `null`.
7. **Decisioni pendenti e domande**: chi decide solo se una fonte lo indica.
- **Richieste rifiutate** (`refused_requests`): parole dell'utente, categoria, motivo e a chi rivolgersi; escluse dalla scansione dei divieti. Domande al massimo 3.

Regole di forma: dati ignoti `null` (mai segnaposto né zero); costi ed effetti mai inventati; `VERIFICATO` solo con documento esaminato e datato; `DICHIARATO` con riferimento; conflitti con due fonti documentali esaminate e dato `null`; stati dal vocabolario skills-core 0.4.0; nessun residuo, target, scelta, parere, garanzia o conformità; piano controllabile con `scripts/validate_risk_treatment.py`.
