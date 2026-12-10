---
name: risk-treatment-planner
description: Predispone opzioni di trattamento (evitare, ridurre, condividere, accettare) come proposte, separando controlli esistenti, proposti e approvati.
---
# Predispone opzioni di trattamento

## Scopo
Confrontare le opzioni di trattamento dei rischi già valutati e proporre il rischio target atteso. Le scelte restano all'organizzazione. Non è una certificazione di conformità.

## Input
Registro con rischi valutati (`risk-assessment`), controlli esistenti con evidenze, vincoli di costo e tempo forniti, eventuali decisioni già approvate. Distinguere dati mancanti, dichiarazioni, ipotesi e decisioni con le sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

## Procedura
1. Per ogni rischio da trattare confrontare `evitare`, `ridurre`, `condividere`, `accettare` con fattibilità, dipendenze e costi **forniti dall'utente**; senza dati il costo è `null`.
2. Separare i controlli esistenti (con evidenza), proposti e approvati. Un controllo proposto non riduce il residuo.
3. Il rischio atteso dopo il trattamento è un **target** (`IPOTESI`), non un residuo, finché il controllo non è attuato e documentato.
4. Ogni trattamento è `PROPOSTA`. Diventa `DECISIONE_APPROVATA` solo con una fonte dell'approvazione. L'accettazione di un rischio vale solo con quella fonte.
5. Proprietari e scadenze restano `null` se non concordati (richiedono la stessa fonte).
6. Registrare i trattamenti nel campo `treatments` del registro e validare con `python3 scripts/validate_register.py`.

## Output
Per rischio: opzioni confrontate, trattamento proposto, controlli proposti con evidenza di efficacia attesa, target, decisioni pendenti. Formato: [output-template.md](../risk-assessment/references/output-template.md), campo `treatments`. Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare costi, efficacia, responsabili o scadenze. Non approvare né accettare rischi al posto dell'organizzazione. Non trattare un target come residuo. Condizioni dei bandi nei cataloghi funding.

## Stato di maturità
Rafforzata sul modello del pilota `risk-assessment`. Casi di prova definiti, non ancora eseguiti con un agente.
