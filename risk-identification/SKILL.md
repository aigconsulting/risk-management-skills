---
name: risk-identification
description: Identifica rischi come eventi incerti con causa, conseguenza e fonte, distinti dai problemi già manifestati e senza valutarli.
---
# Identifica rischi aziendali e di investimento

## Scopo
Costruire l'elenco dei rischi di un perimetro come eventi incerti tracciabili. La valutazione è di `risk-assessment`. Non è una certificazione di conformità.

## Input
Contesto definito (obiettivi, perimetro, data), documenti e dichiarazioni disponibili, processi, asset, fornitori e dipendenze. Distinguere dati mancanti, dichiarazioni, ipotesi e decisioni con le sigle del [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

## Procedura
1. Per ogni fonte annotare riferimento e data; senza fonte il rischio è `IPOTESI`, non `DICHIARATO`.
2. Esaminare le aree operative, finanziarie, tecnologiche, commerciali e normative **solo per quanto le fonti permettono**; un'area senza evidenze è `MANCANTE`, non "senza rischi".
3. Formulare ogni rischio come evento incerto con causa e conseguenza. Un fatto già accaduto è un **problema**: segnalarlo a parte e non inserirlo come rischio.
4. Evitare duplicati: stesso evento con cause diverse è un solo rischio con più cause.
5. Assegnare `R-nnn` stabile e lo stato (`DICHIARATO`, `VERIFICATO`, `IPOTESI`, `DA_CONFERMARE`).
6. Lasciare valutazione e proprietari a `null`: non vengono valutati qui né inferiti.
7. Validare il registro con `python3 scripts/validate_register.py` (valori di probabilità e impatto `null`, esito `PARZIALE` con motivo "valutazione non ancora eseguita").

## Output
Registro nel formato di [output-template.md](../risk-assessment/references/output-template.md) senza valutazioni, più elenco dei problemi segnalati e delle aree `MANCANTE`. Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare eventi, fonti, probabilità, obblighi, responsabili o scadenze. Non confondere assenza di evidenza con assenza di rischio. Distinguere la metodologia generale dai requisiti dei finanziamenti, che restano nei cataloghi funding.

## Stato di maturità
Rafforzata sul modello del pilota `risk-assessment`. Casi di prova definiti, non ancora eseguiti con un agente.
