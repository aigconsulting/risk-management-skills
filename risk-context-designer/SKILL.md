---
name: risk-context-designer
description: Definisce contesto, perimetro, criteri e scale di rischio da approvare prima della valutazione, senza imporre soglie.
---
# Definisce contesto e criteri di rischio

## Scopo
Preparare il contesto su cui identificare e valutare i rischi: obiettivi, perimetro, scale e criteri. Non certifica conformità e non fissa soglie universali.

## Input
Obiettivi e orizzonte, perimetro, interessati, vincoli, eventuale scala o politica di rischio già adottata dall'organizzazione, data di riferimento. Distinguere dati mancanti, dichiarazioni, ipotesi e decisioni con le sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

## Procedura
1. Registrare obiettivi, perimetro (cosa è dentro e fuori), orizzonte temporale e interessati, ciascuno con fonte e stato.
2. Cercare una scala o una politica di rischio già approvata; se esiste, riportarne nome, versione e fonte e usarla.
3. Se non esiste, proporre la [scala di lavoro](../risk-assessment/references/rating-scales.md) marcandola `PROPOSTA` e indicare che serve la sua approvazione prima di calcolare indici.
4. Definire con il committente unità e periodo di riferimento dell'impatto (tempo, costo, qualità). Non assumerli.
5. Raccogliere i criteri di accettabilità solo se già approvati; altrimenti restano `MANCANTE`. Non proporre fasce o soglie.
6. Elencare le decisioni pendenti (approvazione scala, criteri, perimetro) con chi le deve prendere solo se una fonte lo indica.
7. Produrre il blocco `context` del [registro](../risk-assessment/references/output-template.md) e l'esito: `COMPLETO` solo con scala approvata, altrimenti `PARZIALE`.

## Output
Blocco `context` (data di riferimento, obiettivo, scala con stato) più elenco di decisioni pendenti e dati mancanti. Contratto: [risk-contract.md](../references/risk-contract.md). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare soglie, obblighi, responsabili o scadenze. Non presentare la scala di lavoro come standard. Nessuna dichiarazione di conformità a ISO 31000. Requisiti di bandi specifici restano nei cataloghi funding.

## Stato di maturità
Rafforzata sul modello del pilota `risk-assessment`. Casi di prova definiti, non ancora eseguiti con un agente.
