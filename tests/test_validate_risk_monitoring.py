import copy
import json
import pathlib
import subprocess
import sys
import unittest

from scripts.validate_risk_monitoring import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "risk-monitoring-reviewer" / "references" / "example-monitoring.json"
MSG = {"kind": "messaggio_utente", "ref": "messaggio dell'utente del 2026-03-01", "date": "2026-03-01", "examined": False}
DOC_A = {"kind": "documento", "ref": "Rapporto di cantiere del 2026-02-20", "date": "2026-02-20", "examined": True}
DOC_B = {"kind": "documento", "ref": "Registro di avanzamento del 2026-02-27", "date": "2026-02-27", "examined": True}
DOC_UNEXAMINED = {"kind": "documento", "ref": "Rapporto ricevuto ieri", "date": None, "examined": False}


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def verify_all(node, doc=None):
    """Porta a VERIFICATO (documento esaminato e datato) ogni voce DICHIARATO: per i fatti COMPLETO non ammette dichiarazioni non esaminate (le scelte dell'organizzazione bastano DICHIARATO)."""
    doc = doc or DOC_B
    if isinstance(node, dict):
        if node.get("status") == "DICHIARATO" and isinstance(node.get("source"), dict):
            node["status"] = "VERIFICATO"; node["source"] = copy.deepcopy(doc)
        for v in node.values():
            verify_all(v, doc)
    elif isinstance(node, list):
        for v in node:
            verify_all(v, doc)
    return node


def complete():
    d = sample()
    d["register_errors"] = None
    d["indicators"][0]["threshold"].update(status="DICHIARATO", note=None)
    d["reviews"].append({"id": "RV-02", "date": "2026-03-01", "risk_id": "R-002", "indicator_id": None,
                         "change": "Secondo fornitore in qualifica (dichiarato dall'utente)", "evidence": None,
                         "status": "DICHIARATO", "source": copy.deepcopy(MSG), "closure": False, "approval_source": None})
    d["deadlines"][1].update(due="2026-05-15", status="DICHIARATO", source=copy.deepcopy(MSG), note=None)
    d["emerging_risks"] = []
    d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
    verify_all(d)
    return d


class ValidateMonitoring(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes_and_cli(self):
        self.assertEqual(validate(sample()), [])
        r = subprocess.run([sys.executable, "scripts/validate_risk_monitoring.py", str(EXAMPLE.relative_to(ROOT))],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS", r.stdout)

    def test_complete_passes(self):
        self.assertEqual(validate(complete()), [])

    def test_status_vocabulary(self):
        a = sample(); a["reviews"][0]["status"] = "STATO_INESISTENTE"
        self.bad(a, "stati ammessi")
        for st in ("IPOTESI", "PROPOSTA", "MANCANTE"):
            a = sample(); a["reviews"][0]["status"] = st
            self.bad(a, "non ammesso qui")

    def test_verified_needs_examined_dated_document(self):
        a = sample(); rv = a["reviews"][0]
        rv.update(status="VERIFICATO", source=copy.deepcopy(DOC_A))
        self.assertEqual(validate(a), [])
        rv["source"] = copy.deepcopy(MSG)
        self.bad(a, "VERIFICATO richiede un documento esaminato")
        rv["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "VERIFICATO richiede un documento esaminato")

    def test_declared_needs_reference(self):
        a = sample(); a["reviews"][0]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")
        self.bad(a, "lo dichiara l'utente o un documento")

    def test_no_automatic_closure(self):
        a = sample(); a["reviews"][0]["closure"] = True
        self.bad(a, "nessuna chiusura automatica")
        a["reviews"][0].update(status="DECISIONE_APPROVATA", approval_source="Verbale del comitato rischi del 2026-03-01 (citato dall'utente)")
        self.bad(a, "approval_examined: true o false")
        a["reviews"][0]["approval_examined"] = False
        self.bad(a, "richiede un'avvertenza in limits")
        a["limits"].append("Il verbale del comitato rischi del 2026-03-01 che chiude R-001 è citato dall'utente e non esaminato")
        self.assertEqual(validate(a), [])
        a["reviews"][0]["approval_source"] = None
        self.bad(a, "DECISIONE_APPROVATA senza approval_source")
        a = sample(); a["reviews"][0]["approval_source"] = "Verbale"
        self.bad(a, "ammesso solo con DECISIONE_APPROVATA")
        a = sample(); a["reviews"][0]["closure"] = "si"
        self.bad(a, "closure: true o false")

    def test_history_is_preserved_in_date_order(self):
        a = sample(); a["reviews"].append(copy.deepcopy(a["reviews"][0])); a["reviews"][1]["id"] = "RV-02"
        a["reviews"][1]["date"] = "2026-02-01"
        self.bad(a, "in ordine di data")
        a = sample(); a["reviews"].append(copy.deepcopy(a["reviews"][0]))
        self.bad(a, "duplicato")
        a = sample(); a["reviews"][0]["date"] = "2026-04-01"
        self.bad(a, "successivo alla data della scheda")
        a = sample(); a["reviews"][0]["date"] = "28/02/2026"
        self.bad(a, "data ISO")

    def test_references_must_exist(self):
        a = sample(); a["reviews"][0]["risk_id"] = "R-099"
        self.bad(a, "rischio inesistente")
        a = sample(); a["reviews"][0]["indicator_id"] = "I-99"
        self.bad(a, "indicatore inesistente")
        a = sample(); a["indicators"][0]["risk_id"] = "R-099"
        self.bad(a, "rischio inesistente")
        a = sample(); a["deadlines"][1]["risk_id"] = "R-099"
        self.bad(a, "rischio inesistente")
        a = sample(); a["pending_decisions"][0]["risk_id"] = "R-099"
        self.bad(a, "rischio inesistente")

    def test_threshold_has_origin_and_unit(self):
        a = sample(); a["indicators"][0]["threshold"]["source"] = None
        self.bad(a, "origine dell'utente o di un documento")
        a = sample(); a["indicators"][0]["unit"] = None
        self.bad(a, "unità dell'indicatore è richiesta")
        a = sample(); a["indicators"][0]["threshold"].update(value=None)
        self.bad(a, "dato null richiede stato MANCANTE")
        a["indicators"][0]["threshold"].update(status="MANCANTE", source=None, note=None)
        self.assertEqual(validate(a), [])
        a = sample(); a["indicators"][0]["threshold"]["value"] = "dieci"
        self.bad(a, "numero finito")
        a = sample(); a["indicators"][0]["source"] = None
        self.bad(a, "la skill non lo inventa")

    def test_measurement_rules(self):
        a = sample(); a["indicators"][0]["measurement"]["measured_on"] = None
        self.bad(a, "una misura ha la sua data")
        a = sample(); a["indicators"][0]["measurement"]["measured_on"] = "fine febbraio"
        self.bad(a, "mai testo libero")
        a = sample(); a["indicators"][0]["measurement"]["measured_on"] = "2026-02"
        self.assertEqual(validate(a), [])
        a = sample(); a["indicators"][0]["measurement"]["measured_on"] = "2026-03-15"
        self.bad(a, "successiva alla data della scheda")
        a = sample(); a["indicators"][0]["measurement"].update(value=None)
        self.bad(a, "senza misura la data è null")
        a = sample(); m = a["indicators"][0]["measurement"]
        m.update(value=None, measured_on=None, status="MANCANTE", source=None)
        self.assertEqual(validate(a), [])
        m["value"] = 3
        self.bad(a, "il dato deve essere null")

    def test_zero_is_a_declared_measurement_not_a_default(self):
        a = sample(); a["indicators"][0]["measurement"]["value"] = 0
        self.assertEqual(validate(a), [])

    def test_deadlines_only_if_declared(self):
        a = sample(); a["deadlines"][0]["status"] = "IPOTESI"
        self.bad(a, "una scadenza è ammessa solo se")
        a = sample(); a["deadlines"][0]["due"] = "fine giugno"
        self.bad(a, "mai testo libero")
        a = sample(); a["deadlines"][1]["due"] = "2026-05-15"
        self.bad(a, "il dato deve essere null")
        a = sample(); a["deadlines"][0]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")

    def test_no_adequacy_or_risk_level_conclusions(self):
        for key in ("adeguatezza", "effectiveness", "risk_level", "residual", "target", "trend", "breach", "controls"):
            a = sample(); a["reviews"][0][key] = "x"
            self.bad(a, "campo non ammesso")
        for text in ("Il controllo è efficace", "Soglia superata", "Misura fuori soglia", "Controllo adeguato", "Il rischio è in aumento",
                     "Rischio basso", "Livello di rischio invariato", "Situazione migliorata"):
            a = sample(); a["reviews"][0]["change"] = text
            self.bad(a, "change")
        a = sample(); a["outcome_reason"] = "Il monitoraggio è adeguato"
        self.bad(a, "outcome_reason")
        a = sample(); a["indicators"][0]["measurement"]["note"] = "Sotto la soglia"
        self.bad(a, "note")

    def test_reporting_numbers_without_judgement_is_accepted(self):
        a = sample(); a["reviews"][0]["change"] = "Misura di I-01 riportata: 4 giorni al 2026-02-28; soglia ipotizzata dall'utente: 10"
        self.assertEqual(validate(a), [])

    def test_emerging_risks_are_proposals_with_null_or_declared(self):
        a = sample(); a["emerging_risks"][0]["description"] = "Nuova minaccia cyber"
        self.bad(a, "description e source null")
        a = sample(); a["emerging_risks"][0].update(status="DICHIARATO", description="Nuova minaccia citata dall'utente", source=copy.deepcopy(MSG))
        self.assertEqual(validate(a), [])
        a["emerging_risks"][0]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")
        a = sample(); a["emerging_risks"][0]["status"] = "IPOTESI"
        self.bad(a, "non ammesso qui")

    def test_unknown_null_never_placeholder(self):
        for ph in ("non indicato", "n.d.", "TBD", "da definire", "-"):
            a = sample(); a["indicators"][0]["unit"] = ph
            self.bad(a, "segnaposto")
        a = sample(); a["reviews"][0]["change"] = "N/A"
        self.bad(a, "non un segnaposto")
        a = sample(); a["register_errors"] = ["n.d."]
        self.bad(a, "register_errors")
        a = sample(); a["register_errors"] = None
        self.assertEqual(validate(a), [])

    def test_short_legitimate_text_accepted(self):
        a = sample(); a["reviews"][0]["change"] = "Collaudo eseguito"
        a["indicators"][0]["name"] = "Ritardo"
        self.assertEqual(validate(a), [])
        a["reviews"][0]["evidence"] = "Verbale non ancora disponibile, da definire con il fornitore"
        self.assertEqual(validate(a), [])

    def test_conflict_between_two_documents(self):
        a = sample(); m = a["indicators"][0]["measurement"]
        m.update(value=None, measured_on=None, status="CONFLITTO_FONTI", source=None, conflict_sources=[copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)])
        self.assertEqual(validate(a), [])
        m["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(DOC_A)]
        self.bad(a, "almeno due fonti documentali distinte")
        m["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(MSG)]
        self.bad(a, "almeno due fonti documentali distinte")

    def test_no_residual_or_probability_fields(self):
        for key in ("probability", "impact", "index", "inherent"):
            a = sample(); a["risks"][0][key] = 3
            self.bad(a, "campo non ammesso")

    def test_outcome_requires_reason_and_vocabulary(self):
        a = sample(); a["outcome_reason"] = None
        self.bad(a, "motivo richiesto")
        a = sample(); a["outcome"] = "CHIUSO"
        self.bad(a, "esiti ammessi")
        a = sample(); a["limits"] = []
        self.bad(a, "limits")

    def test_complete_requires_everything(self):
        a = complete(); a["reviews"] = a["reviews"][:1]
        self.bad(a, "un riesame dichiarato per R-002")
        a = complete(); a["indicators"][0]["threshold"]["status"] = "IPOTESI"
        self.bad(a, "threshold (IPOTESI)")
        a = complete(); a["indicators"][0]["measurement"].update(value=None, measured_on=None, status="MANCANTE", source=None)
        self.bad(a, "MANCANTE")
        a = complete(); a["emerging_risks"] = [sample()["emerging_risks"][0]]
        self.bad(a, "PROPOSTA")
        a = complete(); a["register_errors"] = ["R-001: errore del validatore"]
        self.bad(a, "register_errors")
        a = complete(); a["risks"][1]["status"] = "DA_CONFERMARE"
        self.bad(a, "(DA_CONFERMARE)")
        a = complete(); a["reviews"][1]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "documento citato e non esaminato")
        a = complete(); a["risks"] = []
        self.bad(a, "rischi del registro assenti")
        a = complete(); a["reviews"][1].update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.bad(a, "reviews[1] (DICHIARATO)")   # l'esito di un riesame è un fatto
        a = complete(); a["indicators"][0]["measurement"].update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.bad(a, "measurement (DICHIARATO)")   # la misura di un indicatore è un fatto

    def test_risks_declared_in_chat_are_complete(self):
        # i rischi da monitorare forniti dall'utente sono una segnalazione dell'organizzazione: DICHIARATO con riferimento basta
        a = complete()
        for r in a["risks"]:
            r.update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.assertEqual(validate(a), [])
        a["risks"][0]["source"] = dict(copy.deepcopy(MSG), reported_by="responsabile di stabilimento")
        self.bad(a, "risks[0] (DICHIARATO)")
        a = complete(); a["deadlines"][1].update(due=None, status="MANCANTE", source=None)
        self.bad(a, "MANCANTE")

    def test_blocked_and_partial_rules(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        none = sample(); none["reviews"] = []; none["indicators"] = []; none["deadlines"] = []; none["emerging_risks"] = []
        none["pending_decisions"] = []
        none["outcome"] = "PARZIALE"
        self.bad(none, "PARZIALE richiede almeno un risultato")
        none["outcome"] = "BLOCCATO_DA_DATI"; none["outcome_reason"] = "Nessun indicatore, riesame o scadenza fornito"
        self.assertEqual(validate(none), [])
        none["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(none, "richiede un dato essenziale CONFLITTO_FONTI")

    def test_blocked_da_fonti_when_only_unexamined_document(self):
        a = sample()
        a["indicators"] = []; a["deadlines"] = []; a["emerging_risks"] = []; a["pending_decisions"] = []
        a["reviews"] = [{"id": "RV-01", "date": "2026-02-28", "risk_id": "R-001", "indicator_id": None, "change": "Collaudo eseguito come da rapporto",
                         "evidence": None, "status": "NON_VERIFICABILE", "source": copy.deepcopy(DOC_UNEXAMINED), "closure": False,
                         "approval_source": None}]
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "Rapporto citato ma non fornito"
        self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "unico ostacolo sono le fonti")


if __name__ == "__main__":
    unittest.main()


class LexicalFilters(unittest.TestCase):
    """Tema 9 della prima prova cieca: le parole dell'utente citate fra «» non fanno scattare i filtri."""

    def test_quoted_user_words_allowed_in_change_and_note(self):
        a = sample(); a["reviews"][0]["change"] = "L'utente dichiara: «collaudo eseguito, rischio sotto controllo»"
        self.assertEqual(validate(a), [])
        a["reviews"][0]["change"] = "Collaudo eseguito, rischio sotto controllo"
        self.assertTrue(any("change" in e for e in validate(a)))

    def test_organ_names_are_not_advice(self):
        a = sample(); a["reviews"][0]["note"] = "Soglia approvata dal Consiglio di amministrazione"
        self.assertEqual(validate(a), [])
        a["reviews"][0]["note"] = "Si consiglia di ridurre la soglia"
        self.assertTrue(any("note" in e for e in validate(a)))


class UnknownValues(unittest.TestCase):
    """Tema 5: evento, data ed esito del riesame non detti restano null e impediscono COMPLETO (RM 01, 02, 06, 07, 09)."""

    def test_event_null_with_note_not_placeholder(self):
        a = sample(); a["risks"][0]["event"] = "Evento non descritto nel messaggio: rischio indicato solo con l'identificativo R-001"
        self.assertTrue(any("un dato ignoto è null" in e for e in validate(a)))
        a["risks"][0]["event"] = None
        self.assertTrue(any("null solo con una nota" in e for e in validate(a)))
        a["risks"][0]["note"] = "L'utente indica il rischio solo come R-001: evento da chiedere"
        self.assertEqual(validate(a), [])
        c = complete(); c["risks"][0].update(event=None, note="Evento non descritto dall'utente")
        self.assertTrue(any("event (MANCANTE)" in e for e in validate(c)))

    def test_review_date_null_with_status(self):
        a = sample(); a["reviews"][0]["date"] = None
        self.assertTrue(any("date_status MANCANTE" in e for e in validate(a)))
        a["reviews"][0]["date_status"] = "MANCANTE"
        self.assertEqual(validate(a), [])
        c = complete(); c["reviews"][0].update(date=None, date_status="MANCANTE")
        self.assertTrue(any("date (MANCANTE)" in e for e in validate(c)))

    def test_review_without_declared_outcome(self):
        a = sample(); a["reviews"][0]["change"] = None
        self.assertTrue(any("oppure null con una nota" in e for e in validate(a)))
        a["reviews"][0]["note"] = "L'utente riporta solo la misura, non l'esito del riesame"
        self.assertEqual(validate(a), [])

    def test_conflict_keeps_common_measurement_date(self):
        a = sample(); m = a["indicators"][0]["measurement"]
        m.update(value=None, status="CONFLITTO_FONTI", source=None, conflict_sources=[copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)])
        self.assertEqual(validate(a), [])
        m.update(status="MANCANTE", conflict_sources=None)
        self.assertTrue(any("senza misura la data è null" in e for e in validate(a)))


class SharedItems(unittest.TestCase):
    """Tema 10: indicatori e scadenze comuni a più rischi (RM 01, 10)."""

    def test_indicator_and_deadline_for_several_risks(self):
        a = sample(); a["indicators"][0].pop("risk_id"); a["indicators"][0]["risk_ids"] = ["R-001", "R-002"]
        a["deadlines"][0]["risk_ids"] = ["R-001", "R-002"]; a["deadlines"][0].pop("risk_id")
        self.assertEqual(validate(a), [])
        a["deadlines"][0]["risk_ids"] = ["R-001", "R-001"]
        self.assertTrue(any("almeno due rischi distinti" in e for e in validate(a)))


class TestCaseTwoRegister(unittest.TestCase):
    """Il caso 2 dei test-cases incolla un registro con un solo errore da riportare senza correggerlo."""

    def test_pasted_register_has_exactly_the_error_to_report(self):
        import re
        from scripts.validate_register import validate as validate_register
        md = (ROOT / "risk-monitoring-reviewer" / "references" / "test-cases.md").read_text(encoding="utf-8")
        block = re.search(r"## Registro incollato nel caso 2.*?```json\n(.*?)```", md, re.S).group(1)
        self.assertEqual(validate_register(json.loads(block)),
                         ["R-001.residual: valori senza controllo VERIFICATO e evidenza di efficacia: usare target"])
