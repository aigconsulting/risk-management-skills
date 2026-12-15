# Modello di elenco: rischi identificati

1. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con motivo e limiti.
2. **Contesto**: data di riferimento, perimetro e obiettivo come detti, con stato e fonte (`null` e `MANCANTE` se non detti; `DA_CONFERMARE` se vaghi).
3. **Aree**: le cinque aree (operativa, finanziaria, tecnologica, commerciale, normativa) con stato e fonte consultata; `MANCANTE` se senza evidenze (mai «senza rischi»); un'area dichiarata esaminata senza eventi è `DICHIARATO` con la nota «nessun evento dichiarato: non significa assenza di rischio»; `NON_APPLICABILE` se l'utente la dichiara fuori perimetro.
4. **Problemi già manifestati**: fatti accaduti, con fonte e stato, separati dai rischi.
5. **Rischi**: per ogni voce `R-nnn` titolo, area, evento incerto, cause (più cause per lo stesso evento), conseguenza (`null` se ignote), stato e fonte (tipo `documento` o `messaggio_utente`, riferimento, data, esaminata sì/no). Senza origine dichiarata o documentale: voce `PROPOSTA` con evento, cause, conseguenza e fonte `null`, e una nota su cosa chiedere. Conflitto fra due documenti esaminati: `CONFLITTO_FONTI` con evento `null` e le due fonti.
6. **Non compaiono**: probabilità, impatto, indici, controlli, proprietari, scadenze, trattamenti (altre skill).
- **Richieste rifiutate** (`refused_requests`): parole dell'utente, categoria, motivo e a chi rivolgersi; escluse dalla scansione dei divieti. Domande al massimo 3.

Regole di forma: dati ignoti `null` (mai segnaposto né zero); nessun rischio inventato; `VERIFICATO` solo con documento esaminato e datato; `DICHIARATO` con riferimento; stati dal vocabolario skills-core 0.4.0; nessun parere, garanzia, conformità o giudizio sul livello di rischio; elenco controllabile con `scripts/validate_risk_identification.py`.
