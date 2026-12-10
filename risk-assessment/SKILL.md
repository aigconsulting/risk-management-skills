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
