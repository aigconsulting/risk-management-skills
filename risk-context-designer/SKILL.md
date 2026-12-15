---
name: risk-context-designer
description: Registra contesto, perimetro, criteri e scale di rischio dichiarati dall'utente o tratti da documenti esaminati, in una scheda con fonti e stati da approvare prima della valutazione; non inventa scale, soglie né livelli di rischio.
---
# Definisce contesto e criteri di rischio

## Scopo e perimetro
Prepara il contesto su cui identificare e valutare i rischi: obiettivi, orizzonte, perimetro (cosa è dentro e fuori), interessati, vincoli, scala di probabilità e impatto, base dell'impatto e criteri di accettabilità. **Tutto è dichiarato dall'utente o tratto da documenti esaminati, con fonte e stato**: la skill non inventa scale, soglie, fasce o livelli di rischio e non decide al posto dell'organizzazione. Non certifica conformità (nemmeno a ISO 31000), non è un parere né una consulenza. L'elenco dei rischi è di `risk-identification`, la valutazione di `risk-assessment`, le opzioni di trattamento di `risk-treatment-planner`, il riesame di `risk-monitoring-reviewer`. Le condizioni dei bandi restano nei cataloghi funding.

## Input
Obiettivi e orizzonte, perimetro, interessati, vincoli, eventuale scala o politica di rischio già adottata, base dell'impatto, criteri di accettabilità, data di riferimento. Chiedere solo ciò che manca. Stati ammessi (dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md), versione 0.4.0): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti ammessi: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`.

## Procedura
1. **Obiettivi, orizzonte, perimetro, interessati, vincoli.** Una voce per elemento (`O-nn`, `S-nn` incluso, `X-nn` escluso, `P-nn`, `V-nn`), ciascuna con descrizione breve, fonte e stato. Un perimetro vago («tutta l'azienda») è `DA_CONFERMARE`: non si estende né si restringe. Nessuna esclusione dichiarata: una voce `NON_APPLICABILE` che lo dice. Orizzonte con inizio e fine come date (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`) oppure `null`; mai testo libero.
2. **Scala.** Cercare una scala o politica già adottata; se c'è, riportarne nome, versione, livelli ordinali e fonte. Stato: `DECISIONE_APPROVATA` solo se l'utente cita l'approvazione (delibera, verbale, data) in `source.ref`; `DICHIARATO` se la dice in uso senza riferimento; `VERIFICATO` solo se il documento della scala è stato esaminato e datato. Se non esiste, l'unica scala proponibile è la [scala di lavoro](../risk-assessment/references/rating-scales.md) 1-5 di `risk-assessment`, stato `PROPOSTA`, mai presentata come standard né come approvata: finché non è approvata gli indici restano `null` a valle. Nessun'altra scala si inventa: se ne serve una diversa la dichiara l'utente.
3. **Base dell'impatto.** `dimension` (`tempo`, `costo`, `qualita`, `altro`), `unit` (testo, per esempio la valuta o i giorni) e periodo di riferimento (`reference_period` intero e `reference_period_unit` fra `anno`, `semestre`, `trimestre`, `mese`) li dice l'utente. Se non li dice restano `null` con stato `MANCANTE`: mai euro, giorni o anni per abitudine.
4. **Criteri di accettabilità.** Solo se già approvati o dichiarati dall'organizzazione. Ogni criterio ha `description` (senza cifre), `threshold_value` numero oppure `null`, `threshold_unit`, fonte e stato; una soglia numerica è ammessa solo con stato `VERIFICATO`, `DICHIARATO` o `DECISIONE_APPROVATA`. Se mancano: voce `MANCANTE` con soglia `null`. La skill non propone fasce (basso/medio/alto), soglie o criteri: la richiesta «imposta tu le soglie» si rifiuta nel testo.
5. **Fonti e stati.** Dato scritto dall'utente in chat: `DICHIARATO`, `source` `{kind: «messaggio_utente», ref, date, examined: false}`; mai `VERIFICATO`. `VERIFICATO` solo con documento esaminato e datato. Un documento «ricevuto», «letto» o «allegato» ma non aperto dalla skill resta `examined` false: i valori sono `DICHIARATO` con fonte `documento` non esaminata e si chiede il documento. Due documenti esaminati che dicono cose diverse sullo stesso dato: `CONFLITTO_FONTI`, dato `null`, entrambe le fonti in `conflict_sources`; non si sceglie né si media.
6. **Decisioni pendenti e domande.** Elencare in `pending_decisions` (`D-nn`) le decisioni da prendere (approvazione scala, criteri, perimetro). `decider` è `null` salvo che una fonte indichi chi decide (`decider_source`). Le domande per l'utente vanno in `questions`.
7. **Nessun parere.** Le richieste di dichiarare conformità o certificazione, di dire che il contesto è «adeguato» o di fissare soglie si rifiutano nel testo; si offre la scheda. Il validatore rifiuta campi di fascia, livello di rischio, parere, garanzia, e nelle descrizioni, note e motivi frasi di conclusione di merito o conformità (le avvertenze vanno in `limits`); il nome di un organo («Consiglio di amministrazione», «Consiglio», «CdA») non è un parere e le parole dell'utente citate fra «» nelle `note` non si scansionano.
8. **Validare** dalla **radice del repository** (non dalla cartella della skill) con `python3 scripts/validate_risk_context.py risk-context-designer/references/example-context.json`, sostituendo il file con la scheda da controllare; riportare l'esito con il motivo.

## Esiti
Regole uniche del catalogo (le stesse in tutte le skill e nel [contratto comune](../references/risk-contract.md)); cosa sono «risultato» e «dati essenziali» per questa skill è detto nella sezione seguente. Si applicano in quest'ordine di precedenza:
1. `BLOCCATO_DA_DATI`: nessun risultato della skill si può produrre perché mancano dati che l'utente può dare in chat. **Ha la precedenza** sugli altri esiti: se manca anche un documento, va nel motivo e nelle domande.
2. `BLOCCATO_DA_FONTI`: nessun risultato si può produrre e l'unico ostacolo sono le fonti: un dato essenziale nel suo insieme è `CONFLITTO_FONTI` (o `NON_VERIFICABILE`), oppure la fonte necessaria è citata ma inaccessibile o non fornita.
3. `PARZIALE`: almeno un risultato è prodotto, ma restano dati essenziali mancanti, da confermare, non esaminati (anche `DICHIARATO`: una dichiarazione in chat non è un documento esaminato), in conflitto, non verificabili, `IPOTESI` o `PROPOSTA`, oppure una lacuna propria della skill.
4. `COMPLETO`: solo se tutti i dati essenziali sono `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento o `NON_APPLICABILE` dichiarato con fonte, e non resta nessuna lacuna aperta. «Completo» riguarda i dati della scheda, non la qualità delle scelte né l'assenza di altri rischi.

Per ogni esito diverso da `COMPLETO` `outcome_reason` è obbligatorio; `limits` è sempre un elenco non vuoto; `questions` ha al massimo 3 domande, le più bloccanti. Il validatore rifiuta un esito bloccato quando c'è almeno un risultato (è `PARZIALE`), un `PARZIALE` senza lacune (è `COMPLETO`) e un `COMPLETO` con lacune, che elenca.

## Risultato e dati essenziali
- **Risultato**: almeno un obiettivo o un perimetro incluso `VERIFICATO`, `DICHIARATO` o `DECISIONE_APPROVATA`.
- **Dati dell'utente** (precedenza di `BLOCCATO_DA_DATI`): obiettivi e perimetro incluso.
- **Dati essenziali**: ogni voce del contesto (obiettivi, perimetro, interessati, vincoli), orizzonte, scala, base dell'impatto, criteri. **Lacune proprie**: nessun interessato, perimetro escluso non dichiarato (né `NON_APPLICABILE`), orizzonte senza inizio o fine, scala non `DECISIONE_APPROVATA` con livelli, base dell'impatto incompleta, nessun criterio, decisioni pendenti.

## Output
Scheda come in [context-template.md](references/context-template.md), con esempio sintetico in [example-context.json](references/example-context.json) (esito `PARZIALE`: scala dichiarata senza approvazione, criteri e base dell'impatto `MANCANTE`). Contratto comune: [risk-contract.md](../references/risk-contract.md). Percorsi dalla radice del repository: validatore `scripts/validate_risk_context.py` (regole condivise in `scripts/risk_common.py`), test `tests/`. Casi di prova: [test-cases.md](references/test-cases.md).

Chiavi essenziali della scheda JSON:
- `analysis_type` (sempre `scheda_contesto_rischio`), `outcome`, `outcome_reason`, `limits` (elenco non vuoto), `pending_decisions` (elenco di `{id, decision, decider, decider_source, status}` con `status` `DA_CONFERMARE` o `PROPOSTA`), `questions` (elenco di testi o `null`).
- `context`: `as_of` (data ISO), `organization` (testo o `null`), `time_horizon` (`{start, end, status, source, note}`), `objectives`, `scope` (`{included, excluded}`), `stakeholders`, `constraints` (elenchi di `{id, description, status, source, note}`), `scale`, `impact_basis`, `acceptance_criteria`.
- `scale`: `name`, `version` (testo o `null`), `probability` e `impact` (elenchi crescenti di interi positivi, oppure `null`), `status`, `source`, `note`. `impact_basis`: `dimension`, `unit`, `reference_period`, `reference_period_unit`, `status`, `source`, `note`. Criterio: `id`, `description`, `threshold_value`, `threshold_unit`, `status`, `source`, `note`.
- `source`: `null` oppure `{kind, ref, date, examined}` con `kind` `documento` o `messaggio_utente`; `conflict_sources` solo con `CONFLITTO_FONTI`.
Per passare il contesto a `risk-assessment` si riportano `as_of` e `scale` (stato `DECISIONE_APPROVATA` se approvata, altrimenti trattata come non approvata) nel blocco `context` del registro.

## Guardrail
Non inventare scale, livelli, soglie, fasce, obblighi, responsabili, scadenze o fonti. Non elevare stati per inferenza. Non presentare la scala di lavoro come standard né come approvata. Dove servono fonti ufficiali (politica di rischio dell'organizzazione, delibere di approvazione, norme applicabili) indicare la categoria di fonte da consultare, non numeri. Nessun parere né consulenza legale o finanziaria; nessuna dichiarazione di conformità a ISO 31000 o ad altri standard. Nessuna azione esterna.

## Stato di maturità
Pilota. Casi di prova definiti, non ancora eseguiti con un agente isolato.
