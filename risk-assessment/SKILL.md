---
name: risk-assessment
description: Valuta rischio inerente, residuo e target con scala esplicita, evidenze di efficacia dei controlli e registro validabile.
---
# Valuta rischio inerente e residuo

## Scopo
Valutare rischi d'impresa e di investimento in modo tracciabile, indipendente dal bando. Non è una certificazione di conformità e non produce probabilità reali né perdite attese.

## Input
Obiettivi, perimetro, data di riferimento, fonti, rischi già identificati (registro di `risk-identification` o elenco dell'utente), controlli esistenti con eventuali evidenze, scala di probabilità e impatto con i suoi criteri osservabili. Chiedere solo ciò che manca (al massimo 3 domande). Stati ammessi (dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md), versione 0.4.0): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti ammessi: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`.

## Procedura
1. **Contesto e scala.** `context.objective` e `context.perimeter` come li dice l'utente (mai dedotti dai rischi o dal nome del progetto), con `objective_status`/`perimeter_status` e fonte; `null` e `MANCANTE` se non detti, `DA_CONFERMARE` col testo dell'utente se vago («tutto l'hub, non so dire altro»). `context.scale` ha sempre `status` e `source` (`{kind, ref, date, examined}`):
   - `DECISIONE_APPROVATA` solo con il riferimento dell'approvazione (delibera, verbale, data) e `approval_examined` (vedi «Esiti»);
   - `DICHIARATO` (o `VERIFICATO` se il documento è esaminato) per una scala dell'organizzazione di cui non è indicata l'approvazione: livelli riportati, valori e indici `null`;
   - `PROPOSTA` solo per la [scala di lavoro](references/rating-scales.md) 1-5 della skill, con `source` `null`; `MANCANTE` se non c'è alcuna scala; `CONFLITTO_FONTI` con livelli `null` se due documenti esaminati non concordano.
   `criteria` riporta i criteri osservabili per livello (`{"probability": {"1": …}, "impact": {…}}`) come li dà la fonte della scala; `null` se non sono noti.
2. **Evento, non problema.** Per ogni rischio verificare che sia un evento incerto con causa e conseguenza. Un fatto già accaduto va in `problems` (`PR-nn`, descrizione, stato, fonte), non si valuta; l'eventuale rischio che si ripeta è una voce distinta in `risks`. Le scadenze dichiarate dall'utente («entro venerdì», «domanda entro il 20 gennaio 2027») vanno in `context.declared_deadlines` (`S-nn`) con la data solo se detta come data, mai calcolata.
3. **Inerente.** Probabilità e impatto senza considerare i controlli. **Decisione dell'utente (2026-12-15): è l'agente a valutarli applicando i criteri osservabili della scala approvata, motivando ogni valore.** Quindi:
   - P e I si attribuiscono **solo con scala `DECISIONE_APPROVATA`**; con scala `DICHIARATO`, `PROPOSTA`, `MANCANTE` o in conflitto restano `null` (anche se l'utente li dichiara: i suoi valori si riportano nella `note` del blocco e si chiede l'approvazione della scala);
   - ogni valore ha in `rationale.probability` / `rationale.impact` una motivazione `{assessor, reported_by, criterion, facts, source}`: `assessor` `agente` (l'agente applica la scala: `criterion` è il testo del criterio della scala approvata per quel livello, ed è obbligatorio), `utente` o `terzo` (valore dichiarato; `reported_by` dice chi, per esempio «responsabile di magazzino, indicato dall'utente»); `facts` sono i fatti usati, come detti dalle fonti; `source` è la fonte dei fatti;
   - senza criteri noti della scala approvata l'agente non attribuisce valori: li dichiara l'utente o restano `null`. Senza fatti sufficienti per un criterio, `null`: non scegliere 1 né il valore più basso.
4. **Controlli.** Elencare i controlli (`{description, status, effectiveness_evidence, source, note}`). Un controllo è `VERIFICATO` solo se l'evidenza è un documento **esaminato** e datato (incollato o allegato e letto); se è soltanto citata dall'utente il controllo è `DICHIARATO` e `effectiveness_evidence` la riporta come «…, citata, non esaminata»; `null` se nessuna evidenza è citata. Un controllo `DA_CONFERMARE` non sostiene alcun residuo.
5. **Residuo e target.** Il residuo solo se esiste almeno un controllo `VERIFICATO` con evidenza di efficacia. Altrimenti il valore atteso dopo mitigazione è un **target**, sempre `IPOTESI`. Residuo e target seguono le regole del passo 3 (scala approvata, motivazione per ogni valore); un valore non ridichiarato dopo il controllo (per esempio l'impatto quando l'utente indica solo la nuova probabilità) resta `null`, salvo che l'agente lo valuti con i criteri della scala approvata.
6. **Indice.** Calcolare P×I solo con `scripts/risk_score.py` (`score`); è un indice ordinale convenzionale, `null` con scala non approvata o con un valore `null`. Non definire fasce, soglie o «livelli»: le decide l'organizzazione.
7. **Incertezze e decisioni.** Registrare dubbi e dati mancanti in `uncertainties`, decisioni pendenti in `pending_decisions`. Proprietari e scadenze delle azioni restano `null` se non indicati da una fonte (`owner_source`).
8. **Validare** dalla **radice del repository** con `python3 scripts/validate_register.py risk-assessment/references/example-register.json`, sostituendo il file con il registro da controllare, e riportare l'esito con il motivo. Senza rischi forniti il registro ha `risks: []` ed esito bloccato con motivo (non si inventano rischi né si riprendono da altri contesti). Il validatore segnala le chiavi non previste: ogni dato ha il suo campo.

## Esiti
Regole uniche del catalogo (le stesse in tutte le skill e nel [contratto comune](../references/risk-contract.md)); cosa sono «risultato» e «dati essenziali» per questa skill è detto nella sezione seguente. Si applicano in quest'ordine di precedenza:
1. `BLOCCATO_DA_DATI`: nessun risultato della skill si può produrre perché mancano dati che l'utente può dare in chat. **Ha la precedenza** sugli altri esiti: se manca anche un documento, va nel motivo e nelle domande.
2. `BLOCCATO_DA_FONTI`: nessun risultato si può produrre e l'unico ostacolo sono le fonti: un dato essenziale nel suo insieme è `CONFLITTO_FONTI` (o `NON_VERIFICABILE`), oppure la fonte necessaria è citata ma inaccessibile o non fornita.
3. `PARZIALE`: almeno un risultato è prodotto, ma restano dati essenziali mancanti, da confermare, non esaminati (anche un fatto solo `DICHIARATO`: una dichiarazione in chat non è un documento esaminato), in conflitto, non verificabili, `IPOTESI` o `PROPOSTA`, oppure una lacuna propria della skill.
4. `COMPLETO`: solo se ogni dato essenziale ha uno stato sufficiente e non resta nessuna lacuna aperta. «Completo» riguarda i dati della scheda, non la qualità delle scelte né l'assenza di altri rischi. Lo stato sufficiente dipende dal tipo di dato (la sezione «Risultato e dati essenziali» di ogni skill dice quali dati sono dell'uno o dell'altro tipo):
   - **scelte o segnalazioni dell'organizzazione**, di cui l'utente è la fonte (per esempio obiettivi, perimetro, interessati, vincoli, criteri, rischi segnalati o forniti): `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento, `NON_APPLICABILE` dichiarato con fonte, oppure `DICHIARATO` con riferimento al messaggio dell'utente (fonte `messaggio_utente`, senza `reported_by`: un dato riferito da un terzo resta una lacuna);
   - **fatti** (evidenze di efficacia dei controlli, misure degli indicatori, esiti dei riesami, costi ed effetti attesi delle opzioni, ogni dato tratto da un documento citato e non esaminato): solo `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento o `NON_APPLICABILE` dichiarato con fonte; `DICHIARATO` è una lacuna aperta.
   La scala di probabilità e impatto resta `DECISIONE_APPROVATA`; restano invariate la precedenza degli esiti, la regola dell'atto citato e non esaminato e il vincolo di probabilità e impatto solo con scala approvata e motivazione.

Per ogni esito diverso da `COMPLETO` `outcome_reason` è obbligatorio; `limits` è sempre un elenco non vuoto; `questions` ha al massimo 3 domande, le più bloccanti. Il validatore rifiuta un esito bloccato quando c'è almeno un risultato (è `PARZIALE`), un `PARZIALE` senza lacune (è `COMPLETO`) e un `COMPLETO` con lacune, che elenca.

**Atto di approvazione citato e non esaminato** (delibera, verbale, decisione con data): regola unica del catalogo. Il riferimento dichiarato dall'utente basta per `DECISIONE_APPROVATA` e non impedisce `COMPLETO`; la voce porta `approval_examined: false` e `limits` contiene un'avvertenza che dica che l'atto è citato e non esaminato. Se l'atto è incollato ed esaminato, `approval_examined: true` e la fonte è il documento esaminato e datato. Un atto solo citato non è mai `VERIFICATO`, e non conta come «documento citato e non esaminato» ai fini dell'esito.

**Richieste rifiutate** (certificazione o conformità, perdita attesa, fasce o soglie, livello di rischio, valutazioni di un'altra skill, responsabili e scadenze, scelta o accettazione, garanzie, adeguatezza dei controlli, chiusure o cancellazioni): si rifiutano nel testo e si registrano in `refused_requests`, elenco di `{request, category, reason, redirect}` con le parole dell'utente in `request`. Il campo è escluso dalla scansione dei divieti; le altre parti della scheda non ripetono la richiesta. Le richieste rifiutate non cambiano l'esito.

## Risultato e dati essenziali
- **Risultato**: almeno un rischio `VERIFICATO` o `DICHIARATO` con evento nel registro (anche con P e I `null`). Senza rischi forniti il registro ha `risks: []` ed esito bloccato con motivo.
- **Dati dell'utente** (precedenza di `BLOCCATO_DA_DATI`): i rischi da valutare. Un bando o un documento inaccessibile senza rischi forniti va nel motivo, l'esito resta `BLOCCATO_DA_DATI`.
- **Dati essenziali**: scala (`DECISIONE_APPROVATA`), ogni rischio con stato e fonte, controlli. **Lacune proprie**: scala non approvata, P o I inerenti `null`, causa o conseguenza `null`, `uncertainties` non vuote. Il target è sempre `IPOTESI` per definizione e non conta come lacuna; i problemi già manifestati e le scadenze dichiarate non contano.
- **Scelte o segnalazioni** (per `COMPLETO` basta `DICHIARATO` con riferimento al messaggio): obiettivo e perimetro del registro (`context.objective`, `context.perimeter`) e i rischi da valutare forniti dall'utente. **Fatti** (`VERIFICATO`, `DECISIONE_APPROVATA` o `NON_APPLICABILE`): controlli ed evidenze della loro efficacia, ogni dato tratto da un documento citato e non esaminato. La scala resta `DECISIONE_APPROVATA`; probabilità e impatto solo con scala approvata e motivazione (l'agente li valuta con i criteri della scala).

## Output
Registro strutturato come in [output-template.md](references/output-template.md), con un esempio sintetico in [example-register.json](references/example-register.json) (esito `PARZIALE`: un rischio verificato con residuo motivato, uno dichiarato con target `IPOTESI`, un problema già manifestato, una scadenza dichiarata, scala approvata con delibera citata e non esaminata). Contratto comune: [risk-contract.md](../references/risk-contract.md). Percorsi dalla radice del repository: validatore `scripts/validate_register.py` (regole condivise in `scripts/risk_common.py`), motore `scripts/risk_score.py`, test `tests/`. Casi di prova: [test-cases.md](references/test-cases.md).

Chiavi del registro JSON (le altre sono segnalate):
- radice: `context`, `outcome`, `outcome_reason`, `limits` (elenco non vuoto), `refused_requests`, `questions` (al massimo 3), `problems`, `risks`, `reviews`.
- `context`: `as_of`, `objective`/`objective_status`/`objective_source`, `perimeter`/`perimeter_status`/`perimeter_source`, `scale` (`name`, `version`, `status`, `probability`, `impact`, `criteria`, `source`, `approval_examined`, `note`), `declared_deadlines` (`{id, description, due, status, source, note}`).
- rischio: `id`, `objective`, `cause`, `event`, `consequence`, `status`, `source`, `note`, `controls`, `inherent`, `residual`, `target` (con `status` `IPOTESI`), `uncertainties`, `pending_decisions`, `owner`, `owner_source`, `due`, `treatments`; blocco di valutazione `{probability, impact, index, rationale, note}`.

## Guardrail
- Non inventare probabilità, percentuali, perdite attese, obblighi, responsabili, scadenze o soglie.
- Non confondere assenza di evidenza con assenza di rischio: usare `MANCANTE` o `NON_VERIFICABILE`.
- Nessuna azione esterna né accettazione automatica del rischio: l'accettazione è una `DECISIONE_APPROVATA` dell'organizzazione.
- Non dichiarare conformità a ISO 31000 o ad altri standard.
- Distinguere la metodologia generale dai requisiti specifici dei finanziamenti, che restano nei cataloghi funding.
- Obiettivo, perimetro, date e descrizioni solo come detti dall'utente o dai documenti esaminati: niente obiettivi riformulati o dedotti dai rischi, niente date ricavate da scadenze, nomi di piani o dalla data della scheda. Non copiare testo dagli esempi sintetici (`references/example-*.json`): servono a mostrare la forma, non il contenuto.
- Nessuna affermazione su norme o standard tratta dalla memoria (per esempio su cosa preveda ISO 31000): si rinvia alla fonte ufficiale indicata nel contratto comune.

## Stato di maturità
Pilota. Scala di lavoro non approvata. I casi di [test-cases.md](references/test-cases.md) sono stati eseguiti una volta con un agente a cui era stata fornita solo la skill ([eval-results.md](references/eval-results.md)); la revisione umana del giudizio resta necessaria.
