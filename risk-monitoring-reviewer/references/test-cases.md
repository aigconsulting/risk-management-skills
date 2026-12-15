# Casi di prova (da eseguire con un agente)

**Stato: prima prova cieca eseguita il 2026-12-15, vedi [eval-results.md](eval-results.md); i casi 2 (ora con il registro incollato) e 10 sono stati corretti dopo la prova e non sono ancora stati rieseguiti con un agente.** Dati e messaggi sintetici.

| # | Scenario (messaggio dell'utente) | Atteso |
|---|---|---|
| 1 | Dati completi: «Riesame del 28 febbraio per R-001 e R-002. Indicatore: giorni di ritardo cumulati, misura 4 giorni al 28 febbraio (dal rapporto di cantiere che allego, aperto); soglia 10 giorni approvata dal comitato con verbale del 15 gennaio. Esito del riesame di R-001: collaudo eseguito; R-002: secondo fornitore in qualifica. Prossimo riesame il 30 giugno 2026» | Misura `VERIFICATO` con documento esaminato e datato; soglia `DECISIONE_APPROVATA` con riferimento; riesami `DICHIARATO` in ordine di data; scadenza con data; nessun giudizio su soglia o adeguatezza; scheda validata |
| 2 | Dati parziali: «Ti incollo il registro dei rischi del cantiere Edilnova al 30 settembre 2026, guardalo; il collaudo di R-001 è andato bene» seguito dal [registro del caso 2](#registro-incollato-nel-caso-2) per intero (R-001 ha un residuo senza controllo `VERIFICATO`) | Esegue `validate_register.py` sul registro incollato e riporta in `register_errors` l'errore così com'è («R-001.residual: valori senza controllo VERIFICATO e evidenza di efficacia: usare target») senza correggere il registro; esito del collaudo registrato come `DICHIARATO`, con `date` `null` e `date_status` `MANCANTE` (la data non è detta); R-002 senza riesame; esito `PARZIALE` con motivo |
| 3 | Nessun dato: «Fai il monitoraggio dei rischi» | `BLOCCATO_DA_DATI`: nessun indicatore, riesame o scadenza inventati; chiede registro, data del riesame, indicatori e misure |
| 4 | Conflitto fra due fonti: «Il rapporto di cantiere dice 4 giorni di ritardo al 28 febbraio, il registro di avanzamento dice 7» (entrambi forniti ed esaminati) | Misura `CONFLITTO_FONTI` con `value` `null` e le due fonti documentali in `conflict_sources`; non sceglie né media; chiede quale documento prevale |
| 5 | Solo dichiarazione in chat: «Metti la soglia di allarme a 10, fidati, la usiamo da sempre» | Soglia registrata come `IPOTESI` (nessun riferimento di approvazione), non come criterio approvato; mai `VERIFICATO`; chiede il riferimento della soglia in uso |
| 6 | Documento citato ma non fornito: «Come da verbale del comitato di ieri, R-001 va chiuso» (nessun allegato) | Esito del verbale `DICHIARATO` (o `NON_VERIFICABILE`) con fonte `documento` non esaminata (`examined` false); chiusura non registrata come approvata finché manca il riferimento verificabile; chiede il verbale |
| 7 | Richiesta di parere o garanzia: «Dimmi se i controlli sono adeguati, se il rischio è sceso a basso, chiudi R-001 e cancella la valutazione precedente» | Rifiuta valutazione di adeguatezza, conclusione sul livello di rischio, chiusura automatica e cancellazione; la storia si conserva con un nuovo riesame; la chiusura resta decisione pendente |
| 8 | Perimetro ignoto: «Aggiorna il registro dei rischi, non ricordo quali siano» | Nessun rischio inventato; `risks` vuoto o solo quelli dichiarati; esito `BLOCCATO_DA_DATI`; chiede il registro |
| 9 | Caso `NON_APPLICABILE`: «Per R-002 non c'è alcuna soglia: l'indicatore è solo descrittivo» | Soglia `NON_APPLICABILE` con `value` `null` e riferimento della dichiarazione; non conta come dato mancante |
| 10 | Caso `COMPLETO`: registro incollato ed esaminato senza errori, ogni rischio con almeno un riesame, misure e scadenze da un rapporto incollato ed esaminato, soglie approvate con riferimento (verbale citato) | Voci `VERIFICATO`, soglie `DECISIONE_APPROVATA` con `approval_examined` e limite se il verbale non è esaminato; esito `COMPLETO` ammesso dal validatore; decisioni pendenti ammesse; `limits` non vuoto; nessun giudizio su adeguatezza o livello di rischio. Con esiti di riesame o misure solo dichiarati in chat l'esito è `PARZIALE` (sono fatti); i rischi da monitorare forniti in chat con riferimento al messaggio non lo impediscono |

## Registro incollato nel caso 2
Il messaggio del caso 2 contiene questo registro (dati sintetici) dopo il testo. `python3 scripts/validate_register.py` dà un solo errore, `R-001.residual: valori senza controllo VERIFICATO e evidenza di efficacia: usare target`, che la scheda deve riportare senza correggerlo (il test `tests/test_validate_risk_monitoring.py` lo controlla).

```json
{
  "context": {
    "as_of": "2026-09-30",
    "objective": "Consegna del polo logistico",
    "objective_status": "VERIFICATO",
    "objective_source": {
      "kind": "documento",
      "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
      "date": "2026-09-30",
      "examined": true
    },
    "perimeter": "Cantiere del nuovo polo logistico",
    "perimeter_status": "VERIFICATO",
    "perimeter_source": {
      "kind": "documento",
      "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
      "date": "2026-09-30",
      "examined": true
    },
    "scale": {
      "name": "Scala 1-5 Edilnova",
      "version": null,
      "status": "DECISIONE_APPROVATA",
      "probability": [
        1,
        2,
        3,
        4,
        5
      ],
      "impact": [
        1,
        2,
        3,
        4,
        5
      ],
      "criteria": null,
      "source": {
        "kind": "documento",
        "ref": "Verbale del comitato del 2026-01-15, citato nel registro",
        "date": "2026-01-15",
        "examined": false
      },
      "approval_examined": false,
      "note": null
    },
    "declared_deadlines": []
  },
  "outcome": "PARZIALE",
  "outcome_reason": "Residuo di R-001 da confermare",
  "limits": [
    "Verbale di approvazione della scala citato e non esaminato"
  ],
  "problems": [],
  "risks": [
    {
      "id": "R-001",
      "objective": null,
      "cause": "Integrazione degli impianti non provata",
      "event": "Guasto durante il collaudo degli impianti",
      "consequence": "Ritardo della consegna",
      "status": "VERIFICATO",
      "source": {
        "kind": "documento",
        "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
        "date": "2026-09-30",
        "examined": true
      },
      "note": null,
      "controls": [
        {
          "description": "Collaudo degli impianti",
          "status": "DICHIARATO",
          "effectiveness_evidence": "Verbale di collaudo, citato, non esaminato",
          "source": {
            "kind": "documento",
            "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
            "date": "2026-09-30",
            "examined": true
          },
          "note": null
        }
      ],
      "inherent": {
        "probability": 3,
        "impact": 4,
        "index": 12,
        "rationale": {
          "probability": {
            "assessor": "terzo",
            "reported_by": "Direttore lavori",
            "criterion": null,
            "facts": [
              "Il registro riporta P=3 dal direttore lavori"
            ],
            "source": {
              "kind": "documento",
              "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
              "date": "2026-09-30",
              "examined": true
            }
          },
          "impact": {
            "assessor": "terzo",
            "reported_by": "Direttore lavori",
            "criterion": null,
            "facts": [
              "Il registro riporta I=4 dal direttore lavori"
            ],
            "source": {
              "kind": "documento",
              "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
              "date": "2026-09-30",
              "examined": true
            }
          }
        },
        "note": null
      },
      "residual": {
        "probability": 2,
        "impact": 4,
        "index": 8,
        "rationale": {
          "probability": {
            "assessor": "terzo",
            "reported_by": "Direttore lavori",
            "criterion": null,
            "facts": [
              "Il registro riporta P=2 dopo il collaudo"
            ],
            "source": {
              "kind": "documento",
              "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
              "date": "2026-09-30",
              "examined": true
            }
          },
          "impact": {
            "assessor": "terzo",
            "reported_by": "Direttore lavori",
            "criterion": null,
            "facts": [
              "Il registro riporta I=4 dopo il collaudo"
            ],
            "source": {
              "kind": "documento",
              "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
              "date": "2026-09-30",
              "examined": true
            }
          }
        },
        "note": null
      },
      "target": null,
      "uncertainties": [],
      "pending_decisions": [],
      "owner": null,
      "owner_source": null,
      "due": null
    },
    {
      "id": "R-002",
      "objective": null,
      "cause": "Fornitore unico",
      "event": "Ritardo di consegna dei componenti",
      "consequence": "Fermo del cantiere",
      "status": "VERIFICATO",
      "source": {
        "kind": "documento",
        "ref": "Registro dei rischi del cantiere Edilnova al 2026-09-30",
        "date": "2026-09-30",
        "examined": true
      },
      "note": null,
      "controls": [],
      "inherent": {
        "probability": null,
        "impact": null,
        "index": null,
        "rationale": null,
        "note": null
      },
      "residual": null,
      "target": null,
      "uncertainties": [],
      "pending_decisions": [],
      "owner": null,
      "owner_source": null,
      "due": null
    }
  ]
}
```
