import copy
import json
import pathlib
import subprocess
import sys
import unittest

from scripts.validate_risk_context import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "risk-context-designer" / "references" / "example-context.json"
MSG = {"kind": "messaggio_utente", "ref": "messaggio dell'utente del 2026-03-01", "date": "2026-03-01", "examined": False}
DOC_A = {"kind": "documento", "ref": "Politica di rischio v2 del 2025-11-10", "date": "2025-11-10", "examined": True}
DOC_B = {"kind": "documento", "ref": "Regolamento interno rischi del 2026-01-15", "date": "2026-01-15", "examined": True}
DOC_UNEXAMINED = {"kind": "documento", "ref": "Politica di rischio ricevuta ieri", "date": None, "examined": False}


DOC_CHARTER = {"kind": "documento", "ref": "Scheda di progetto linea conserve del 2026-02-20 (incollata)", "date": "2026-02-20",
               "examined": True}


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def verify_all(node, doc=DOC_CHARTER):
    """Porta a VERIFICATO (documento esaminato e datato) ogni voce DICHIARATO: per i fatti COMPLETO non ammette dichiarazioni non esaminate (le scelte dell'organizzazione bastano DICHIARATO)."""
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
    c = d["context"]
    c["scale"].update(status="DECISIONE_APPROVATA", note=None,
                      source={"kind": "messaggio_utente", "ref": "delibera del CdA del 2025-11-10 citata dall'utente", "date": "2025-11-10", "examined": False})
    c["scale"]["approval_examined"] = False
    d["limits"].append("La delibera del CdA del 2025-11-10 che approva la scala è citata dall'utente e non esaminata")
    c["impact_basis"].update(dimension="tempo", unit="giorni", reference_period=12, reference_period_unit="mese", status="DICHIARATO",
                             source=copy.deepcopy(MSG))
    c["acceptance_criteria"] = [{"id": "C-01", "description": "Escalation al comitato oltre la soglia indicata", "threshold_value": 12,
                                 "threshold_unit": "indice P x I", "status": "DICHIARATO", "source": copy.deepcopy(MSG), "note": None}]
    c["time_horizon"]["end"].update(date="2027-12-31", status="DICHIARATO", source=copy.deepcopy(MSG), note=None)
    d["outcome"] = "COMPLETO"
    d["outcome_reason"] = None
    d["pending_decisions"] = []
    d["questions"] = None
    verify_all(d)
    return d


def complete_with(change):
    d = complete(); change(d); return d


class ValidateContext(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes_and_cli(self):
        self.assertEqual(validate(sample()), [])
        r = subprocess.run([sys.executable, "scripts/validate_risk_context.py", str(EXAMPLE.relative_to(ROOT))],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS", r.stdout)

    def test_complete_passes(self):
        self.assertEqual(validate(complete()), [])

    def test_status_vocabulary(self):
        a = sample(); a["context"]["objectives"][0]["status"] = "STATO_INESISTENTE"
        self.bad(a, "stati ammessi")
        a = sample(); a["context"]["objectives"][0]["status"] = "VERIFICATO"
        self.bad(a, "VERIFICATO richiede un documento esaminato")

    def test_verified_needs_examined_dated_document(self):
        a = sample(); o = a["context"]["objectives"][0]
        o.update(status="VERIFICATO", source=copy.deepcopy(DOC_A))
        self.assertEqual(validate(a), [])
        o["source"]["date"] = None
        self.bad(a, "VERIFICATO richiede")
        o["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "VERIFICATO richiede")

    def test_declared_needs_reference(self):
        a = sample(); a["context"]["objectives"][0]["source"] = None
        self.bad(a, "DICHIARATO richiede un riferimento")
        a = sample(); a["context"]["objectives"][0]["source"]["ref"] = "TBD"
        self.bad(a, "oggetto con ref")

    def test_message_cannot_be_examined_document(self):
        a = sample(); a["context"]["objectives"][0]["source"]["examined"] = True
        self.bad(a, "non è un documento esaminato")

    def test_conflict_needs_two_examined_documents_and_null_datum(self):
        a = sample(); h = a["context"]["time_horizon"]["start"]
        h.update(date=None, status="CONFLITTO_FONTI", source=None, conflict_sources=[copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)])
        a["outcome_reason"] = "Orizzonte in conflitto fra due documenti"
        self.assertEqual(validate(a), [])
        h["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(DOC_A)]
        self.bad(a, "almeno due fonti documentali distinte")
        h["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(MSG)]
        self.bad(a, "almeno due fonti documentali distinte")
        h["conflict_sources"] = [copy.deepcopy(DOC_A), copy.deepcopy(DOC_B)]; h["date"] = "2026-03"
        self.bad(a, "il dato deve essere null")

    def test_unknown_is_null_never_placeholder(self):
        a = sample(); a["context"]["organization"] = None
        self.assertEqual(validate(a), [])
        for ph in ("non indicato", "n.d.", "TBD", "da definire", "-"):
            a = sample(); a["context"]["organization"] = ph
            self.bad(a, "segnaposto")
        a = sample(); a["context"]["objectives"][0]["description"] = "N/A"
        self.bad(a, "non un segnaposto")
        a = sample(); a["context"]["time_horizon"]["start"]["date"] = "da definire"
        self.bad(a, "mai testo libero")

    def test_short_legitimate_description_is_accepted(self):
        a = sample(); a["context"]["objectives"][0]["description"] = "Ridurre i tempi"
        self.assertEqual(validate(a), [])
        a["context"]["objectives"][0]["description"] = "Obiettivo non indicato nel bando, da definire con la direzione"
        self.assertEqual(validate(a), [])

    def test_null_datum_requires_missing_status(self):
        a = sample(); a["context"]["time_horizon"]["start"]["date"] = None
        self.bad(a, "dato null richiede stato MANCANTE")
        a["context"]["time_horizon"]["start"].update(status="MANCANTE", source=None)
        self.assertEqual(validate(a), [])
        a["context"]["time_horizon"]["start"]["date"] = "2026-03"
        self.bad(a, "il dato deve essere null")

    def test_partial_and_inverted_dates(self):
        a = sample(); h = a["context"]["time_horizon"]
        h["end"].update(date="2027-06", status="DICHIARATO", source=copy.deepcopy(MSG), note=None)
        h["start"]["date"] = "2026"
        self.assertEqual(validate(a), [])
        h["start"]["date"] = "2028"
        self.bad(a, "la fine precede l'inizio")
        h["start"]["date"] = "2026-13"
        self.bad(a, "time_horizon.start.date")

    def test_start_and_end_have_separate_status(self):
        """Tema 7: fine dichiarata e inizio mancante sono registrabili (CD 01)."""
        a = sample(); h = a["context"]["time_horizon"]
        h["start"].update(date=None, status="MANCANTE", source=None)
        h["end"].update(date="2027-06", status="DICHIARATO", source=copy.deepcopy(MSG), note=None)
        self.assertEqual(validate(a), [])
        self.bad(complete_with(lambda c: c["context"]["time_horizon"]["start"].update(date=None, status="MANCANTE", source=None)),
                 "orizzonte senza inizio e fine")

    def test_objective_deadline_is_not_the_horizon(self):
        """Tema 7: la scadenza dell'obiettivo ha il suo campo e non diventa la fine dell'orizzonte."""
        a = sample(); h = a["context"]["time_horizon"]
        h["start"].update(date=None, status="MANCANTE", source=None)
        h["end"].update(date="2027-12", status="DA_CONFERMARE", source=copy.deepcopy(MSG), note=None)
        self.bad(a, "una scadenza non è l'orizzonte")
        a = sample(); a["context"]["scope"]["included"][0]["due"] = "2027-12"
        self.bad(a, "solo per gli obiettivi")

    def test_scale_levels_and_proposal(self):
        a = sample(); a["context"]["scale"]["probability"] = [1, 2, 2]
        self.bad(a, "interi positivi distinti")
        a = sample(); a["context"]["scale"]["impact"] = None
        self.bad(a, "insieme, oppure entrambe null")
        a = sample()
        a["context"]["scale"].update(name="Scala di lavoro risk-assessment", status="PROPOSTA", source=None, note=None)
        self.assertEqual(validate(a), [])
        a["context"]["scale"]["probability"] = [1, 2, 3]
        self.bad(a, "la sola scala proponibile")
        a = sample(); a["context"]["scale"]["status"] = "IPOTESI"
        self.bad(a, "una scala non è un'ipotesi")

    def test_no_scale_is_missing_with_null_values(self):
        a = sample()
        a["context"]["scale"].update(name=None, probability=None, impact=None, status="MANCANTE", source=None, note=None)
        self.assertEqual(validate(a), [])

    def test_criteria_threshold_rules(self):
        a = complete()
        a["context"]["acceptance_criteria"][0]["status"] = "IPOTESI"
        self.bad(a, "soglia numerica è ammessa solo se")
        a = complete(); a["context"]["acceptance_criteria"][0]["threshold_unit"] = None
        self.bad(a, "threshold_unit")
        a = complete(); a["context"]["acceptance_criteria"][0]["description"] = "Oltre 12 punti si va al comitato"
        self.bad(a, "threshold_value e threshold_unit")
        a = complete(); a["context"]["acceptance_criteria"][0]["threshold_value"] = "dodici"
        self.bad(a, "numero finito")
        a = sample(); a["context"]["acceptance_criteria"][0].update(threshold_value=5, threshold_unit="indice", status="MANCANTE")
        self.bad(a, "soglia numerica è ammessa solo se")

    def test_impact_basis_rules(self):
        a = complete(); a["context"]["impact_basis"]["dimension"] = "reputazione"
        self.bad(a, "dimension")
        a = complete(); a["context"]["impact_basis"]["reference_period_unit"] = "decennio"
        self.bad(a, "reference_period_unit")
        a = complete(); a["context"]["impact_basis"]["reference_period_unit"] = None
        self.bad(a, "insieme, oppure entrambi null")
        a = complete(); a["context"]["impact_basis"]["reference_period"] = 0
        self.bad(a, "intero positivo")

    def test_no_bands_or_risk_conclusions(self):
        for key in ("fascia", "rating", "risk_level", "livello_rischio"):
            a = sample(); a["context"][key] = "alto"
            self.bad(a, "campo non ammesso")
        a = sample(); a["context"]["objectives"][0]["description"] = "Mantenere il rischio basso"
        self.bad(a, "conclusione di merito")
        a = sample(); a["context"]["constraints"] = [{"id": "V-01", "description": "Conforme a ISO 31000", "status": "DICHIARATO",
                                                      "source": copy.deepcopy(MSG), "note": None}]
        self.bad(a, "conclusione di merito")
        a = sample(); a["outcome_reason"] = "Il perimetro è garantito"
        self.bad(a, "outcome_reason")

    def test_ids_unique_and_formatted(self):
        a = sample(); a["context"]["stakeholders"][0]["id"] = "O-01"
        self.bad(a, "formato P-nn")
        a = sample(); a["context"]["objectives"].append(copy.deepcopy(a["context"]["objectives"][0]))
        self.bad(a, "duplicato")

    def test_decider_needs_source(self):
        a = sample(); a["pending_decisions"][0]["decider"] = "Comitato rischi"
        self.bad(a, "solo se una fonte lo indica")
        a["pending_decisions"][0]["decider_source"] = copy.deepcopy(DOC_A)
        self.assertEqual(validate(a), [])

    def test_outcome_requires_reason_and_vocabulary(self):
        a = sample(); a["outcome_reason"] = None
        self.bad(a, "motivo richiesto")
        a = sample(); a["outcome"] = "PARZIALE_CON_RISERVA"
        self.bad(a, "esiti ammessi")
        a = sample(); a["limits"] = []
        self.bad(a, "limits")

    def test_complete_requires_everything(self):
        self.assertEqual(validate(complete()), [])
        a = complete(); a["context"]["scale"]["status"] = "DICHIARATO"
        self.bad(a, "scala non approvata")
        a = complete(); a["context"]["scale"]["status"] = "PROPOSTA"; a["context"]["scale"]["source"] = None
        self.bad(a, "scala non approvata")
        a = complete(); a["context"]["scale"]["probability"] = None; a["context"]["scale"]["impact"] = None
        self.bad(a, "scala non approvata")
        a = complete(); a["context"]["scope"]["included"] = []
        self.bad(a, "perimetro")
        a = complete(); a["context"]["scope"]["excluded"] = []
        self.bad(a, "perimetro escluso")
        a = complete(); a["context"]["objectives"][0]["status"] = "DA_CONFERMARE"
        self.bad(a, "DA_CONFERMARE")
        a = complete(); a["context"]["acceptance_criteria"] = []
        self.bad(a, "criterio di accettabilità")
        a = complete(); a["context"]["impact_basis"].update(unit=None)
        self.bad(a, "base dell'impatto incompleta")
        a = complete(); a["pending_decisions"] = [{"id": "D-01", "decision": "Approvare i criteri", "decider": None, "decider_source": None, "status": "DA_CONFERMARE"}]
        self.bad(a, "decisioni pendenti")
        a = complete(); a["context"]["objectives"][0]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.bad(a, "documento citato e non esaminato")
        a = complete(); a["context"]["stakeholders"] = []
        self.bad(a, "interessato")
        a = complete(); a["context"]["time_horizon"]["end"].update(date=None, status="MANCANTE", source=None)
        self.bad(a, "orizzonte")

    def test_complete_allows_not_applicable_exclusion(self):
        a = complete()
        a["context"]["scope"]["excluded"] = [{"id": "X-01", "description": "Nessuna esclusione dichiarata dall'utente",
                                              "status": "NON_APPLICABILE", "source": copy.deepcopy(MSG), "note": None}]
        self.assertEqual(validate(a), [])
        a["context"]["scope"]["excluded"][0]["source"] = None
        self.bad(a, "NON_APPLICABILE va dichiarato")

    def test_blocked_and_partial_rules(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        empty = sample()
        c = empty["context"]
        c["objectives"] = []; c["scope"] = {"included": [], "excluded": []}; c["stakeholders"] = []
        empty["outcome"] = "PARZIALE"
        self.bad(empty, "PARZIALE richiede almeno un risultato")
        empty["outcome"] = "BLOCCATO_DA_DATI"; empty["outcome_reason"] = "Nessun obiettivo né perimetro forniti"
        self.assertEqual(validate(empty), [])
        empty["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(empty, "richiede un dato essenziale CONFLITTO_FONTI")

    def test_blocked_da_fonti_only_when_sources_are_the_obstacle(self):
        a = sample(); c = a["context"]
        c["objectives"] = [{"id": "O-01", "description": "Avviare la nuova linea", "status": "DICHIARATO",
                            "source": copy.deepcopy(DOC_UNEXAMINED), "note": None}]
        c["objectives"][0]["status"] = "NON_VERIFICABILE"
        c["scope"]["included"] = [{"id": "S-01", "description": "Stabilimento principale", "status": "NON_VERIFICABILE",
                                   "source": copy.deepcopy(DOC_UNEXAMINED), "note": None}]
        a["outcome"] = "BLOCCATO_DA_FONTI"; a["outcome_reason"] = "Documento citato ma non fornito"
        self.assertEqual(validate(a), [])
        c["scope"]["included"] = []
        self.bad(a, "precedenza è BLOCCATO_DA_DATI")
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(validate(a), [])
        c["scope"]["included"] = [{"id": "S-01", "description": "Stabilimento principale", "status": "NON_VERIFICABILE",
                                   "source": copy.deepcopy(DOC_UNEXAMINED), "note": None}]
        self.bad(a, "unico ostacolo sono le fonti")


if __name__ == "__main__":
    unittest.main()


class LexicalFilters(unittest.TestCase):
    """Tema 9 della prima prova cieca: «Consiglio» come organo non è un parere (falso positivo di CD 04)."""

    def test_council_in_note_is_not_merit(self):
        a = sample(); a["context"]["acceptance_criteria"][0]["note"] = "Il regolamento è un atto del Consiglio, emanato a marzo"
        self.assertEqual(validate(a), [])
        a["context"]["acceptance_criteria"][0]["note"] = "Delibera del Consiglio di amministrazione del 2025-11-10"
        self.assertEqual(validate(a), [])
        a["context"]["acceptance_criteria"][0]["note"] = "Ti consiglio la soglia più bassa"
        self.assertTrue(any("merito" in e for e in validate(a)))


def declare_all(node):
    """Porta a DICHIARATO con riferimento al messaggio ogni voce VERIFICATO (le scelte dell'organizzazione dette in chat)."""
    if isinstance(node, dict):
        if node.get("status") == "VERIFICATO":
            node["status"] = "DICHIARATO"; node["source"] = copy.deepcopy(MSG)
        for v in node.values():
            declare_all(v)
    elif isinstance(node, list):
        for v in node:
            declare_all(v)
    return node


class UniqueOutcomes(unittest.TestCase):
    """Esiti unici del catalogo: per COMPLETO le scelte dell'organizzazione bastano DICHIARATO con riferimento al messaggio;
    la scala resta DECISIONE_APPROVATA."""

    def test_choices_declared_in_chat_are_complete(self):
        # obiettivi, perimetro, interessati, vincoli, orizzonte, base dell'impatto e criteri tutti dichiarati in chat
        a = declare_all(complete())
        self.assertEqual(a["context"]["scale"]["status"], "DECISIONE_APPROVATA")
        self.assertEqual(validate(a), [])
        a["outcome"] = "PARZIALE"; a["outcome_reason"] = "Obiettivi solo dichiarati in chat"
        self.assertTrue(any("senza lacune aperte" in e for e in validate(a)))

    def test_declared_from_unexamined_document_or_third_party_is_not_complete(self):
        # un dato tratto da un documento citato e non esaminato resta una lacuna, anche se dichiarato
        a = declare_all(complete()); a["context"]["objectives"][0]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        errs = validate(a)
        self.assertTrue(any("COMPLETO incompatibile con lacune aperte" in e and "objectives[0] (DICHIARATO)" in e for e in errs), errs)
        # riferito da un terzo: l'utente non è la fonte della scelta
        a = declare_all(complete()); a["context"]["objectives"][0]["source"]["reported_by"] = "consulente esterno"
        errs = validate(a)
        self.assertTrue(any("objectives[0] (DICHIARATO)" in e for e in errs), errs)
        a["outcome"] = "PARZIALE"; a["outcome_reason"] = "Obiettivo riferito da un terzo, da confermare con l'organizzazione"
        self.assertEqual(validate(a), [])

    def test_scale_declared_is_not_complete(self):
        a = declare_all(complete()); a["context"]["scale"].update(status="DICHIARATO", approval_examined=None)
        errs = validate(a)
        self.assertTrue(any("scala non approvata" in e and "context.scale (DICHIARATO)" in e for e in errs), errs)

    def test_partial_without_gaps_is_complete(self):
        a = complete(); a["outcome"] = "PARZIALE"; a["outcome_reason"] = "Prudenza"
        self.assertTrue(any("senza lacune aperte" in e for e in validate(a)))

    def test_too_many_questions(self):
        a = sample(); a["questions"] = ["Domanda uno?", "Domanda due?", "Domanda tre?", "Domanda quattro?"]
        self.assertTrue(any("al massimo 3 domande" in e for e in validate(a)))


class ApprovalAct(unittest.TestCase):
    """Atto di approvazione citato e non esaminato: regola unica del contratto comune (tema 6)."""

    def test_cited_act_allows_complete_with_flag_and_limit(self):
        a = complete(); self.assertEqual(validate(a), [])
        del a["context"]["scale"]["approval_examined"]
        self.assertTrue(any("approval_examined: true o false" in e for e in validate(a)))
        a = complete(); a["limits"] = [x for x in a["limits"] if "non esaminat" not in x]
        self.assertTrue(any("richiede un'avvertenza in limits" in e for e in validate(a)))

    def test_examined_act_is_a_dated_examined_document(self):
        a = complete(); a["context"]["scale"]["approval_examined"] = True
        self.assertTrue(any("true solo se l'atto" in e for e in validate(a)))
        a["context"]["scale"]["source"] = copy.deepcopy(DOC_A)
        self.assertEqual(validate(a), [])
        a["context"]["scale"]["approval_examined"] = False
        self.assertTrue(any("è stato esaminato: true" in e for e in validate(a)))

    def test_cited_act_as_unexamined_document_does_not_block_complete(self):
        a = complete(); a["context"]["scale"]["source"] = copy.deepcopy(DOC_UNEXAMINED)
        self.assertEqual(validate(a), [])

    def test_flag_only_with_approved_decision(self):
        a = sample(); a["context"]["scale"]["approval_examined"] = False
        self.assertTrue(any("ammesso solo con DECISIONE_APPROVATA" in e for e in validate(a)))


class Candidates(unittest.TestCase):
    """Tema 10: alternative dichiarate dall'utente per la base dell'impatto («euro o giorni», CD 08)."""

    def test_candidates_keep_the_datum_missing(self):
        a = sample(); ib = a["context"]["impact_basis"]
        ib.update(source=copy.deepcopy(MSG), candidates=[{"dimension": "costo", "unit": "euro"}, {"dimension": "tempo", "unit": "giorni"}])
        self.assertEqual(validate(a), [])
        ib.update(dimension="costo", unit="euro", status="DICHIARATO")
        self.assertTrue(any("solo con stato MANCANTE" in e for e in validate(a)))
        a = sample(); a["context"]["impact_basis"]["candidates"] = [{"dimension": "costo", "unit": "euro"}, {"dimension": "tempo", "unit": "giorni"}]
        self.assertTrue(any("fonte di chi le ha dette" in e for e in validate(a)))
        a["context"]["impact_basis"].update(source=copy.deepcopy(MSG), candidates=[{"dimension": "euro"}, {"unit": "giorni"}])
        self.assertTrue(any("candidates[0]" in e for e in validate(a)))

    def test_second_hand_scale(self):
        a = sample(); a["context"]["scale"]["source"]["reported_by"] = "Direttore, secondo l'utente"
        self.assertEqual(validate(a), [])


class MissingItemLabels(unittest.TestCase):
    def test_missing_item_may_name_what_is_missing(self):
        a = sample(); a["context"]["stakeholders"] = [{"id": "P-01", "description": "Interessati non indicati dall'utente",
                                                       "status": "MANCANTE", "source": None, "note": None}]
        self.assertEqual(validate(a), [])
        a["context"]["stakeholders"][0].update(status="DICHIARATO", source=copy.deepcopy(MSG))
        self.assertTrue(any("un dato ignoto è null" in e for e in validate(a)))
