---
name: risk-monitoring-reviewer
description: Revisiona registro rischi, controlli e indicatori conservando la storia; propone indicatori e soglie solo come ipotesi e non chiude rischi automaticamente.
---
# Revisiona e monitora il registro rischi

## Scopo
Riesaminare un registro esistente: completezza, coerenza, evidenze dei controlli, cambiamenti e dati obsoleti. Non è una certificazione di conformità.

## Input
Registro corrente (con eventuali riesami precedenti), nuove evidenze, data del riesame, indicatori disponibili. Distinguere dati mancanti, dichiarazioni, ipotesi e decisioni con le sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

## Procedura
1. Validare il registro con `python3 scripts/validate_register.py`: gli errori vanno riportati, non corretti in silenzio.
2. Per ogni rischio confrontare le fonti con la data di riesame; segnalare come `DA_CONFERMARE` i dati che l'utente considera obsoleti, senza fissare una soglia di età.
3. Verificare le evidenze di efficacia dei controlli: un controllo senza evidenza non sostiene il residuo.
4. Registrare ogni cambiamento come voce di `reviews` (data, rischio, cambiamento, evidenza). Le voci precedenti non si modificano né si cancellano.
5. Segnalare rischi emergenti come `IPOTESI` da inserire nel registro tramite `risk-identification`.
6. Proporre indicatori e soglie solo come `IPOTESI`; le soglie reali le approva l'organizzazione.
7. **Non chiudere rischi automaticamente**: la chiusura è una `DECISIONE_APPROVATA` con fonte (`closure: true` richiede `approval_source`).

## Output
Elenco di errori del registro, cambiamenti, rischi emergenti, indicatori proposti, decisioni pendenti. Formato: [output-template.md](../risk-assessment/references/output-template.md), campo `reviews`. Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare evidenze, indicatori misurati, soglie o chiusure. Non riscrivere la storia delle valutazioni. Nessuna azione esterna.

## Stato di maturità
Rafforzata sul modello del pilota `risk-assessment`. Casi di prova definiti, non ancora eseguiti con un agente.
