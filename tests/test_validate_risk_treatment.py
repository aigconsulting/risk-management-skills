import copy
import json
import pathlib
import subprocess
import sys
import unittest

from scripts.validate_risk_treatment import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "risk-treatment-planner" / "references" / "example-treatment.json"
MSG = {"kind": "messaggio_utente", "ref": "messaggio dell'utente del 2026-03-01", "date": "2026-03-01", "examined": False}
DOC_A = {"kind": "documento", "ref": "Preventivo assicurativo A del 2026-02-10", "date": "2026-02-10", "examined": True}
DOC_B = {"kind": "documento", "ref": "Preventivo assicurativo B del 2026-02-12", "date": "2026-02-12", "examined": True}
DOC_UNEXAMINED = {"kind": "documento", "ref": "Preventivo ricevuto ieri", "date": None, "examined": False}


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


def tr(doc, tid):
    return next(t for t in doc["treatments"] if t["id"] == tid)


def complete():
    d = sample()
    for t in d["treatments"]:
        t["cost"] = {"value": 1000, "unit": "EUR", "status": "DICHIARATO", "source": copy.deepcopy(MSG), "note": None}
        t["expected_effect"] = {"description": "Effetto atteso dichiarato dall'utente", "status": "DICHIARATO",
                                "source": copy.deepcopy(MSG), "note": None}
    d["treatments"][0]["cost"].update(value=None, unit=None, status="NON_APPLICABILE", source=copy.deepcopy(MSG))
    d["treatments"][3]["cost"].update(value=None, unit=None, status="NON_APPLICABILE", source=copy.deepcopy(MSG))
    # R-002: le quattro opzioni
    base = tr(d, "T-05")
    d["treatments"] = [t for t in d["treatments"] if t["risk_id"] == "R-001"]
    for n, opt in enumerate(("evitare", "ridurre", "condividere", "accettare"), start=5):
        t = copy.deepcopy(base)
        t.update(id=f"T-{n:02d}", option=opt, description=f"Opzione {opt} per R-002", status="PROPOSTA", source=copy.deepcopy(MSG))
        t["cost"] = {"value": 500, "unit": "EUR", "status": "DICHIARATO", "source": copy.deepcopy(MSG), "note": None}
        t["expected_effect"] = {"description": "Effetto atteso dichiarato dall'utente", "status": "DICHIARATO", "source": copy.deepcopy(MSG), "note": None}
        d["treatments"].append(t)
    d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
    verify_all(d)
    return d


class ValidateTreatment(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes_and_cli(self):
        self.assertEqual(validate(sample()), [])
        r = subprocess.run([sys.executable, "scripts/validate_risk_treatment.py", str(EXAMPLE.relative_to(ROOT))],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS", r.stdout)

    def test_complete_passes(self):
        self.assertEqual(validate(complete()), [])

    def test_status_vocabulary_and_treatment_statuses(self):
        a = sample(); tr(a, "T-01")["status"] = "STATO_INESISTENTE"
        self.bad(a, "stati ammessi")
        for st in ("VERIFICATO", "DICHIARATO", "IPOTESI", "MANCANTE"):
            a = sample(); tr(a, "T-01")["status"] = st
            self.bad(a, "non ammesso per un trattamento")

    def test_approved_decision_needs_reference(self):
        a = sample(); tr(a, "T-02")["approval_source"] = None
        self.bad(a, "DECISIONE_APPROVATA senza approval_source")
        a = sample(); tr(a, "T-02")["approval_source"] = "n.d."
        self.bad(a, "segnaposto")
        a = sample(); tr(a, "T-01")["approval_source"] = "Verbale del 2026-02-25"
        self.bad(a, "ammesso solo con DECISIONE_APPROVATA")

    def test_acceptance_only_with_approval(self):
        a = sample(); t = tr(a, "T-04"); t["status"] = "DECISIONE_APPROVATA"
        self.bad(a, "DECISIONE_APPROVATA senza approval_source")
        t["approval_source"] = "Dichiarazione dell'utente del 2026-03-01: il CdA ha accettato il rischio (verbale non esaminato)"
        self.bad(a, "approval_examined: true o false")
        t["approval_examined"] = False
        self.assertEqual(validate(a), [])
        a["limits"] = a["limits"][:1]
        self.bad(a, "richiede un'avvertenza in limits")

    def test_proposal_stays_proposal_without_approval(self):
        a = sample(); self.assertEqual(tr(a, "T-01")["status"], "PROPOSTA")
        self.assertEqual(validate(a), [])

    def test_owner_and_due_need_approval_source(self):
        a = sample(); tr(a, "T-01")["owner"] = "Ufficio acquisti"
        self.bad(a, "non inferire")
        a = sample(); tr(a, "T-01")["due"] = "2026-03-31"
        self.bad(a, "non inferire")
        a = sample(); t = tr(a, "T-02"); t["owner"] = "Direzione tecnica"; t["due"] = "2026-03-31"
        self.assertEqual(validate(a), [])
        t["due"] = "fine mese"
        self.bad(a, "data ISO")
        t["due"] = "2026-03"
        self.bad(a, "data ISO")

    def test_cost_never_invented(self):
        a = sample(); c = tr(a, "T-05")["cost"]
        c.update(value=15000, unit="EUR", status="IPOTESI", source=None)
        self.bad(a, "origine dell'utente o di un documento")
        c["source"] = copy.deepcopy(MSG)
        self.assertEqual(validate(a), [])
        a = sample(); tr(a, "T-05")["cost"].update(value=0, unit="EUR", status="IPOTESI", source=copy.deepcopy(MSG))
        self.bad(a, "zero ammesso solo se dichiarato")
        a = sample(); tr(a, "T-05")["cost"]["value"] = 5000
        self.bad(a, "il dato deve essere null")
        a = sample(); tr(a, "T-05")["cost"]["status"] = "DICHIARATO"
        self.bad(a, "dato null richiede stato MANCANTE")
        a = sample(); tr(a, "T-05")["cost"]["value"] = "da definire"
        self.bad(a, "numero finito")
        a = sample(); tr(a, "T-02")["cost"]["value"] = -1
        self.bad(a, "numero finito")
        a = sample(); tr(a, "T-02")["cost"]["unit"] = None
        self.bad(a, "valuta richiesta")
        a = sample(); tr(a, "T-02")["cost"]["unit"] = "USD"
        self.bad(a, "nessuna conversione")

    def test_zero_cost_allowed_only_when_declared(self):
        a = sample(); tr(a, "T-02")["cost"].update(value=0, status="DICHIARATO")
        self.assertEqual(validate(a), [])

    def test_expected_effect_never_invented(self):
        a = sample(); tr(a, "T-03")["expected_effect"].update(description="Dimezza i ritardi", status="IPOTESI", source=None)
        self.bad(a, "la skill non lo inventa")
        a = sample(); tr(a, "T-03")["expected_effect"]["status"] = "DICHIARATO"
        self.bad(a, "dato null richiede stato MANCANTE")
        a = sample(); tr(a, "T-02")["expected_effect"]["status"] = "VERIFICATO"
        self.bad(a, "VERIFICATO richiede un documento esaminato")

    def test_no_residual_target_or_choice(self):
        for key in ("residual", "target", "probability", "impact", "index", "recommendation", "chosen", "priority"):
            a = sample(); a["treatments"][0][key] = None
            self.bad(a, "campo non ammesso")
        a = sample(); tr(a, "T-01")["description"] = "Riduce il rischio a livello basso"
        self.bad(a, "nessun esito")
        a = sample(); tr(a, "T-01")["note"] = "Rischio residuo accettabile"
        self.bad(a, "nessun esito")
        a = sample(); tr(a, "T-01")["description"] = "Opzione migliore e consigliata"
        self.bad(a, "conclusione di merito")
        a = sample(); a["outcome_reason"] = "Piano garantito"
        self.bad(a, "outcome_reason")

    def test_claims_in_fact_notes_are_rejected_too(self):
        a = sample(); tr(a, "T-05")["cost"]["note"] = "Più economico delle alternative"
        self.bad(a, "frase non ammessa")
        a = sample(); tr(a, "T-02")["expected_effect"]["note"] = "Riduce il rischio a livello basso"
        self.bad(a, "frase non ammessa")

    def test_references_must_exist(self):
        a = sample(); tr(a, "T-01")["risk_id"] = "R-099"
        self.bad(a, "rischio inesistente")
        a = sample(); a["pending_decisions"][0]["risk_id"] = "R-099"
        self.bad(a, "rischio inesistente")
        a = sample(); tr(a, "T-06")["id"] = "T-05"
        self.bad(a, "formato T-nn univoco")
        a = sample(); tr(a, "T-06")["option"] = "ridurre"
        self.bad(a, "già presente")

    def test_option_enum(self):
        a = sample(); tr(a, "T-01")["option"] = "ignorare"
        self.bad(a, "option")

    def test_not_applicable_option_needs_source(self):
        a = sample(); t = tr(a, "T-03"); t["status"] = "NON_APPLICABILE"
        self.bad(a, "cita la dichiarazione")
        t["source"] = copy.deepcopy(MSG)
        self.assertEqual(validate(a), [])

    def test_unknown_null_never_placeholder(self):
        for ph in ("non indicato", "TBD", "n.d.", "da definire", "-"):
            a = sample(); tr(a, "T-05")["cost"]["note"] = ph
            self.bad(a, "segnaposto")
        a = sample(); tr(a, "T-01")["dependencies"] = ["N/A"]
        self.bad(a, "testi veri")
        a = sample(); a["context"]["currency"] = None
        self.assertEqual(validate(a), [])

    def test_short_legitimate_text_accepted(self):
        a = sample(); tr(a, "T-01")["description"] = "Rinviare"
        tr(a, "T-05")["cost"]["note"] = "Preventivo non ancora richiesto, da definire con l'ufficio acquisti"
        self.assertEqual(validate(a), [])

    def test_conflict_between_two_documents_on_cost(self):
        a = sample(); c = tr(a, "T-03")["cost"]
        c.update(value=None, unit=None, status="CONFLITTO_FONTI", source=None, conflict_sources=[copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)])
        a["outcome"] = "PARZIALE"
        self.assertEqual(validate(a), [])
        c["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(DOC_A)]
        self.bad(a, "almeno due fonti documentali distinte")
        c["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(MSG)]
        self.bad(a, "almeno due fonti documentali distinte")

    def test_verified_cost_needs_examined_document(self):
        a = sample(); c = tr(a, "T-02")["cost"]
        c.update(status="VERIFICATO", source=copy.deepcopy(DOC_A))
        self.assertEqual(validate(a), [])
        c["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "VERIFICATO richiede un documento esaminato")
        c["source"] = copy.deepcopy(MSG)
        self.bad(a, "VERIFICATO richiede un documento esaminato")

    def test_outcome_requires_reason_and_vocabulary(self):
        a = sample(); a["outcome_reason"] = None
        self.bad(a, "motivo richiesto")
        a = sample(); a["outcome"] = "FATTO"
        self.bad(a, "esiti ammessi")
        a = sample(); a["limits"] = []
        self.bad(a, "limits")

    def test_complete_requires_everything(self):
        a = complete(); a["treatments"] = [t for t in a["treatments"] if t["option"] != "evitare"]
        self.bad(a, "opzioni non considerate per R-001")
        a = complete(); tr(a, "T-05")["cost"].update(value=None, unit=None, status="MANCANTE", source=None)
        self.bad(a, "cost (MANCANTE)")
        a = complete(); tr(a, "T-05")["expected_effect"].update(description=None, status="MANCANTE", source=None)
        self.bad(a, "expected_effect (MANCANTE)")
        a = complete(); a["risks"][1]["status"] = "DA_CONFERMARE"
        self.bad(a, "rischio R-002 non utilizzabile")
        a = complete(); tr(a, "T-05")["cost"]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "documento citato e non esaminato")
        a = complete(); tr(a, "T-05")["cost"].update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.bad(a, "cost (DICHIARATO)")   # un costo è un fatto: DICHIARATO non basta
        a = complete(); tr(a, "T-05")["expected_effect"].update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.bad(a, "expected_effect (DICHIARATO)")

    def test_risks_declared_in_chat_are_complete(self):
        # i rischi da trattare forniti dall'utente sono una segnalazione dell'organizzazione: DICHIARATO con riferimento basta
        a = complete()
        for r in a["risks"]:
            r.update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.assertEqual(validate(a), [])
        a["risks"][0]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.assertTrue(any("risks[0] (DICHIARATO)" in e for e in validate(a)))

    def test_blocked_and_partial_rules(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        none = sample(); none["risks"] = []; none["treatments"] = []; none["pending_decisions"] = []
        none["outcome"] = "PARZIALE"
        self.bad(none, "PARZIALE richiede almeno un risultato")
        none["outcome"] = "BLOCCATO_DA_DATI"; none["outcome_reason"] = "Nessun rischio da trattare fornito"
        self.assertEqual(validate(none), [])
        none["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(none, "richiede un dato essenziale CONFLITTO_FONTI")

    def test_blocked_da_fonti_with_unexamined_risk_source(self):
        a = sample()
        a["risks"] = [{"id": "R-001", "event": "Guasto all'avviamento", "status": "NON_VERIFICABILE", "source": copy.deepcopy(DOC_UNEXAMINED), "note": None}]
        a["treatments"] = []; a["pending_decisions"] = []
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "Registro citato ma non fornito"
        self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "unico ostacolo sono le fonti")


if __name__ == "__main__":
    unittest.main()


class LexicalFilters(unittest.TestCase):
    """Tema 9 della prima prova cieca: variazioni quantitative e citazioni dell'utente."""

    def test_quantitative_effect_refused_unless_quoted(self):
        a = sample(); eff = tr(a, "T-02")["expected_effect"]
        eff["description"] = "Il collaudo dimezza la probabilità di guasto"
        self.assertTrue(any("frazione o percentuale" in e for e in validate(a)))
        a = sample(); tr(a, "T-05")["description"] = "Secondo fornitore: ritardi ridotti del 30%"
        self.assertTrue(any("frazione o percentuale" in e for e in validate(a)))

    def test_quoted_quantitative_effect_needs_warning_in_limits(self):
        a = sample(); eff = tr(a, "T-02")["expected_effect"]
        eff["description"] = "Secondo l'utente il collaudo «dimezza la probabilità di guasto»"
        a["limits"] = [x for x in a["limits"] if "effett" not in x]
        self.assertTrue(any("avvertenza" in e for e in validate(a)))
        a["limits"].append("Gli effetti dichiarati come variazioni quantitative sono stime dell'utente, non residui né target")
        self.assertEqual(validate(a), [])


class SharedItemsAndQuotes(unittest.TestCase):
    """Tema 10: opzioni comuni a più rischi (risk_ids) e offerte alternative (quotes) distinte dal conflitto (RT 01, 04, 10)."""

    def test_shared_treatment_counts_for_each_risk(self):
        a = complete()
        a["treatments"] = [t for t in a["treatments"] if not (t["option"] == "evitare")]
        shared = copy.deepcopy(tr(complete(), "T-01")); shared.pop("risk_id"); shared["risk_ids"] = ["R-001", "R-002"]
        shared["note"] = "Stessa opzione per i due rischi: il costo non si somma"
        a["treatments"].append(shared)
        self.assertEqual(validate(a), [])
        shared["risk_id"] = "R-001"
        self.assertTrue(any("non entrambi" in e for e in validate(a)))
        shared.pop("risk_id"); shared["risk_ids"] = ["R-001"]
        self.assertTrue(any("almeno due rischi distinti" in e for e in validate(a)))
        shared["risk_ids"] = ["R-001", "R-009"]
        self.assertTrue(any("rischi inesistenti" in e for e in validate(a)))

    def test_alternative_quotes_are_not_a_conflict(self):
        a = sample(); c = tr(a, "T-03")["cost"]
        c["quotes"] = [{"value": 3000, "unit": "EUR", "status": "VERIFICATO", "source": copy.deepcopy(DOC_A), "note": None},
                       {"value": 4200, "unit": "EUR", "status": "VERIFICATO", "source": copy.deepcopy(DOC_B), "note": None}]
        self.assertEqual(validate(a), [])
        c.update(value=3000, unit="EUR", status="VERIFICATO", source=copy.deepcopy(DOC_A))
        self.assertTrue(any("value è null e lo stato MANCANTE" in e for e in validate(a)))
        a = sample(); tr(a, "T-03")["cost"]["quotes"] = [{"value": 3000, "unit": "EUR", "status": "VERIFICATO",
                                                         "source": copy.deepcopy(DOC_A), "note": None}]
        self.assertTrue(any("almeno due offerte" in e for e in validate(a)))

    def test_third_party_source_is_still_a_user_declaration(self):
        a = sample(); c = tr(a, "T-03")["cost"]
        src = dict(MSG, reported_by="Agente assicurativo, secondo l'utente")
        c.update(value=3000, unit="EUR", status="DICHIARATO", source=src)
        self.assertEqual(validate(a), [])
        c["status"] = "VERIFICATO"
        self.assertTrue(any("VERIFICATO richiede un documento esaminato" in e for e in validate(a)))


class NotApplicableOption(unittest.TestCase):
    def test_cost_and_effect_inherit_the_source_of_a_not_applicable_option(self):
        a = sample(); t = tr(a, "T-06")
        t.update(status="NON_APPLICABILE", source=copy.deepcopy(MSG))
        t["cost"].update(status="NON_APPLICABILE", note=None); t["expected_effect"].update(status="NON_APPLICABILE")
        self.assertEqual(validate(a), [])
        t["source"] = None
        self.assertTrue(any("NON_APPLICABILE cita la dichiarazione" in e for e in validate(a)))
