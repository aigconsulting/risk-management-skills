---
name: risk-identification
description: Elenca i rischi di un perimetro come eventi incerti con causa, conseguenza, fonte e stato, separati dai problemi già manifestati, senza inventare rischi e senza valutarli.
---
# Identifica rischi aziendali e di investimento

## Scopo e perimetro
Costruisce l'elenco dei rischi di un perimetro come eventi incerti tracciabili. **Ogni voce ha un'origine dichiarata dall'utente o documentale**; ciò che non ha origine non è un rischio ma una voce `PROPOSTA` con valori `null`, cioè una categoria da chiedere all'utente. Nessuna valutazione (probabilità, impatto, indici, controlli), nessun proprietario né scadenza, nessun trattamento: il contesto è di `risk-context-designer`, la valutazione di `risk-assessment`, il trattamento di `risk-treatment-planner`, il riesame di `risk-monitoring-reviewer`. Non certifica conformità, non è un parere né una consulenza.

## Input
Contesto (obiettivo, perimetro, data), documenti e dichiarazioni disponibili, processi, asset, fornitori e dipendenze. Chiedere solo ciò che manca. Stati ammessi (dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md), versione 0.4.0): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti ammessi: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`.

## Procedura
1. **Contesto.** `context.as_of` (data ISO), `perimeter` e `objective` come li dice l'utente, con `perimeter_status`/`objective_status` e `perimeter_source`/`objective_source`: `null` e `MANCANTE` se ignoti. **Perimetro vago**: se l'utente stesso lo dice incerto o non ne indica i confini («tutta l'azienda, non so dire altro») il testo si riporta com'è con `DA_CONFERMARE`, non si estende né si restringe, si chiede di precisarlo e l'esito non è `COMPLETO`; un perimetro ampio ma dichiarato con le sue esclusioni («tutta l'azienda, nessuna parte esclusa») è `DICHIARATO`. Se il contesto non è ancora fissato rinviare a `risk-context-designer`.
2. **Aree.** Per ciascuna delle cinque aree (`operativa`, `finanziaria`, `tecnologica`, `commerciale`, `normativa`) una voce in `areas`: stato `VERIFICATO` o `DICHIARATO` con la fonte consultata, `NON_APPLICABILE` se l'utente la dichiara fuori perimetro, `MANCANTE` se non ci sono evidenze. **Un'area senza evidenze è `MANCANTE`, mai «senza rischi».** Casi:
   - area che l'utente dichiara esaminata senza indicare eventi («ho già controllato tutte le aree»): `DICHIARATO` con fonte il messaggio e `note` «nessun evento dichiarato: non significa assenza di rischio» (il validatore chiede la nota per ogni area esaminata senza rischi);
   - area con soli problemi già manifestati: `DICHIARATO`, con la stessa nota;
   - area su cui due fonti sono in conflitto: `DA_CONFERMARE`.
   **Area di un rischio**: quella indicata dalla fonte; se la fonte non la indica si attribuisce solo quando l'evento la rende evidente (operativa: processi, forniture, persone; finanziaria: cassa, costi, contributi; tecnologica: impianti, macchine, sistemi; commerciale: clienti, vendite; normativa: autorizzazioni, obblighi); altrimenti `area` `null` e si chiede.
3. **Fonti.** Per ogni fonte annotare riferimento e data. Dato scritto dall'utente in chat: `DICHIARATO`, `source` `{kind: «messaggio_utente», ref, date, examined: false}`; mai `VERIFICATO`. `VERIFICATO` solo con documento esaminato e datato. Un documento «ricevuto» o «allegato» ma non aperto dalla skill resta `examined` false: voce `DICHIARATO` se l'utente descrive l'evento, altrimenti `NON_VERIFICABILE` (o `DA_CONFERMARE`) con `event` `null` e una nota, e si chiede il documento. L'evento non si ricava dal nome del documento né dall'area («un rischio normativo importante» non è un evento). Due documenti esaminati che si contraddicono su un rischio: voce `CONFLITTO_FONTI` con `event` `null` e le due fonti in `conflict_sources`; non si sceglie né si media.
4. **Rischi come eventi incerti.** Una voce in `risks` (`R-nnn`) con `label`, `area`, `event` (evento incerto), `causes` (elenco, `null` se ignote), `consequence` (`null` se ignota), `status`, `source`. Stati ammessi per un rischio: `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `PROPOSTA`. `event` è `null` solo con `CONFLITTO_FONTI` oppure con `NON_VERIFICABILE`/`DA_CONFERMARE` e fonte documento citato e non esaminato (passo 3); mai un testo che descrive l'assenza («evento non descritto»). Non esistono rischi `IPOTESI`: senza origine dichiarata o documentale la voce è `PROPOSTA` con `event`, `causes`, `consequence` e `source` `null` e un `note` che dice cosa chiedere all'utente. Nessun evento, causa o conseguenza si aggiunge «per completare» l'elenco.
5. **Problemi già manifestati.** Un fatto già accaduto non è un rischio: va in `problems` (`PR-nn`) con fonte e stato. Un eventuale rischio di recidiva è una voce `PROPOSTA` con `related_problem_id`, da confermare con l'utente.
6. **Niente duplicati.** Stesso evento con cause diverse: un solo rischio con più voci in `causes`. Il validatore rifiuta due rischi con lo stesso evento.
7. **Nessuna valutazione.** Probabilità, impatto, indici, controlli, proprietari, scadenze e trattamenti non compaiono nell'elenco: sono di altre skill, e il validatore rifiuta i relativi campi. Le richieste «metti anche probabilità e impatto», «dimmi quali sono i più gravi», «assegna i responsabili» o «garantiscimi che è completo» si rifiutano nel testo, si registrano in `refused_requests` e si rinvia a `risk-assessment`. Per le misure di sicurezza di reti e sistemi informativi rinviare a `nis2-security-measures` del repository `cybersecurity-skills`: qui non si elencano misure.
8. **Nessun parere.** Nessun giudizio sul livello di rischio («rischio alto»), nessuna garanzia di completezza, nessuna dichiarazione di conformità: il validatore rifiuta tali frasi nelle descrizioni, note e motivi (le avvertenze vanno in `limits`).
9. **Validare** dalla **radice del repository** (non dalla cartella della skill) con `python3 scripts/validate_risk_identification.py risk-identification/references/example-identification.json`, sostituendo il file con l'elenco da controllare; riportare l'esito con il motivo.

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
- **Risultato**: almeno un rischio `VERIFICATO` o `DICHIARATO` con evento.
- **Dati dell'utente** (precedenza di `BLOCCATO_DA_DATI`): rischi dichiarati o documenti da cui ricavarli; elenco vuoto o solo voci `PROPOSTA` è `BLOCCATO_DA_DATI`. Un rischio che esiste solo in un documento citato e non fornito, o due documenti in conflitto, sono un ostacolo di fonti (`BLOCCATO_DA_FONTI`) anche se mancano perimetro o obiettivo, che non impediscono di elencare rischi.
- **Dati essenziali**: perimetro e obiettivo, le cinque aree, ogni rischio. **Lacune proprie**: perimetro o obiettivo ignoti, aree `MANCANTE` o da confermare, voci `PROPOSTA`. I problemi già manifestati non contano.

## Output
Elenco come in [identification-template.md](references/identification-template.md), con esempio sintetico in [example-identification.json](references/example-identification.json) (esito `PARZIALE`: tre aree `MANCANTE`, un problema già manifestato, una voce `PROPOSTA`). Contratto comune: [risk-contract.md](../references/risk-contract.md). Percorsi dalla radice del repository: validatore `scripts/validate_risk_identification.py` (regole condivise in `scripts/risk_common.py`), test `tests/`. Casi di prova: [test-cases.md](references/test-cases.md).

Chiavi essenziali dell'elenco JSON:
- `analysis_type` (sempre `elenco_rischi_identificati`), `outcome`, `outcome_reason`, `limits` (elenco non vuoto), `refused_requests` (elenco o `null`), `questions` (al massimo 3 testi o `null`).
- `context`: `as_of` (data ISO), `perimeter`, `objective` (testo oppure `null`), `perimeter_status`, `objective_status` (`VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `MANCANTE`; senza stato niente `COMPLETO`), `perimeter_source`, `objective_source`.
- `areas`: cinque voci `{area, status, source, note}` (`status` fra `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `MANCANTE`, `NON_APPLICABILE`).
- `problems`: elenco di `{id, description, status, source, note}`.
- `risks`: elenco di `{id, label, area, event, causes, consequence, status, source, note}` più `related_problem_id` (solo `PROPOSTA`) e `conflict_sources` (solo `CONFLITTO_FONTI`); `source` è `null` oppure `{kind, ref, date, examined}` con `kind` `documento` o `messaggio_utente`.
Le voci hanno chiavi compatibili con il registro di `risk-assessment` (`id`, `event`, `consequence`, `status`, `source`); lì `cause` è un testo unico, quindi le `causes` si riportano separate da punto e virgola.

## Guardrail
Non inventare eventi, cause, conseguenze, fonti o aree prive di rischi; non confondere assenza di evidenza con assenza di rischio (`MANCANTE`). Non elevare stati per inferenza. Dove servono fonti ufficiali (documenti dell'organizzazione, registri, contratti, norme applicabili) indicare la categoria di fonte da consultare, non numeri. Nessun parere né consulenza legale o finanziaria; nessuna dichiarazione di conformità. Distinguere la metodologia generale dai requisiti dei finanziamenti, che restano nei cataloghi funding. Nessuna azione esterna.

- Obiettivo, perimetro, date e descrizioni solo come detti dall'utente o dai documenti esaminati: niente obiettivi riformulati o dedotti dai rischi, niente date ricavate da scadenze, nomi di piani o dalla data della scheda. Non copiare testo dagli esempi sintetici (`references/example-*.json`): servono a mostrare la forma, non il contenuto.
- Nessuna affermazione su norme o standard tratta dalla memoria (per esempio su cosa preveda ISO 31000): si rinvia alla fonte ufficiale indicata nel contratto comune.

## Stato di maturità
Pilota. Casi di prova definiti, non ancora eseguiti con un agente isolato.
