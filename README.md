# Risk Management Skills

Catalogo iniziale: contesto, identificazione, valutazione, trattamento e monitoraggio. Consultare gli SKILL.md e il [contratto comune](references/risk-contract.md). Il motore Python calcola esclusivamente indici ordinali su scale esplicite; test con `python3 -m unittest discover -s tests -v`. Le condizioni dei bandi restano nei cataloghi funding. Nessuna certificazione di conformità. Validazione agentica e integrazione applicativa separate.

## Pilota: risk-assessment
`risk-assessment` è la prima skill rafforzata: [scala di lavoro](risk-assessment/references/rating-scales.md) (proposta, non approvata), [modello di output](risk-assessment/references/output-template.md), [casi di prova](risk-assessment/references/test-cases.md) (definiti, non ancora eseguiti con un agente) ed [esempio sintetico](risk-assessment/references/example-register.json). `scripts/validate_register.py` controlla coerenza e tracciabilità del registro: indici coerenti con la scala, residuo solo con evidenza di efficacia, target sempre `IPOTESI`, nessuna fascia o perdita attesa, nessun proprietario o scadenza senza fonte. Non valuta la qualità della valutazione.
