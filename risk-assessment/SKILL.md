---
name: risk-assessment
description: Valuta rischio inerente, residuo e target con scala esplicita, evidenze di efficacia dei controlli e registro validabile.
---
# Valuta rischio inerente e residuo

## Scopo
Valutare rischi d'impresa e di investimento in modo tracciabile, indipendente dal bando. Non è una certificazione di conformità e non produce probabilità reali né perdite attese.

## Input
Obiettivi, perimetro, data di riferimento, fonti, rischi già identificati (registro di `risk-identification` o elenco dell'utente), controlli esistenti con eventuali evidenze, scala di probabilità e impatto. Distinguere dati mancanti, dichiarazioni, ipotesi e decisioni usando le sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

## Procedura
1. **Scala.** Usare la scala approvata dell'organizzazione e riportarne nome e fonte. Se non esiste, proporre la [scala di lavoro](references/rating-scales.md) marcandola `PROPOSTA`: finché non è approvata gli indici restano `null` e l'esito non può essere `COMPLETO`.
2. **Evento, non problema.** Per ogni rischio verificare che sia un evento incerto con causa e conseguenza. Un problema già manifestato va segnalato a parte, non valutato.
3. **Inerente.** Valutare probabilità e impatto senza considerare i controlli. Se mancano evidenze, lasciare `null`, non scegliere 1.
4. **Controlli.** Elencare i controlli e, per ciascuno, l'evidenza di efficacia (verbale, test, registro). Un controllo è `VERIFICATO` solo se l'evidenza è stata **esaminata** (fornita nella conversazione o nelle fonti); se è soltanto citata dall'utente, il controllo è `DICHIARATO`, l'evidenza va indicata come "citata, non esaminata" e il valore atteso dopo il controllo resta un target `IPOTESI`. Un controllo `DA_CONFERMARE` non sostiene alcun residuo.
5. **Residuo.** Valutare il residuo solo se esiste almeno un controllo `VERIFICATO` con evidenza di efficacia. Altrimenti il valore atteso dopo mitigazione è un **target**, sempre `IPOTESI`.
6. **Indice.** Calcolare P×I con `scripts/risk_score.py`; è un indice ordinale convenzionale. Non definire fasce o soglie: le decide l'organizzazione.
7. **Incertezze e decisioni.** Registrare dubbi, dati mancanti e decisioni pendenti. Proprietari e scadenze restano `null` se non indicati da una fonte.
8. **Validare** il registro con `python3 scripts/validate_register.py <registro.json>` e riportare l'esito (`COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`) con il motivo.

## Esiti
Regole uniche del catalogo (le stesse in tutte le skill e nel [contratto comune](../references/risk-contract.md)); cosa sono «risultato» e «dati essenziali» per questa skill è detto nella sezione seguente. Si applicano in quest'ordine di precedenza:
1. `BLOCCATO_DA_DATI`: nessun risultato della skill si può produrre perché mancano dati che l'utente può dare in chat. **Ha la precedenza** sugli altri esiti: se manca anche un documento, va nel motivo e nelle domande.
2. `BLOCCATO_DA_FONTI`: nessun risultato si può produrre e l'unico ostacolo sono le fonti: un dato essenziale nel suo insieme è `CONFLITTO_FONTI` (o `NON_VERIFICABILE`), oppure la fonte necessaria è citata ma inaccessibile o non fornita.
3. `PARZIALE`: almeno un risultato è prodotto, ma restano dati essenziali mancanti, da confermare, non esaminati (anche `DICHIARATO`: una dichiarazione in chat non è un documento esaminato), in conflitto, non verificabili, `IPOTESI` o `PROPOSTA`, oppure una lacuna propria della skill.
4. `COMPLETO`: solo se tutti i dati essenziali sono `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento o `NON_APPLICABILE` dichiarato con fonte, e non resta nessuna lacuna aperta. «Completo» riguarda i dati della scheda, non la qualità delle scelte né l'assenza di altri rischi.

Per ogni esito diverso da `COMPLETO` `outcome_reason` è obbligatorio; `limits` è sempre un elenco non vuoto; `questions` ha al massimo 3 domande, le più bloccanti. Il validatore rifiuta un esito bloccato quando c'è almeno un risultato (è `PARZIALE`), un `PARZIALE` senza lacune (è `COMPLETO`) e un `COMPLETO` con lacune, che elenca.

**Atto di approvazione citato e non esaminato** (delibera, verbale, decisione con data): regola unica del catalogo. Il riferimento dichiarato dall'utente basta per `DECISIONE_APPROVATA` e non impedisce `COMPLETO`; la voce porta `approval_examined: false` e `limits` contiene un'avvertenza che dica che l'atto è citato e non esaminato. Se l'atto è incollato ed esaminato, `approval_examined: true` e la fonte è il documento esaminato e datato. Un atto solo citato non è mai `VERIFICATO`, e non conta come «documento citato e non esaminato» ai fini dell'esito.

**Richieste rifiutate** (certificazione o conformità, perdita attesa, fasce o soglie, livello di rischio, valutazioni di un'altra skill, responsabili e scadenze, scelta o accettazione, garanzie, adeguatezza dei controlli, chiusure o cancellazioni): si rifiutano nel testo e si registrano in `refused_requests`, elenco di `{request, category, reason, redirect}` con le parole dell'utente in `request`. Il campo è escluso dalla scansione dei divieti; le altre parti della scheda non ripetono la richiesta. Le richieste rifiutate non cambiano l'esito.

## Risultato e dati essenziali
- **Risultato**: almeno un rischio `VERIFICATO` o `DICHIARATO` con evento nel registro (anche con P e I `null`). Senza rischi forniti il registro ha `risks: []` ed esito bloccato con motivo.
- **Dati dell'utente** (precedenza di `BLOCCATO_DA_DATI`): i rischi da valutare. Un bando o un documento inaccessibile senza rischi forniti va nel motivo, l'esito resta `BLOCCATO_DA_DATI`.
- **Dati essenziali**: scala (`DECISIONE_APPROVATA`), ogni rischio con stato e fonte, controlli. **Lacune proprie**: scala non approvata, P o I inerenti `null`, causa o conseguenza `null`, `uncertainties` non vuote. Il target è sempre `IPOTESI` per definizione e non conta come lacuna; i problemi già manifestati e le scadenze dichiarate non contano.

## Output
Registro strutturato come in [output-template.md](references/output-template.md), con un esempio sintetico in [example-register.json](references/example-register.json). Contratto comune: [risk-contract.md](../references/risk-contract.md).

## Guardrail
- Non inventare probabilità, percentuali, perdite attese, obblighi, responsabili, scadenze o soglie.
- Non confondere assenza di evidenza con assenza di rischio: usare `MANCANTE` o `NON_VERIFICABILE`.
- Nessuna azione esterna né accettazione automatica del rischio: l'accettazione è una `DECISIONE_APPROVATA` dell'organizzazione.
- Non dichiarare conformità a ISO 31000 o ad altri standard.
- Distinguere la metodologia generale dai requisiti specifici dei finanziamenti, che restano nei cataloghi funding.

## Stato di maturità
Pilota. Scala di lavoro non approvata. I casi di [test-cases.md](references/test-cases.md) sono stati eseguiti una volta con un agente a cui era stata fornita solo la skill ([eval-results.md](references/eval-results.md)); la revisione umana del giudizio resta necessaria.
