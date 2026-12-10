# Scale di lavoro per probabilità e impatto

**Stato: scala di lavoro PROPOSTA, NON approvata e non derivata da ISO 31000 o da altro standard.** Serve solo a rendere confrontabili le valutazioni quando l'organizzazione non ne ha una propria. Se esiste una scala approvata ha la precedenza: riportarne nome, versione e fonte nel registro.

Il contratto comune richiede che la scala sia definita **e approvata** prima dell'uso. Finché non lo è, gli indici P×I non vengono riportati come risultati (`index: null`) e l'esito non può essere `COMPLETO`.

## Probabilità (ordinale, 1–5)
| Valore | Etichetta | Criterio osservabile |
|---|---|---|
| 1 | Remota | Mai accaduto nel perimetro né in casi comparabili documentati |
| 2 | Poco probabile | Accaduto in casi comparabili, non nel perimetro |
| 3 | Possibile | Accaduto nel perimetro almeno una volta nel periodo di riferimento |
| 4 | Probabile | Accaduto più volte nel periodo di riferimento |
| 5 | Quasi certa | Ricorrente o già in corso senza controlli efficaci |

## Impatto (ordinale, 1–5)
| Valore | Etichetta | Criterio osservabile |
|---|---|---|
| 1 | Trascurabile | Assorbito dall'attività ordinaria, nessun obiettivo compromesso |
| 2 | Lieve | Ritardo o costo recuperabile senza modificare gli obiettivi |
| 3 | Moderato | Obiettivo secondario compromesso o ritardo che richiede rimodulazione |
| 4 | Rilevante | Obiettivo principale compromesso in parte |
| 5 | Critico | Obiettivo principale non raggiungibile |

Il periodo di riferimento e l'unità di misura dell'impatto (tempo, costo, qualità) vanno dichiarati dal committente; non vengono assunti qui.

## Regole
- Il prodotto P×I è un indice convenzionale, non una probabilità né una perdita attesa.
- **Nessuna fascia** (basso/medio/alto) è definita qui: le soglie non sono universali e le decide l'organizzazione. Il validatore rifiuta campi `fascia`, `rating` o `band`.
- Valori non valutabili per mancanza di evidenze restano `null`; non equivalgono a 1.
- In dubbio tra due valori, annotare il dubbio in `uncertainties`; non scegliere il più basso per default.
