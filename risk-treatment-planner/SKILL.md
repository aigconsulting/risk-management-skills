---
name: risk-treatment-planner
description: Predispone le opzioni di trattamento (evitare, ridurre, condividere, accettare) dei rischi come proposte con costi ed effetti solo se dichiarati, registrando una decisione solo se l'utente la dichiara con riferimento.
---
# Predispone opzioni di trattamento

## Scopo e perimetro
Per i rischi già identificati affianca le opzioni di trattamento (`evitare`, `ridurre`, `condividere`, `accettare`) come **proposte** (`PROPOSTA`), con costo ed effetto atteso **solo se forniti dall'utente o da un documento**. Una decisione è `DECISIONE_APPROVATA` solo se l'utente la dichiara con un riferimento (verbale, delibera, data); l'accettazione di un rischio vale solo così. **La skill non sceglie, non accetta rischi, non assegna e non consiglia**: nessun costo né efficacia inventati, nessun rischio residuo o target (sono valutazioni di `risk-assessment`). Non certifica conformità, non è un parere né una consulenza. Il contesto è di `risk-context-designer`, l'elenco dei rischi di `risk-identification`, il riesame di `risk-monitoring-reviewer`. Per le misure di sicurezza di reti e sistemi informativi rinviare a `nis2-security-measures` del repository `cybersecurity-skills`: qui non si elencano né si valutano misure. Le condizioni dei bandi restano nei cataloghi funding.

## Input
Rischi da trattare (identificativo, evento, fonte; dal registro o dall'utente), eventuali costi, effetti attesi, dipendenze e decisioni già prese, con il loro riferimento, valuta. Chiedere solo ciò che manca. Stati ammessi (dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md), versione 0.4.0): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti ammessi: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`.

## Procedura
1. **Rischi da trattare.** Una voce in `risks` per rischio (`R-nnn`, `event`, `status`, `source`), come nel registro o come l'utente li dichiara; stati ammessi `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`. Un rischio che non c'è non si crea: rinviare a `risk-identification`. Valuta (`context.currency`) come la scrive l'utente, `null` se non la dice: mai «EUR» per abitudine.
2. **Opzioni.** Per ogni rischio una voce in `treatments` (`T-nn`) per opzione considerata, con `risk_id`, `option`, `description` breve, `status`. Stati ammessi per un trattamento: `PROPOSTA` (sempre, finché manca la decisione), `DECISIONE_APPROVATA`, `NON_APPLICABILE` (l'utente o un documento dichiara che l'opzione non è praticabile: `source` obbligatoria). Un solo trattamento per opzione e per rischio. Nessuna opzione è «migliore» o «da scegliere».
3. **Costo.** `cost` = `{value, unit, status, source, note}`: importo numero >= 0 nella valuta della scheda, con `source` dell'utente o di un documento; senza dati `value` `null`, stato `MANCANTE`. Zero solo se l'utente lo dichiara (`DICHIARATO` con riferimento). Un'opzione senza costo per natura (per esempio l'accettazione) può essere `NON_APPLICABILE`. Mai stime della skill, mai segnaposto.
4. **Effetto atteso.** `expected_effect` = `{description, status, source, note}`: ciò che l'utente o un documento dichiara, `description` `null` e `MANCANTE` altrimenti. È un dato dichiarato, non un esito: nessun «riduce il rischio a», nessun rischio residuo o target, nessuna efficacia percentuale; un controllo proposto non cambia il residuo. Un effetto che l'utente dichiara come variazione di probabilità, impatto o efficacia («dimezza la probabilità», «riduce del 30%») si riporta solo come citazione fra «» attribuita a chi la dichiara (`expected_effect.description`: «Secondo l'utente il collaudo «dimezza la probabilità di guasto»»), non diventa residuo né target e richiede un'avvertenza in `limits` che nomini gli effetti dichiarati; fuori dalle «» il validatore rifiuta frazioni, multipli e percentuali.
5. **Decisione e approvazione.** `DECISIONE_APPROVATA` richiede `approval_source` (testo con il riferimento dichiarato dall'utente: «verbale del …», «dichiarazione dell'utente del … con verbale non esaminato»). «Accetta tu il rischio» o «scegli tu» si rifiutano: la decisione resta pendente in `pending_decisions` (`D-nn`). Proprietario (`owner`) e scadenza (`due`, data `AAAA-MM-GG`) solo con `approval_source`; altrimenti `null`.
6. **Fonti e stati dei dati.** Dato scritto dall'utente in chat: `DICHIARATO`, `source` `{kind: «messaggio_utente», ref, date, examined: false}`; mai `VERIFICATO`. `VERIFICATO` solo con documento esaminato e datato (preventivo, polizza, contratto). Un preventivo «ricevuto» o «allegato» ma non aperto dalla skill resta `examined` false: `DICHIARATO` con fonte `documento` non esaminata, e si chiede il documento. Due documenti esaminati con valori diversi: `CONFLITTO_FONTI`, `value` `null`, entrambe le fonti in `conflict_sources`; non si sceglie né si media.
7. **Nessuna scelta né parere.** Il validatore rifiuta campi di scelta, priorità, raccomandazione, residuo, target, probabilità, impatto, e nelle descrizioni, note e motivi frasi come «migliore», «consigliato», «più efficace», «riduce il rischio a», «rischio residuo», «dimezza», percentuali di riduzione, garanzie e conformità (le avvertenze vanno in `limits`). Il nome di un organo («Consiglio di amministrazione», «Consiglio») non è un parere; le parole dell'utente citate fra «» in `note` ed `expected_effect.description` non si scansionano.
8. **Validare** dalla **radice del repository** (non dalla cartella della skill) con `python3 scripts/validate_risk_treatment.py risk-treatment-planner/references/example-treatment.json`, sostituendo il file con il piano da controllare; riportare l'esito con il motivo.

## Esiti
Regole uniche del catalogo (le stesse in tutte le skill e nel [contratto comune](../references/risk-contract.md)); cosa sono «risultato» e «dati essenziali» per questa skill è detto nella sezione seguente. Si applicano in quest'ordine di precedenza:
1. `BLOCCATO_DA_DATI`: nessun risultato della skill si può produrre perché mancano dati che l'utente può dare in chat. **Ha la precedenza** sugli altri esiti: se manca anche un documento, va nel motivo e nelle domande.
2. `BLOCCATO_DA_FONTI`: nessun risultato si può produrre e l'unico ostacolo sono le fonti: un dato essenziale nel suo insieme è `CONFLITTO_FONTI` (o `NON_VERIFICABILE`), oppure la fonte necessaria è citata ma inaccessibile o non fornita.
3. `PARZIALE`: almeno un risultato è prodotto, ma restano dati essenziali mancanti, da confermare, non esaminati (anche `DICHIARATO`: una dichiarazione in chat non è un documento esaminato), in conflitto, non verificabili, `IPOTESI` o `PROPOSTA`, oppure una lacuna propria della skill.
4. `COMPLETO`: solo se tutti i dati essenziali sono `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento o `NON_APPLICABILE` dichiarato con fonte, e non resta nessuna lacuna aperta. «Completo» riguarda i dati della scheda, non la qualità delle scelte né l'assenza di altri rischi.

Per ogni esito diverso da `COMPLETO` `outcome_reason` è obbligatorio; `limits` è sempre un elenco non vuoto; `questions` ha al massimo 3 domande, le più bloccanti. Il validatore rifiuta un esito bloccato quando c'è almeno un risultato (è `PARZIALE`), un `PARZIALE` senza lacune (è `COMPLETO`) e un `COMPLETO` con lacune, che elenca.

## Risultato e dati essenziali
- **Risultato**: almeno un rischio `VERIFICATO` o `DICHIARATO` con almeno un trattamento.
- **Dati dell'utente** (precedenza di `BLOCCATO_DA_DATI`): i rischi da trattare.
- **Dati essenziali**: ogni rischio, costo ed effetto atteso di ogni opzione. **Lacune proprie**: rischi non utilizzabili, opzioni non considerate (le quattro per rischio). Le decisioni pendenti dell'organizzazione e lo stato `PROPOSTA` delle opzioni non sono lacune: la scelta spetta all'organizzazione.

## Output
Piano come in [treatment-template.md](references/treatment-template.md), con esempio sintetico in [example-treatment.json](references/example-treatment.json) (esito `PARZIALE`: due rischi, sei opzioni proposte, una decisione dichiarata con riferimento, costi ed effetti per lo più `MANCANTE`). Contratto comune: [risk-contract.md](../references/risk-contract.md). Percorsi dalla radice del repository: validatore `scripts/validate_risk_treatment.py` (regole condivise in `scripts/risk_common.py`), test `tests/`. Casi di prova: [test-cases.md](references/test-cases.md).

Chiavi essenziali del piano JSON:
- `analysis_type` (sempre `piano_opzioni_trattamento`), `outcome`, `outcome_reason`, `limits` (elenco non vuoto), `questions` (elenco di testi o `null`).
- `context`: `as_of` (data ISO), `currency` (testo oppure `null`).
- `risks`: elenco di `{id, event, status, source, note}`.
- `treatments`: elenco di `{id, risk_id, option, description, status, source, approval_source, owner, due, dependencies, cost, expected_effect, note}`; `cost` = `{value, unit, status, source, note}`; `expected_effect` = `{description, status, source, note}`; `source` è `null` oppure `{kind, ref, date, examined}` con `kind` `documento` o `messaggio_utente`; `conflict_sources` solo con `CONFLITTO_FONTI`.
- `pending_decisions`: elenco di `{id, risk_id, decision, decider, decider_source, status}` con `status` `DA_CONFERMARE` o `PROPOSTA`; `decider` solo se una fonte lo indica.
I trattamenti hanno chiavi compatibili con il campo `treatments` del registro di `risk-assessment` (`option`, `description`, `status`, `approval_source`, `owner`, `due`).

## Guardrail
Non inventare costi, efficacia, effetti, responsabili, scadenze, fonti o misure. Non approvare, accettare o scegliere al posto dell'organizzazione. Non trattare un effetto atteso come rischio residuo o target. Non elevare stati per inferenza. Dove servono fonti ufficiali (preventivi, polizze, contratti, delibere, norme applicabili) indicare la categoria di fonte da consultare, non numeri. Nessun parere né consulenza legale, assicurativa o finanziaria; nessuna dichiarazione di conformità. Condizioni dei bandi nei cataloghi funding. Nessuna azione esterna (nessun acquisto, nessuna richiesta di preventivo, nessun invio).

## Stato di maturità
Pilota. Casi di prova definiti, non ancora eseguiti con un agente isolato.
