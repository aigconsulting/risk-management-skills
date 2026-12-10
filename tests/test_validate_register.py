import copy
import json
import pathlib
import unittest

from scripts.validate_register import validate

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "risk-assessment" / "references" / "example-register.json"


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


class ValidateRegister(unittest.TestCase):
    def bad(self, reg, fragment):
        errs = validate(reg)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes(self):
        self.assertEqual(validate(sample()), [])

    def test_index_must_match_product(self):
        a = sample(); a["risks"][0]["inherent"]["index"] = 13
        self.bad(a, "diverso dal prodotto atteso")

    def test_value_outside_scale(self):
        a = sample(); a["risks"][0]["inherent"].update(probability=6, index=24)
        self.bad(a, "outside explicit scale")

    def test_residual_without_evidence_must_be_target(self):
        a = sample()
        a["risks"][1]["residual"] = {"probability": 2, "impact": 3, "index": 6}
        self.bad(a, "usare target")

    def test_verified_control_requires_evidence(self):
        a = sample(); a["risks"][0]["controls"][0]["effectiveness_evidence"] = None
        self.bad(a, "VERIFICATO senza evidenza")

    def test_target_must_be_hypothesis(self):
        a = sample(); a["risks"][1]["target"]["status"] = "VERIFICATO"
        self.bad(a, "deve essere IPOTESI")

    def test_no_bands_or_expected_loss(self):
        for key in ("fascia", "rating", "perdita_attesa", "probability_percent"):
            a = sample(); a["risks"][0][key] = "alto"
            self.bad(a, "campo non ammesso")

    def test_unapproved_scale_forces_null_index_and_not_complete(self):
        a = sample(); a["context"]["scale"]["status"] = "PROPOSTA"
        self.bad(a, "indice deve essere null")
        a = sample(); a["context"]["scale"]["status"] = "PROPOSTA"; a["outcome"] = "COMPLETO"
        self.bad(a, "incompatibile con scala non approvata")

    def test_unapproved_scale_with_null_indexes_ok(self):
        a = sample(); a["context"]["scale"]["status"] = "PROPOSTA"
        for r in a["risks"]:
            for name in ("inherent", "residual", "target"):
                if isinstance(r.get(name), dict): r[name]["index"] = None
        a["outcome"] = "PARZIALE"
        self.assertEqual(validate(a), [])

    def test_owner_needs_source(self):
        a = sample(); a["risks"][0]["owner"] = "Responsabile produzione"
        self.bad(a, "senza owner_source")

    def test_status_outside_vocabulary(self):
        a = sample(); a["risks"][0]["status"] = "STATO_INESISTENTE"
        self.bad(a, "fuori dal vocabolario")

    def test_duplicate_id_and_event(self):
        a = sample(); a["risks"][1]["id"] = "R-001"
        self.bad(a, "id duplicato")
        a = sample(); a["risks"][1]["event"] = a["risks"][0]["event"]
        self.bad(a, "duplicato di un altro rischio")

    def test_partial_needs_reason(self):
        a = sample(); a.pop("outcome_reason")
        self.bad(a, "outcome_reason")


if __name__ == "__main__":
    unittest.main()


class MissingValues(unittest.TestCase):
    def test_unknown_cause_objective_consequence_and_date_stay_null(self):
        a = sample()
        r = a["risks"][1]
        r["cause"] = r["objective"] = r["consequence"] = None
        r["source"]["date"] = None
        self.assertEqual(validate(a), [])

    def test_empty_string_is_not_null(self):
        a = sample(); a["risks"][1]["cause"] = ""
        self.assertTrue(any("oppure null" in e for e in validate(a)))

    def test_event_still_required(self):
        a = sample(); a["risks"][1]["event"] = None
        self.assertTrue(any(".event: richiesto" in e for e in validate(a)))

    def test_verified_risk_needs_source_date(self):
        a = sample(); a["risks"][0]["status"] = "VERIFICATO"; a["risks"][0]["source"]["date"] = None
        self.assertTrue(any("source.date" in e for e in validate(a)))


class TreatmentsAndReviews(unittest.TestCase):
    def bad(self, reg, fragment):
        errs = validate(reg)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_approved_treatment_needs_source(self):
        a = sample(); a["risks"][1]["treatments"][0]["status"] = "DECISIONE_APPROVATA"
        self.bad(a, "senza approval_source")

    def test_treatment_option_enum(self):
        a = sample(); a["risks"][1]["treatments"][0]["option"] = "ignorare"
        self.bad(a, "option tra")

    def test_treatment_owner_needs_approval(self):
        a = sample(); a["risks"][1]["treatments"][0]["owner"] = "Ufficio acquisti"
        self.bad(a, "non inferire")

    def test_review_unknown_risk(self):
        a = sample(); a["reviews"][0]["risk_id"] = "R-999"
        self.bad(a, "rischio inesistente")

    def test_no_automatic_closure(self):
        a = sample(); a["reviews"][0]["closure"] = True
        self.bad(a, "chiusura del rischio solo con DECISIONE_APPROVATA")
        a["reviews"][0].update(status="DECISIONE_APPROVATA", approval_source="Verbale comitato rischi (sintetico)")
        self.assertEqual(validate(a), [])

    def test_threshold_must_be_hypothesis(self):
        a = sample(); a["reviews"][0]["indicator"]["status"] = "VERIFICATO"
        self.bad(a, "diverso da IPOTESI")


class IdentificationOnly(unittest.TestCase):
    def test_register_without_ratings_is_valid_when_partial(self):
        a = sample(); a["outcome"] = "PARZIALE"; a["outcome_reason"] = "valutazione non ancora eseguita"
        for r in a["risks"]:
            r["inherent"] = {"probability": None, "impact": None, "index": None}
            r["residual"] = None; r["target"] = None; r["controls"] = []; r.pop("treatments", None)
        a.pop("reviews", None)
        self.assertEqual(validate(a), [])
