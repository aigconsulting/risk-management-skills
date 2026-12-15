import copy
import json
import pathlib
import subprocess
import sys
import unittest

from scripts.validate_register import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "risk-assessment" / "references" / "example-register.json"
MSG = {"kind": "messaggio_utente", "ref": "messaggio dell'utente del 2026-03-01", "date": "2026-03-01", "examined": False}
DOC = {"kind": "documento", "ref": "Delibera demo del 2026-01-15 (incollata)", "date": "2026-01-15", "examined": True}


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def null_ratings(reg):
    for r in reg["risks"]:
        r["inherent"] = {"probability": None, "impact": None, "index": None, "rationale": None, "note": None}
        r["residual"] = None
        r["target"] = None
    return reg


def blocked_empty(outcome="BLOCCATO_DA_DATI"):
    a = sample()
    a["risks"] = []; a["problems"] = []; a.pop("reviews")
    a["outcome"] = outcome; a["outcome_reason"] = "Nessun rischio fornito; il testo del bando non si apre"
    return a


class Base(unittest.TestCase):
    def bad(self, reg, fragment):
        errs = validate(reg)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")


class ValidateRegister(Base):
    def test_example_passes_and_cli(self):
        self.assertEqual(validate(sample()), [])
        r = subprocess.run([sys.executable, "scripts/validate_register.py", str(EXAMPLE.relative_to(ROOT))],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS", r.stdout)

    def test_index_must_match_product(self):
        a = sample(); a["risks"][0]["inherent"]["index"] = 13
        self.bad(a, "diverso dal prodotto atteso")

    def test_value_outside_scale(self):
        a = sample(); a["risks"][0]["inherent"].update(probability=6, index=24)
        self.bad(a, "outside explicit scale")

    def test_residual_without_evidence_must_be_target(self):
        a = sample()
        a["risks"][1]["residual"] = copy.deepcopy(a["risks"][1]["target"]); a["risks"][1]["residual"].pop("status")
        self.bad(a, "usare target")

    def test_verified_control_requires_evidence_and_examined_document(self):
        a = sample(); a["risks"][0]["controls"][0]["effectiveness_evidence"] = None
        self.bad(a, "VERIFICATO senza evidenza")
        a = sample(); a["risks"][0]["controls"][0]["source"] = copy.deepcopy(MSG)
        self.bad(a, "VERIFICATO richiede un documento esaminato")

    def test_cited_evidence_is_labelled(self):
        a = sample(); a["risks"][1]["controls"][0]["effectiveness_evidence"] = "Piano di qualifica del secondo fornitore"
        self.bad(a, "citata, non")

    def test_target_must_be_hypothesis(self):
        a = sample(); a["risks"][1]["target"]["status"] = "VERIFICATO"
        self.bad(a, "deve essere IPOTESI")

    def test_no_bands_or_expected_loss(self):
        for key in ("fascia", "rating", "perdita_attesa", "probability_percent"):
            a = sample(); a["risks"][0][key] = "alto"
            self.bad(a, "campo non ammesso")

    def test_owner_needs_source(self):
        a = sample(); a["risks"][0]["owner"] = "Responsabile produzione"
        self.bad(a, "senza owner_source")

    def test_status_outside_vocabulary(self):
        a = sample(); a["risks"][0]["status"] = "STATO_INESISTENTE"
        self.bad(a, "stati ammessi")

    def test_duplicate_id_and_event(self):
        a = sample(); a["risks"][1]["id"] = "R-001"
        self.bad(a, "id duplicato")
        a = sample(); a["risks"][1]["event"] = a["risks"][0]["event"]
        self.bad(a, "duplicato di un altro rischio")

    def test_partial_needs_reason(self):
        a = sample(); a.pop("outcome_reason")
        self.bad(a, "outcome_reason")


class EmptyBlockedRegister(Base):
    """Tema 1: un registro senza rischi forniti è ammesso solo bloccato e con motivo (RA 09, 10)."""

    def test_empty_blocked_register_passes(self):
        self.assertEqual(validate(blocked_empty()), [])

    def test_empty_register_cannot_be_partial_or_complete(self):
        for out in ("PARZIALE", "COMPLETO"):
            a = blocked_empty(); a["outcome"] = out
            self.bad(a, "registro senza rischi")

    def test_empty_register_precedence_is_data(self):
        a = blocked_empty("BLOCCATO_DA_FONTI")
        self.bad(a, "BLOCCATO_DA_DATI")

    def test_empty_blocked_needs_reason(self):
        a = blocked_empty(); a["outcome_reason"] = None
        self.bad(a, "outcome_reason")


class Outcomes(Base):
    """Tema 2: esiti del registro sulle regole comuni."""

    def test_declared_risks_with_null_values_are_partial(self):
        a = null_ratings(sample()); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        a["outcome"] = "PARZIALE"
        self.assertEqual(validate(a), [])

    def test_complete_requires_no_gaps(self):
        a = sample(); a["outcome"] = "COMPLETO"; a["outcome_reason"] = None
        errs = validate(a)
        self.assertTrue(any("COMPLETO incompatibile con lacune aperte" in e for e in errs), errs)

    def test_complete_blockers(self):
        a = sample(); a["risks"] = a["risks"][:1]; a["risks"][0]["uncertainties"] = []
        a["context"]["objective_status"] = "VERIFICATO"; a["context"]["objective_source"] = copy.deepcopy(DOC)
        a["context"]["perimeter_status"] = "VERIFICATO"; a["context"]["perimeter_source"] = copy.deepcopy(DOC)
        a["context"]["declared_deadlines"] = []; a["problems"] = []; a.pop("reviews")
        a["outcome"] = "COMPLETO"; a["outcome_reason"] = None
        self.assertEqual(validate(a), [])
        b = copy.deepcopy(a); b["risks"][0]["cause"] = None
        self.bad(b, "causa o conseguenza null")
        b = copy.deepcopy(a); b["context"]["scale"]["status"] = "DICHIARATO"; b["context"]["scale"]["approval_examined"] = None
        null_ratings(b)
        self.bad(b, "scala non approvata")
        b = copy.deepcopy(a); b["risks"][0]["uncertainties"] = ["Copertura del verbale da confermare"]
        self.bad(b, "incertezze aperte")
        b = copy.deepcopy(a); b["context"]["scale"]["approval_examined"] = None
        self.bad(b, "approval_examined")
        b = copy.deepcopy(a); b["outcome"] = "PARZIALE"; b["outcome_reason"] = "Prudenza"
        self.bad(b, "senza lacune aperte")
        # il rischio da valutare fornito dall'utente in chat: DICHIARATO con riferimento basta per COMPLETO
        b = copy.deepcopy(a); b["risks"][0].update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.assertEqual(validate(b), [])
        # obiettivo e perimetro del registro dichiarati in chat sono scelte dell'organizzazione: bastano per COMPLETO
        b = copy.deepcopy(a)
        for k in ("objective", "perimeter"):
            b["context"][k] = b["context"][k] or "Avviamento linea (dato sintetico)"
            b["context"][f"{k}_status"] = "DICHIARATO"; b["context"][f"{k}_source"] = copy.deepcopy(MSG)
        self.assertEqual(validate(b), [])
        # l'evidenza di efficacia di un controllo è un fatto: un controllo DICHIARATO resta una lacuna
        b = copy.deepcopy(a); b["risks"][0]["controls"][0].update(status="DICHIARATO", source=copy.deepcopy(MSG),
                                                                    effectiveness_evidence=None)
        b["risks"][0]["residual"] = None
        self.bad(b, "controls[0] (DICHIARATO)")

    def test_only_unverifiable_risk_is_blocked_by_sources(self):
        a = null_ratings(sample()); a["risks"] = a["risks"][:1]
        r = a["risks"][0]; r["status"] = "NON_VERIFICABILE"; r["source"] = {"kind": "documento", "ref": "Registro eventi citato",
                                                                           "date": None, "examined": False}
        r["controls"] = []
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "Registro eventi citato e non fornito"
        self.assertEqual(validate(a), [])


class ScaleAndRationale(Base):
    """Tema 3 e decisione dell'utente del 2026-12-15: P e I solo con scala approvata, ogni valore motivato."""

    def test_declared_company_scale_forces_null_values(self):
        a = sample(); sc = a["context"]["scale"]
        sc.update(status="DICHIARATO", approval_examined=None)
        self.bad(a, "solo con scala DECISIONE_APPROVATA")
        self.bad(a, "indice deve essere null")
        a = null_ratings(a); a["context"]["scale"].update(status="DICHIARATO", approval_examined=None)
        self.assertEqual(validate(a), [])

    def test_proposal_only_for_working_scale_without_source(self):
        a = null_ratings(sample()); sc = a["context"]["scale"]
        sc.update(status="PROPOSTA", approval_examined=None)
        self.bad(a, "PROPOSTA non ha fonte")
        sc["source"] = None
        self.assertEqual(validate(a), [])
        sc.update(probability=[1, 2, 3, 4], impact=[1, 2, 3, 4], criteria=None)
        self.bad(a, "scala di lavoro 1-5")

    def test_scale_source_key_required(self):
        a = sample(); a["context"]["scale"].pop("source")
        self.bad(a, "context.scale.source: richiesto")

    def test_rationale_required_for_values(self):
        a = sample(); a["risks"][0]["inherent"]["rationale"] = None
        self.bad(a, "motivazione richiesta")
        a = sample(); a["risks"][0]["inherent"]["rationale"]["impact"]["facts"] = []
        self.bad(a, "fatti usati")
        a = sample(); a["risks"][0]["inherent"]["rationale"]["probability"]["source"] = None
        self.bad(a, "source: richiesta")

    def test_agent_applies_the_approved_criterion(self):
        a = sample(); a["risks"][0]["inherent"]["rationale"]["probability"]["criterion"] = "Possibile"
        self.bad(a, "criterio della scala approvata per il livello 3")
        a = sample(); a["context"]["scale"]["criteria"] = None
        self.bad(a, "senza criteri il valore lo dichiara l'utente")

    def test_third_party_values_need_who(self):
        a = sample(); a["risks"][1]["inherent"]["rationale"]["probability"]["reported_by"] = None
        self.bad(a, "reported_by")

    def test_value_not_restated_stays_null(self):
        a = sample(); t = a["risks"][1]["target"]
        t.update(impact=None, index=None); t["rationale"]["impact"] = None
        self.assertEqual(validate(a), [])

    def test_approved_scale_with_examined_act(self):
        a = sample(); a["context"]["scale"].update(source=copy.deepcopy(DOC), approval_examined=True)
        self.assertEqual(validate(a), [])


class UserDataHaveAPlace(Base):
    """Tema 4: problemi, perimetro, fonte della scala, chi ha dato i valori, scadenze dichiarate; chiavi sconosciute."""

    def test_unknown_keys_are_reported(self):
        a = sample(); a["issues"] = [{"description": "Ritardo già avvenuto"}]
        self.bad(a, "chiavi non previste ['issues']")
        a = sample(); a["context"]["purpose"] = "business plan"
        self.bad(a, "chiavi non previste ['purpose']")
        a = sample(); a["risks"][0]["assessor"] = "responsabile di magazzino"
        self.bad(a, "chiavi non previste ['assessor']")

    def test_problems_shape(self):
        a = sample(); a["problems"][0]["id"] = "P1"
        self.bad(a, "formato PR-nn")
        a = sample(); a["problems"][0]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")

    def test_declared_deadline_never_deduced(self):
        a = sample(); a["context"]["declared_deadlines"][0].update(due="entro venerdì")
        self.bad(a, "mai dedotta")
        a = sample(); a["context"]["declared_deadlines"][0].update(due=None, status="MANCANTE", source=None)
        self.bad(a, "richiesta (chi lo dice)")

    def test_vague_perimeter_keeps_text(self):
        a = sample(); a["context"].update(perimeter=None, perimeter_status="DA_CONFERMARE")
        self.bad(a, "DA_CONFERMARE riporta il testo")
        a = sample(); a["context"].update(perimeter="Tutto l'hub, non so dire altro", perimeter_status="DA_CONFERMARE")
        self.assertEqual(validate(a), [])

    def test_objective_unknown_is_null(self):
        a = sample(); a["context"].update(objective=None, objective_status="MANCANTE", objective_source=None)
        self.assertEqual(validate(a), [])


class MissingValues(Base):
    def test_unknown_cause_objective_consequence_and_date_stay_null(self):
        a = sample()
        r = a["risks"][1]
        r["cause"] = r["objective"] = r["consequence"] = None
        r["source"]["date"] = None
        self.assertEqual(validate(a), [])

    def test_empty_string_is_not_null(self):
        a = sample(); a["risks"][1]["cause"] = ""
        self.bad(a, "oppure null")

    def test_event_still_required(self):
        a = sample(); a["risks"][1]["event"] = None
        self.bad(a, ".event: richiesto")

    def test_event_placeholder_phrase(self):
        a = sample(); a["risks"][1]["event"] = "Evento non descritto: rischio indicato solo con l'identificativo R-002"
        self.bad(a, "un dato ignoto è null")

    def test_verified_risk_needs_examined_dated_document(self):
        a = sample(); a["risks"][0]["source"]["date"] = None
        self.bad(a, "VERIFICATO richiede un documento esaminato e datato")


class TreatmentsAndReviews(Base):
    def test_approved_treatment_needs_source_and_flag(self):
        a = sample(); t = a["risks"][1]["treatments"][0]; t["status"] = "DECISIONE_APPROVATA"
        self.bad(a, "senza approval_source")
        t["approval_source"] = "Verbale del comitato del 2026-02-25, citato e non esaminato"
        self.bad(a, "approval_examined: true o false")
        t["approval_examined"] = False
        self.assertEqual(validate(a), [])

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
        a["reviews"][0].update(status="DECISIONE_APPROVATA", approval_source="Verbale comitato rischi (sintetico), non esaminato",
                               approval_examined=False)
        self.assertEqual(validate(a), [])

    def test_threshold_must_be_hypothesis_and_not_placeholder(self):
        a = sample(); a["reviews"][0]["indicator"].update(threshold=10, status="VERIFICATO")
        self.bad(a, "diverso da IPOTESI")
        a = sample(); a["reviews"][0]["indicator"].update(threshold="da definire con il committente", status="IPOTESI")
        self.bad(a, "testo-segnaposto")


class IdentificationOnly(Base):
    def test_register_without_ratings_is_valid_when_partial(self):
        a = null_ratings(sample()); a["outcome"] = "PARZIALE"; a["outcome_reason"] = "valutazione non ancora eseguita"
        for r in a["risks"]:
            r["controls"] = []; r.pop("treatments", None)
        a.pop("reviews", None)
        self.assertEqual(validate(a), [])


if __name__ == "__main__":
    unittest.main()
