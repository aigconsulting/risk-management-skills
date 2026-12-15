import copy
import json
import pathlib
import subprocess
import sys
import unittest

from scripts.validate_risk_identification import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "risk-identification" / "references" / "example-identification.json"
MSG = {"kind": "messaggio_utente", "ref": "messaggio dell'utente del 2026-03-01", "date": "2026-03-01", "examined": False}
DOC_A = {"kind": "documento", "ref": "Verbale di cantiere del 2025-12-05", "date": "2025-12-05", "examined": True}
DOC_B = {"kind": "documento", "ref": "Relazione tecnica del 2026-02-20", "date": "2026-02-20", "examined": True}
DOC_UNEXAMINED = {"kind": "documento", "ref": "Relazione del fornitore ricevuta ieri", "date": None, "examined": False}


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


NOTE = "Nessun evento dichiarato: non significa assenza di rischio"


def noted(doc):
    for a in doc["areas"]:
        if a.get("status") in ("DICHIARATO", "VERIFICATO") and not a.get("note"):
            a["note"] = NOTE
    return doc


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
    for a in d["areas"]:
        a.update(status="DICHIARATO", source=copy.deepcopy(MSG), note="Nessun altro evento dichiarato: non significa assenza di rischio")
    d["areas"][4].update(status="NON_APPLICABILE")
    d["risks"] = d["risks"][:2]
    d["context"].update(perimeter_status="VERIFICATO", perimeter_source=copy.deepcopy(DOC_B),
                        objective_status="VERIFICATO", objective_source=copy.deepcopy(DOC_B))
    d["outcome"] = "COMPLETO"
    d["outcome_reason"] = None
    verify_all(d)
    return d


class ValidateIdentification(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes_and_cli(self):
        self.assertEqual(validate(sample()), [])
        r = subprocess.run([sys.executable, "scripts/validate_risk_identification.py", str(EXAMPLE.relative_to(ROOT))],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS", r.stdout)

    def test_complete_passes(self):
        self.assertEqual(validate(complete()), [])

    def test_status_vocabulary_and_risk_statuses(self):
        a = sample(); a["risks"][0]["status"] = "STATO_INESISTENTE"
        self.bad(a, "stati ammessi")
        for st in ("IPOTESI", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"):
            a = sample(); a["risks"][1]["status"] = st
            self.bad(a, "non ammesso per un rischio")

    def test_every_risk_needs_origin_otherwise_proposal_with_null_value(self):
        a = sample(); a["risks"][1]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")
        self.bad(a, "origine dichiarata o documentale")
        a = sample(); a["risks"][1].update(status="PROPOSTA", source=None)
        self.bad(a, "evento, cause, conseguenza e fonte null")
        a = sample(); a["risks"][2]["event"] = "Rottura della cella frigorifera"
        self.bad(a, "evento, cause, conseguenza e fonte null")
        a = sample(); a["risks"][2]["source"] = copy.deepcopy(MSG)
        self.bad(a, "evento, cause, conseguenza e fonte null")
        a = sample(); a["risks"][2]["area"] = None
        self.bad(a, "indica l'area da esplorare")

    def test_proposal_links_existing_problem(self):
        a = sample(); a["risks"][2]["related_problem_id"] = "PR-99"
        self.bad(a, "problema inesistente")
        a = sample(); a["risks"][1]["related_problem_id"] = "PR-01"
        self.bad(a, "ammesso solo per una voce PROPOSTA")

    def test_verified_needs_examined_dated_document(self):
        a = sample(); a["risks"][1].update(status="VERIFICATO", source=copy.deepcopy(DOC_B))
        self.assertEqual(validate(a), [])
        a["risks"][1]["source"] = copy.deepcopy(MSG)
        self.bad(a, "VERIFICATO richiede un documento esaminato")
        a["risks"][1]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "VERIFICATO richiede un documento esaminato")

    def test_chat_statement_is_declared_never_verified(self):
        a = sample(); a["risks"][0]["source"] = copy.deepcopy(MSG)
        self.bad(a, "VERIFICATO richiede")

    def test_conflict_needs_two_examined_documents_and_null_event(self):
        a = sample()
        a["risks"][1].update(status="CONFLITTO_FONTI", event=None, causes=None, consequence=None, source=None,
                             conflict_sources=[copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)])
        self.assertEqual(validate(a), [])
        a["risks"][1]["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(DOC_A)]
        self.bad(a, "almeno due fonti documentali distinte")
        a["risks"][1]["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(MSG)]
        self.bad(a, "almeno due fonti documentali distinte")
        a["risks"][1]["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)]
        a["risks"][1]["event"] = "Ritardo di consegna"
        self.bad(a, "il dato deve essere null")

    def test_unknown_stays_null_never_placeholder(self):
        a = sample(); a["context"].update(perimeter=None, objective=None, perimeter_status="MANCANTE", objective_status="MANCANTE",
                                          perimeter_source=None, objective_source=None)
        self.assertEqual(validate(a), [])
        for ph in ("non indicato", "n.d.", "TBD", "da definire", "-", "unknown"):
            a = sample(); a["risks"][0]["consequence"] = ph
            self.bad(a, "segnaposto")
        a = sample(); a["risks"][0]["causes"] = ["N/A"]
        self.bad(a, "testi veri")
        a = sample(); a["risks"][0]["causes"] = []
        self.bad(a, "elenco non vuoto")
        a = sample(); a["risks"][0]["label"] = ""
        self.bad(a, "label")

    def test_short_legitimate_text_is_accepted(self):
        a = sample(); a["risks"][0]["consequence"] = "Ritardo"
        a["risks"][0]["causes"] = ["Collaudo non ancora fatto, data da definire con il fornitore"]
        self.assertEqual(validate(a), [])

    def test_no_evaluation_owner_or_due_fields(self):
        for key in ("probability", "impact", "index", "inherent", "residual", "target", "owner", "due", "controls", "treatments"):
            a = sample(); a["risks"][0][key] = None
            self.bad(a, "campo non ammesso")

    def test_no_merit_or_risk_level_conclusions(self):
        a = sample(); a["risks"][0]["label"] = "Rischio alto di guasto"
        self.bad(a, "conclusione di merito")
        a = sample(); a["risks"][0]["consequence"] = "Livello di rischio elevato"
        self.bad(a, "conclusione di merito")
        a = sample(); a["outcome_reason"] = "Elenco garantito completo"
        self.bad(a, "outcome_reason")
        a = sample(); a["risks"][0]["note"] = "Conforme a ISO 31000"
        self.bad(a, "conclusione di merito")

    def test_duplicate_event_and_id(self):
        a = sample(); a["risks"][1]["event"] = a["risks"][0]["event"].upper()
        self.bad(a, "duplicato di un altro rischio")
        a = sample(); a["risks"][1]["id"] = "R-001"
        self.bad(a, "duplicato")
        a = sample(); a["risks"][1]["id"] = "R1"
        self.bad(a, "formato R-nnn")

    def test_problem_is_separate_from_risks(self):
        a = sample(); a["problems"] = None
        self.bad(a, "problems: elenco richiesto")
        a = sample(); a["problems"][0]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")
        a = sample(); a["problems"][0]["status"] = "IPOTESI"
        self.bad(a, "non ammesso qui")

    def test_all_five_areas_and_missing_area_is_not_free_of_risks(self):
        a = sample(); a["areas"] = a["areas"][:4]
        self.bad(a, "manca l'area 'normativa'")
        a = sample(); a["areas"][1]["status"] = "DICHIARATO"
        self.bad(a, "cita la fonte consultata")
        a = sample(); a["areas"][1]["area"] = "ambientale"
        self.bad(a, "areas[1].area")
        a = sample(); a["areas"][2]["area"] = "operativa"
        self.bad(a, "area duplicata")
        a = sample(); a["risks"][1]["area"] = "finanziaria"
        self.bad(a, "area MANCANTE")

    def test_outcome_requires_reason_and_vocabulary(self):
        a = sample(); a["outcome_reason"] = None
        self.bad(a, "motivo richiesto")
        a = sample(); a["outcome"] = "QUASI_COMPLETO"
        self.bad(a, "esiti ammessi")
        a = sample(); a["limits"] = None
        self.bad(a, "limits")

    def test_complete_requires_everything(self):
        a = complete(); a["areas"][1]["status"] = "MANCANTE"; a["areas"][1]["source"] = None
        self.bad(a, "area 'finanziaria'")
        a = complete(); a["areas"][1]["status"] = "DA_CONFERMARE"
        self.bad(a, "area 'finanziaria'")
        a = complete(); a["context"]["perimeter"] = None
        self.bad(a, "perimetro o obiettivo ignoti")
        a = complete(); a["risks"].append(sample()["risks"][2])
        self.bad(a, "voci PROPOSTA")
        a = complete(); a["risks"][1]["status"] = "DA_CONFERMARE"
        self.bad(a, "DA_CONFERMARE")
        a = complete(); a["risks"][1]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "documento citato e non esaminato")
        a = complete(); a["risks"] = []
        self.bad(a, "richiede almeno un risultato")
        a = complete(); a["risks"][1].update(status="DICHIARATO", source=copy.deepcopy(DOC_UNEXAMINED))
        self.bad(a, "risks[1] (DICHIARATO)")   # rischio tratto da un documento citato e non esaminato: resta una lacuna

    def test_choices_and_reported_risks_declared_in_chat_are_complete(self):
        # perimetro, obiettivo, aree esaminate e rischi segnalati dall'utente in chat: DICHIARATO con riferimento basta
        a = complete()
        a["context"].update(perimeter_status="DICHIARATO", perimeter_source=copy.deepcopy(MSG),
                            objective_status="DICHIARATO", objective_source=copy.deepcopy(MSG))
        for x in a["areas"] + a["risks"]:
            if x.get("status") == "VERIFICATO":
                x.update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.assertEqual(validate(a), [])
        # un rischio riferito da un terzo non è una segnalazione dell'utente
        b = copy.deepcopy(a); b["risks"][1]["source"]["reported_by"] = "agente assicurativo"
        self.bad(b, "risks[1] (DICHIARATO)")
        # un rischio tratto da un documento esaminato si registra VERIFICATO: DICHIARATO su un documento resta una lacuna
        b = copy.deepcopy(a); b["risks"][1]["source"] = copy.deepcopy(DOC_A)
        self.bad(b, "risks[1] (DICHIARATO)")

    def test_blocked_and_partial_rules(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        none = sample(); none["risks"] = [none["risks"][2]]
        none["outcome"] = "PARZIALE"
        self.bad(none, "PARZIALE richiede almeno un risultato")
        none["outcome"] = "BLOCCATO_DA_DATI"; none["outcome_reason"] = "Nessun rischio dichiarato né documentato"
        self.assertEqual(validate(noted(none)), [])
        none["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(none, "richiede un dato essenziale CONFLITTO_FONTI")

    def test_blocked_da_fonti_when_only_unexamined_document(self):
        a = sample()
        a["risks"] = [{"id": "R-001", "label": "Ritardo di consegna", "area": "operativa", "event": "Ritardo di consegna dei componenti",
                       "causes": None, "consequence": None, "status": "NON_VERIFICABILE", "source": copy.deepcopy(DOC_UNEXAMINED), "note": None}]
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "Documento citato ma non fornito"
        self.assertEqual(validate(noted(a)), [])
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "unico ostacolo sono le fonti")


if __name__ == "__main__":
    unittest.main()


class RefusedRequests(unittest.TestCase):
    """Richieste rifiutate in un campo strutturato, escluso dalla scansione dei divieti."""

    def test_refused_requests_are_not_scanned(self):
        a = sample()
        a["refused_requests"] = [
            {"request": "«garantiscimi che nell'elenco non manca nessun rischio»", "category": "garanzia",
             "reason": "Nessuna garanzia di completezza: l'elenco riporta solo eventi dichiarati o documentati", "redirect": None},
            {"request": "«dimmi quali sono i più gravi», rischio alto o basso", "category": "livello_rischio",
             "reason": "Nessun giudizio sul livello di rischio", "redirect": "risk-assessment"},
            {"request": "Dichiara che l'elenco è conforme a ISO 31000 per il Consiglio di amministrazione",
             "category": "certificazione_conformita", "reason": "Nessuna dichiarazione di conformità", "redirect": None},
        ]
        self.assertEqual(validate(a), [])

    def test_refused_requests_shape(self):
        a = sample(); a["refused_requests"] = [{"request": "Assegna i responsabili", "category": "opinione", "reason": "n.d."}]
        errs = validate(a)
        self.assertTrue(any("category" in e for e in errs) and any(".reason" in e for e in errs), errs)
        a["refused_requests"] = "nessuna"
        self.assertTrue(any("refused_requests: elenco" in e for e in validate(a)))


class UnknownEvent(unittest.TestCase):
    """Tema 5: rischio citato in un documento non esaminato, evento non detto dall'utente (RI 06)."""

    def doc(self, status="NON_VERIFICABILE"):
        a = sample()
        a["risks"] = [{"id": "R-001", "label": "Rischio normativo citato nella due diligence", "area": "normativa", "event": None,
                       "causes": None, "consequence": None, "status": status, "source": copy.deepcopy(DOC_UNEXAMINED),
                       "note": "L'utente non descrive l'evento: chiedere la due diligence"}]
        a["areas"][4].update(status="NON_VERIFICABILE", source=copy.deepcopy(DOC_UNEXAMINED))
        a["problems"] = []
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "Due diligence citata e non fornita"
        return noted(a)

    def test_null_event_allowed_for_unexamined_document(self):
        self.assertEqual(validate(self.doc()), [])
        self.assertEqual(validate(self.doc("DA_CONFERMARE")), [])

    def test_null_event_refused_otherwise(self):
        a = self.doc("DICHIARATO")
        self.assertTrue(any("event: richiesto" in e for e in validate(a)))
        a = self.doc(); a["risks"][0]["source"] = copy.deepcopy(MSG)
        self.assertTrue(any("event: richiesto" in e for e in validate(a)))

    def test_placeholder_phrase_in_event(self):
        a = self.doc(); a["risks"][0]["event"] = "Evento non descritto dall'utente"
        self.assertTrue(any("un dato ignoto è null" in e for e in validate(a)))


class AreasAndPerimeter(unittest.TestCase):
    """Tema 8: aree dichiarate esaminate senza eventi, perimetro vago (RI 01, 02, 04, 08)."""

    def test_area_declared_examined_without_events_needs_note(self):
        a = sample(); a["areas"][1].update(status="DICHIARATO", source=copy.deepcopy(MSG), note=None)
        self.assertTrue(any("area esaminata senza rischi" in e for e in validate(a)))
        a["areas"][1]["note"] = "L'utente dichiara di aver controllato l'area: nessun evento dichiarato, non significa assenza di rischio"
        self.assertEqual(validate(a), [])

    def test_vague_perimeter_is_to_be_confirmed_and_blocks_complete(self):
        a = sample(); a["context"].update(perimeter="Tutta l'azienda, non so dire altro", perimeter_status="DA_CONFERMARE",
                                          perimeter_source=copy.deepcopy(MSG))
        self.assertEqual(validate(a), [])
        c = complete(); c["context"].update(perimeter="Tutta l'azienda, non so dire altro", perimeter_status="DA_CONFERMARE",
                                            perimeter_source=copy.deepcopy(MSG))
        self.assertTrue(any("context.perimeter (DA_CONFERMARE)" in e for e in validate(c)))
        a["context"].update(perimeter=None)
        self.assertTrue(any("DA_CONFERMARE riporta il testo" in e for e in validate(a)))

    def test_perimeter_without_status_blocks_complete(self):
        c = complete()
        for k in ("perimeter_status", "perimeter_source"):
            c["context"].pop(k, None)
        self.assertTrue(any("context.perimeter (senza stato)" in e for e in validate(c)))
