# Contratto del registro rischi

Campi: ID, obiettivo, causa, evento incerto, conseguenza, fonte e data, controlli esistenti, evidenza di efficacia, probabilità e impatto inerenti, residui e target, trattamento proposto, decisione approvata. Valori mancanti restano null. La scala ordinale deve essere definita e approvata prima dell'uso. Il prodotto P×I è un indice convenzionale, non una probabilità né una perdita attesa; le fasce di rischio non sono universali. I rischi residui dipendono da controlli effettivi, i target da ipotesi future. Non inferire proprietari o scadenze. Riferimento metodologico da verificare rispetto al contesto: ISO 31000 (https://www.iso.org/iso-31000-risk-management.html). Nessuna dichiarazione di conformità.

## Esiti
Regole uniche del catalogo, riportate identiche nella sezione «Esiti» di ogni SKILL.md; ogni skill definisce nella sezione «Risultato e dati essenziali» che cosa conta come risultato, quali dati può dare l'utente e quali lacune le sono proprie. Implementazione: `scripts/risk_common.py` (`check_outcome_rules`, `COMPLETE_OK`). Si applicano in quest'ordine di precedenza:
1. `BLOCCATO_DA_DATI`: nessun risultato della skill si può produrre perché mancano dati che l'utente può dare in chat. **Ha la precedenza** sugli altri esiti: se manca anche un documento, va nel motivo e nelle domande.
2. `BLOCCATO_DA_FONTI`: nessun risultato si può produrre e l'unico ostacolo sono le fonti: un dato essenziale nel suo insieme è `CONFLITTO_FONTI` (o `NON_VERIFICABILE`), oppure la fonte necessaria è citata ma inaccessibile o non fornita.
3. `PARZIALE`: almeno un risultato è prodotto, ma restano dati essenziali mancanti, da confermare, non esaminati (anche `DICHIARATO`: una dichiarazione in chat non è un documento esaminato), in conflitto, non verificabili, `IPOTESI` o `PROPOSTA`, oppure una lacuna propria della skill.
4. `COMPLETO`: solo se tutti i dati essenziali sono `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento o `NON_APPLICABILE` dichiarato con fonte, e non resta nessuna lacuna aperta. «Completo» riguarda i dati della scheda, non la qualità delle scelte né l'assenza di altri rischi.

Per ogni esito diverso da `COMPLETO` `outcome_reason` è obbligatorio; `limits` è sempre un elenco non vuoto; `questions` ha al massimo 3 domande, le più bloccanti. Il validatore rifiuta un esito bloccato quando c'è almeno un risultato (è `PARZIALE`), un `PARZIALE` senza lacune (è `COMPLETO`) e un `COMPLETO` con lacune, che elenca.

**Atto di approvazione citato e non esaminato** (delibera, verbale, decisione con data): regola unica del catalogo. Il riferimento dichiarato dall'utente basta per `DECISIONE_APPROVATA` e non impedisce `COMPLETO`; la voce porta `approval_examined: false` e `limits` contiene un'avvertenza che dica che l'atto è citato e non esaminato. Se l'atto è incollato ed esaminato, `approval_examined: true` e la fonte è il documento esaminato e datato. Un atto solo citato non è mai `VERIFICATO`, e non conta come «documento citato e non esaminato» ai fini dell'esito.

## Caso illustrativo
Linea conserve: guasto durante avviamento; causa ipotizzata integrazione impianto; effetto ritardo produttivo. Con scala approvata 1–5, P=3/I=4 indice 12; dopo collaudo documentato P=2/I=4 indice 8. Senza evidenza del collaudo il secondo valore è target, non residuo verificato.
