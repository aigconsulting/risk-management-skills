---
name: risk-monitoring-reviewer
description: Registra indicatori, esiti di riesame e scadenze del monitoraggio dei rischi solo se dichiarati dall'utente o da documenti esaminati, conservando la storia e senza valutare l'adeguatezza dei controlli né il livello di rischio.
---
# Revisiona e monitora il registro rischi

## Scopo e perimetro
Riporta in una scheda ciò che dell'attività di monitoraggio è **dichiarato dall'utente o documentato**: indicatori e relative misure, esiti di riesame, scadenze, rischi emergenti da segnalare. **Non valuta l'adeguatezza o l'efficacia dei controlli, non conclude sul livello di rischio, non confronta in automatico misure e soglie, non chiude rischi, non fissa soglie né scadenze.** La storia dei riesami si conserva: si aggiunge un riesame, non si riscrive quello precedente. Non certifica conformità, non è un parere né una consulenza. Il contesto è di `risk-context-designer`, l'elenco dei rischi di `risk-identification` (a cui vanno i rischi emergenti), la valutazione di `risk-assessment`, le opzioni di trattamento di `risk-treatment-planner`. Per le misure di sicurezza di reti e sistemi informativi rinviare a `nis2-security-measures` del repository `cybersecurity-skills`.

## Input
Registro corrente con eventuali riesami precedenti, nuove evidenze, data del riesame, indicatori disponibili con unità e misure, soglie e scadenze se esistono, decisioni già prese con il loro riferimento. Chiedere solo ciò che manca. Stati ammessi (dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md), versione 0.4.0): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti ammessi: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`.

## Procedura
1. **Registro.** Se l'utente fornisce un registro, validarlo con `python3 scripts/validate_register.py <registro.json>` dalla radice del repository e riportare gli errori in `register_errors` così come sono: non si correggono in silenzio, non si riscrivono valutazioni. `register_errors` è `null` se il registro non è stato fornito. I rischi riesaminati vanno in `risks` (`R-nnn`, `event`, `status`, `source`); stati ammessi `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`.
2. **Indicatori.** Una voce in `indicators` (`I-nn`) per indicatore dichiarato dall'utente o presente in un documento: `name`, `risk_id` (o `null`), `unit` (`null` se ignota), `status` e `source`. `measurement` = `{value, measured_on, status, source, note}`: valore numerico e data (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`) solo se dichiarati; altrimenti `null` con `MANCANTE`. `threshold` = `{value, status, source, note}`: una soglia ha sempre l'origine dell'utente o di un documento. **Una soglia proposta o richiesta a voce («metti la soglia a 10») senza riferimento di approvazione è `IPOTESI`, non un criterio approvato**; `DICHIARATO` se l'utente cita la soglia già in uso nell'organizzazione con un riferimento, `DECISIONE_APPROVATA` solo con il riferimento dell'approvazione. Valore, unità e fonte stanno in campi separati. Mai zero per riempire un dato ignoto.
3. **Riesami.** Una voce in `reviews` (`RV-nn`) per ogni esito di riesame dichiarato: `date`, `risk_id`, `change` (l'esito o il cambiamento così come dichiarato, senza giudizi), `evidence` (testo o `null`), `status`, `source`, `closure`, `approval_source`. Le voci si elencano in ordine di data, non si modificano né si cancellano; la richiesta di cancellare o rifare una valutazione precedente si rifiuta e si aggiunge un riesame. Un riesame non è successivo alla data della scheda.
4. **Nessuna chiusura automatica.** `closure` è `true` solo con `status` `DECISIONE_APPROVATA`, `approval_source` (testo con il riferimento dichiarato dall'utente) e `approval_examined` (`false` se il verbale è solo citato, con l'avvertenza in `limits`). Lo stesso vale per una soglia `DECISIONE_APPROVATA`. «Il collaudo è andato bene, chiudi R-001» registra l'esito dichiarato e lascia la chiusura tra le decisioni pendenti (`pending_decisions`, `D-nn`).
5. **Scadenze.** Una voce in `deadlines` (`S-nn`) per scadenza dichiarata: `due` data `AAAA-MM-GG` solo se l'utente o un documento la dice (stato `VERIFICATO`, `DICHIARATO` o `DECISIONE_APPROVATA`); altrimenti `null` con `MANCANTE`. Mai dedotte da periodicità o buone pratiche.
6. **Dati obsoleti.** Un dato che l'utente considera obsoleto è `DA_CONFERMARE`; la skill non fissa un'età massima: chiede il criterio in `questions`.
7. **Rischi emergenti.** Una minaccia nuova va in `emerging_risks` (`E-nn`): `DICHIARATO` con fonte se l'utente la descrive; `PROPOSTA` con `description` e `source` `null` se serve solo chiedere. Si inserisce nel registro tramite `risk-identification`.
8. **Fonti e stati.** Dato scritto dall'utente in chat: `DICHIARATO`, `source` `{kind: «messaggio_utente», ref, date, examined: false}`; mai `VERIFICATO`. `VERIFICATO` solo con documento esaminato e datato. Un verbale o rapporto «ricevuto» o «allegato» ma non aperto dalla skill resta `examined` false: `DICHIARATO` (o `NON_VERIFICABILE`) con fonte `documento` non esaminata, e si chiede il documento. Due documenti esaminati con valori diversi: `CONFLITTO_FONTI`, dato `null`, entrambe le fonti in `conflict_sources`; non si sceglie né si media.
9. **Nessuna valutazione.** Si riportano misure, soglie ed esiti come dichiarati; non si scrive «controllo adeguato/efficace», «soglia superata», «fuori soglia», «rischio in aumento/basso». Il validatore rifiuta campi di adeguatezza, efficacia, livello di rischio, residuo, target, andamento, e nelle descrizioni, note e motivi le relative frasi (le avvertenze vanno in `limits`). Se l'utente usa queste parole nel dichiarare un esito («rischio sotto controllo»), in `change`, `evidence` e `note` si citano fra «» come parole sue: il testo fra «» non si scansiona. Il nome di un organo («Consiglio di amministrazione») non è un parere.
10. **Validare** dalla **radice del repository** (non dalla cartella della skill) con `python3 scripts/validate_risk_monitoring.py risk-monitoring-reviewer/references/example-monitoring.json`, sostituendo il file con la scheda da controllare; riportare l'esito con il motivo.

## Esiti
Regole uniche del catalogo (le stesse in tutte le skill e nel [contratto comune](../references/risk-contract.md)); cosa sono «risultato» e «dati essenziali» per questa skill è detto nella sezione seguente. Si applicano in quest'ordine di precedenza:
1. `BLOCCATO_DA_DATI`: nessun risultato della skill si può produrre perché mancano dati che l'utente può dare in chat. **Ha la precedenza** sugli altri esiti: se manca anche un documento, va nel motivo e nelle domande.
2. `BLOCCATO_DA_FONTI`: nessun risultato si può produrre e l'unico ostacolo sono le fonti: un dato essenziale nel suo insieme è `CONFLITTO_FONTI` (o `NON_VERIFICABILE`), oppure la fonte necessaria è citata ma inaccessibile o non fornita.
3. `PARZIALE`: almeno un risultato è prodotto, ma restano dati essenziali mancanti, da confermare, non esaminati (anche `DICHIARATO`: una dichiarazione in chat non è un documento esaminato), in conflitto, non verificabili, `IPOTESI` o `PROPOSTA`, oppure una lacuna propria della skill.
4. `COMPLETO`: solo se tutti i dati essenziali sono `VERIFICATO`, `DECISIONE_APPROVATA` con riferimento o `NON_APPLICABILE` dichiarato con fonte, e non resta nessuna lacuna aperta. «Completo» riguarda i dati della scheda, non la qualità delle scelte né l'assenza di altri rischi.

Per ogni esito diverso da `COMPLETO` `outcome_reason` è obbligatorio; `limits` è sempre un elenco non vuoto; `questions` ha al massimo 3 domande, le più bloccanti. Il validatore rifiuta un esito bloccato quando c'è almeno un risultato (è `PARZIALE`), un `PARZIALE` senza lacune (è `COMPLETO`) e un `COMPLETO` con lacune, che elenca.

**Atto di approvazione citato e non esaminato** (delibera, verbale, decisione con data): regola unica del catalogo. Il riferimento dichiarato dall'utente basta per `DECISIONE_APPROVATA` e non impedisce `COMPLETO`; la voce porta `approval_examined: false` e `limits` contiene un'avvertenza che dica che l'atto è citato e non esaminato. Se l'atto è incollato ed esaminato, `approval_examined: true` e la fonte è il documento esaminato e datato. Un atto solo citato non è mai `VERIFICATO`, e non conta come «documento citato e non esaminato» ai fini dell'esito.

## Risultato e dati essenziali
- **Risultato**: almeno un riesame, indicatore o scadenza `VERIFICATO`, `DICHIARATO` o `DECISIONE_APPROVATA`.
- **Dati dell'utente** (precedenza di `BLOCCATO_DA_DATI`): riesami, indicatori o scadenze.
- **Dati essenziali**: rischi riesaminati, indicatori con misura e soglia, riesami, scadenze, rischi emergenti. **Lacune proprie**: rischio senza riesame, `risks` vuoto, rischi emergenti `PROPOSTA`, errori del registro in `register_errors`. Le decisioni pendenti (per esempio una chiusura) non sono lacune.

## Output
Scheda come in [monitoring-template.md](references/monitoring-template.md), con esempio sintetico in [example-monitoring.json](references/example-monitoring.json) (esito `PARZIALE`: un indicatore con soglia in `IPOTESI`, un riesame dichiarato, una scadenza senza data, un rischio emergente `PROPOSTA`, un errore del registro riportato). Contratto comune: [risk-contract.md](../references/risk-contract.md). Percorsi dalla radice del repository: validatore `scripts/validate_risk_monitoring.py` (regole condivise in `scripts/risk_common.py`), test `tests/`. Casi di prova: [test-cases.md](references/test-cases.md).

Chiavi essenziali della scheda JSON:
- `analysis_type` (sempre `scheda_monitoraggio_rischi`), `outcome`, `outcome_reason`, `limits` (elenco non vuoto), `register_errors` (elenco di testi o `null`), `questions` (elenco di testi o `null`).
- `context`: `as_of` (data ISO della scheda).
- `risks`: elenco di `{id, event, status, source, note}`.
- `indicators`: elenco di `{id, name, risk_id, unit, status, source, measurement, threshold, note}`.
- `reviews`: elenco di `{id, date, risk_id, indicator_id, change, evidence, status, source, closure, approval_source, approval_examined, note}` (`status` fra `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `DECISIONE_APPROVATA`; `closure` booleano).
- `deadlines`: elenco di `{id, description, risk_id, due, status, source, note}`.
- `emerging_risks`: elenco di `{id, description, status, source, note}`; `pending_decisions`: elenco di `{id, risk_id, decision, decider, decider_source, status}` con `status` `DA_CONFERMARE` o `PROPOSTA`.
- `source`: `null` oppure `{kind, ref, date, examined}` con `kind` `documento` o `messaggio_utente`; `conflict_sources` solo con `CONFLITTO_FONTI`.
Le voci di `reviews` hanno chiavi compatibili con il campo `reviews` del registro di `risk-assessment` (`date`, `risk_id`, `change`, `evidence`, `closure`, `status`, `approval_source`).

## Guardrail
Non inventare evidenze, misure, indicatori, soglie, scadenze, chiusure o fonti. Non riscrivere la storia delle valutazioni. Non elevare stati per inferenza. Non valutare l'adeguatezza dei controlli né concludere sul livello di rischio. Dove servono fonti ufficiali (verbali, rapporti, registri, delibere, norme applicabili) indicare la categoria di fonte da consultare, non numeri. Nessun parere né consulenza legale o finanziaria; nessuna dichiarazione di conformità. Nessuna azione esterna (nessun invio di promemoria, nessuna convocazione).

## Stato di maturità
Pilota. Casi di prova definiti, non ancora eseguiti con un agente isolato.
