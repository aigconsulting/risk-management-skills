#!/usr/bin/env python3
"""Valida una scheda di contesto del rischio (obiettivi, perimetro, interessati, vincoli, scala, base dell'impatto, criteri).

Controlla forma, tracciabilità e coerenza di stati, fonti ed esiti, non la bontà del contesto.
Regole: contesto, scala e criteri sono dichiarati dall'utente o tratti da documenti esaminati, mai inventati; la sola scala
che la skill può proporre è la scala di lavoro 1-5 di risk-assessment, sempre PROPOSTA (mai approvata né COMPLETO); nessuna
fascia, soglia di accettabilità o livello di rischio inventati (una soglia numerica ha valore, unità e fonte, mai IPOTESI);
dati ignoti null (mai segnaposto né zero inventato); VERIFICATO solo con documento esaminato e datato, DICHIARATO con
riferimento, DECISIONE_APPROVATA con riferimento dell'approvazione; CONFLITTO_FONTI con almeno due fonti documentali distinte
ed esaminate e dato null; COMPLETO solo con scala approvata, perimetro, orizzonte, base dell'impatto e criteri tutti
dichiarati o verificati e nessuna decisione pendente; nessuna certificazione, parere o garanzia.
"""
import json
import os
import re
import sys

try:
    from scripts import risk_common as rc
except ImportError:  # esecuzione diretta: python3 scripts/validate_risk_context.py file.json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import risk_common as rc

PERIODS = {"anno", "semestre", "trimestre", "mese"}
DIMENSIONS = {"tempo", "costo", "qualita", "altro"}
WORKING_SCALE = [1, 2, 3, 4, 5]
ID_PREFIX = {"objectives": "O", "included": "S", "excluded": "X", "stakeholders": "P", "constraints": "V", "criteria": "C"}
FORBIDDEN = rc.FORBIDDEN_COMMON | {"risks", "inherent", "residual", "target", "treatments", "reviews", "index", "severity",
                                   "threshold_band", "risk_appetite_level"}
NUMBER_IN_TEXT = re.compile(r"\d+([.,]\d+)?\s*(%|€|euro|eur\b|giorn\w*|mes[ei]|ann[oi]|punti|k\b)", re.IGNORECASE)


def _norm(d):
    return d + ("-01" if len(d) == 7 else "-01-01" if len(d) == 4 else "")


def _items(label, items, errors, tally, ids, prefix, allow_na=True):
    """Elenco di voci {id, description, status, source, note}. Restituisce l'elenco degli stati."""
    if not isinstance(items, list):
        errors.append(f"{label}: elenco richiesto (anche vuoto)")
        return []
    out = []
    for i, it in enumerate(items):
        tag = f"{label}[{i}]"
        if not isinstance(it, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        iid = it.get("id")
        if not isinstance(iid, str) or not re.match(rf"^{prefix}-\d{{2,}}$", iid):
            errors.append(f"{tag}.id: formato {prefix}-nn")
        elif iid in ids:
            errors.append(f"{tag}.id: identificativo duplicato {iid!r}")
        else:
            ids.add(iid)
        if not rc.text(it.get("description")) or rc.placeholder(it.get("description")):
            errors.append(f"{tag}.description: testo richiesto (non un segnaposto)")
        elif rc.MERIT.search(it["description"]):
            errors.append(f"{tag}.description: nessuna conclusione di merito, certificazione o garanzia")
        st = rc.check_fact(tag, it, errors, tally)
        if st == "NON_APPLICABILE" and not allow_na:
            errors.append(f"{tag}.status: NON_APPLICABILE non ammesso qui")
        out.append(st)
    return out


def _scale(sc, errors, tally):
    """Scala di probabilità e impatto. Restituisce (stato, completa_e_approvata)."""
    if not isinstance(sc, dict):
        errors.append("context.scale: oggetto richiesto (con valori null e stato MANCANTE se non esiste)")
        return None, False
    for k in ("name", "version"):
        rc.check_text(sc, k, "context.scale", errors)
    lists_ok = True
    for k in ("probability", "impact"):
        v = sc.get(k)
        if v is None:
            lists_ok = False
        elif (not isinstance(v, list) or not v or any(type(x) is not int or x <= 0 for x in v) or len(set(v)) != len(v)
              or sorted(v) != v):
            errors.append(f"context.scale.{k}: elenco crescente di interi positivi distinti (livelli ordinali) oppure null")
            lists_ok = False
    if (sc.get("probability") is None) != (sc.get("impact") is None):
        errors.append("context.scale: probabilità e impatto insieme, oppure entrambe null")
    st = rc.check_fact("context.scale", sc, errors, tally, datum=("name", "probability", "impact"))
    if st == "PROPOSTA":
        if any(sc.get(k) is not None and sc.get(k) != WORKING_SCALE for k in ("probability", "impact")):
            errors.append("context.scale: la sola scala proponibile è la scala di lavoro 1-5 di risk-assessment; "
                          "una scala diversa è dichiarata dall'utente (nessuna scala inventata)")
        if isinstance(sc.get("source"), dict) and sc["source"].get("kind") == "documento":
            errors.append("context.scale: una scala PROPOSTA non cita un documento: se è quella dell'organizzazione, DICHIARATO o VERIFICATO")
    if st in ("IPOTESI",):
        errors.append("context.scale.status: una scala non è un'ipotesi: PROPOSTA (scala di lavoro) o dichiarata dall'utente")
    return st, (st == "DECISIONE_APPROVATA" and lists_ok)


def _impact_basis(ib, errors, tally):
    if not isinstance(ib, dict):
        errors.append("context.impact_basis: oggetto richiesto (valori null e stato MANCANTE se non definita)")
        return None, False
    dim, unit = ib.get("dimension"), ib.get("unit")
    if dim is not None and dim not in DIMENSIONS:
        errors.append(f"context.impact_basis.dimension: una tra {sorted(DIMENSIONS)} oppure null")
    if unit is not None and (not rc.text(unit) or rc.placeholder(unit)):
        errors.append("context.impact_basis.unit: testo oppure null (non un segnaposto)")
    rp, rpu = ib.get("reference_period"), ib.get("reference_period_unit")
    if rp is not None and (isinstance(rp, bool) or not isinstance(rp, int) or rp < 1):
        errors.append("context.impact_basis.reference_period: intero positivo oppure null")
    if rpu is not None and rpu not in PERIODS:
        errors.append(f"context.impact_basis.reference_period_unit: una tra {sorted(PERIODS)} oppure null")
    if (rp is None) != (rpu is None):
        errors.append("context.impact_basis: periodo di riferimento e sua unità insieme, oppure entrambi null")
    st = rc.check_fact("context.impact_basis", ib, errors, tally, datum=("dimension", "unit", "reference_period"))
    full = None not in (dim, unit, rp, rpu)
    return st, full


def _criteria(items, errors, tally, ids):
    if not isinstance(items, list):
        errors.append("context.acceptance_criteria: elenco richiesto (anche vuoto)")
        return []
    sts = []
    for i, it in enumerate(items):
        tag = f"context.acceptance_criteria[{i}]"
        if not isinstance(it, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        iid = it.get("id")
        if not isinstance(iid, str) or not re.match(r"^C-\d{2,}$", iid):
            errors.append(f"{tag}.id: formato C-nn")
        elif iid in ids:
            errors.append(f"{tag}.id: identificativo duplicato {iid!r}")
        else:
            ids.add(iid)
        d = it.get("description")
        if not rc.text(d) or rc.placeholder(d):
            errors.append(f"{tag}.description: testo richiesto (non un segnaposto)")
        elif rc.MERIT.search(d):
            errors.append(f"{tag}.description: nessuna conclusione di merito o garanzia")
        elif NUMBER_IN_TEXT.search(d):
            errors.append(f"{tag}.description: le cifre e le soglie vanno in threshold_value e threshold_unit, non nel testo")
        st = rc.check_fact(tag, it, errors, tally)
        tv, tu = it.get("threshold_value"), it.get("threshold_unit")
        if tv is not None and not rc.num(tv):
            errors.append(f"{tag}.threshold_value: numero finito oppure null")
        if tu is not None and (not rc.text(tu) or rc.placeholder(tu)):
            errors.append(f"{tag}.threshold_unit: testo oppure null (non un segnaposto)")
        if tv is not None and tu is None:
            errors.append(f"{tag}.threshold_unit: richiesta con threshold_value (separare valore, unità e fonte)")
        if tv is None and tu is not None:
            errors.append(f"{tag}.threshold_unit: senza threshold_value l'unità è null")
        if tv is not None and st not in rc.SOLID:
            errors.append(f"{tag}: una soglia numerica è ammessa solo se VERIFICATO, DICHIARATO o DECISIONE_APPROVATA con fonte "
                          "(nessuna soglia proposta o ipotizzata dalla skill)")
        if tv is None and st in ("MANCANTE", "CONFLITTO_FONTI") and (tu is not None):
            errors.append(f"{tag}: con stato {st} soglia e unità sono null")
        sts.append(st)
    return sts


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    rc.walk_forbidden(doc, "$", errors, FORBIDDEN)
    tally = rc.Tally()
    if doc.get("analysis_type") != "scheda_contesto_rischio":
        errors.append("analysis_type: deve essere 'scheda_contesto_rischio'")
    outcome = rc.check_outcome_basics(doc, errors)
    rc.check_limits(doc, errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        return errors + ["context: mancante"]
    if not rc.iso_full(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    rc.check_text(ctx, "organization", "context", errors)

    ids = set()
    obj = _items("context.objectives", ctx.get("objectives"), errors, tally, ids, ID_PREFIX["objectives"])
    scope = ctx.get("scope")
    inc = exc = []
    if not isinstance(scope, dict):
        errors.append("context.scope: oggetto con included ed excluded richiesto")
    else:
        inc = _items("context.scope.included", scope.get("included"), errors, tally, ids, ID_PREFIX["included"])
        exc = _items("context.scope.excluded", scope.get("excluded"), errors, tally, ids, ID_PREFIX["excluded"])
    stk = _items("context.stakeholders", ctx.get("stakeholders"), errors, tally, ids, ID_PREFIX["stakeholders"])
    _items("context.constraints", ctx.get("constraints"), errors, tally, ids, ID_PREFIX["constraints"])

    hz = ctx.get("time_horizon")
    hz_ok = False
    if not isinstance(hz, dict):
        errors.append("context.time_horizon: oggetto {start, end, status, source, note} richiesto (valori null se ignoti)")
    else:
        for k in ("start", "end"):
            if hz.get(k) is not None and not rc.iso_partial(hz[k]):
                errors.append(f"context.time_horizon.{k}: data AAAA, AAAA-MM o AAAA-MM-GG oppure null (mai testo libero)")
        if rc.iso_partial(hz.get("start")) and rc.iso_partial(hz.get("end")) and _norm(hz["start"]) > _norm(hz["end"]):
            errors.append("context.time_horizon: la fine precede l'inizio")
        st = rc.check_fact("context.time_horizon", hz, errors, tally, datum=("start", "end"))
        hz_ok = st in rc.SOLID and hz.get("start") is not None and hz.get("end") is not None

    scale_st, scale_ok = _scale(ctx.get("scale"), errors, tally)
    ib_st, ib_full = _impact_basis(ctx.get("impact_basis"), errors, tally)
    ib_ok = ib_st in rc.SOLID and ib_full
    crit = _criteria(ctx.get("acceptance_criteria"), errors, tally, ids)

    pend = doc.get("pending_decisions")
    if not isinstance(pend, list):
        errors.append("pending_decisions: elenco richiesto (anche vuoto)")
        pend = []
    pids = set()
    for i, p in enumerate(pend):
        tag = f"pending_decisions[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        if not isinstance(p.get("id"), str) or not re.match(r"^D-\d{2,}$", p["id"]) or p["id"] in pids:
            errors.append(f"{tag}.id: formato D-nn univoco")
        pids.add(p.get("id"))
        rc.check_text(p, "decision", tag, errors, required=True)
        rc.check_text(p, "decider", tag, errors)
        if p.get("status") not in ("DA_CONFERMARE", "PROPOSTA"):
            errors.append(f"{tag}.status: DA_CONFERMARE oppure PROPOSTA")
        ds = p.get("decider_source")
        if ds is not None:
            rc.check_source(ds, f"{tag}.decider_source", errors, tally)
        if p.get("decider") is not None and ds is None:
            errors.append(f"{tag}.decider: chi decide solo se una fonte lo indica (decider_source); altrimenti null")
        if p.get("decider") is None and ds is not None:
            errors.append(f"{tag}.decider_source: senza decider la fonte è null")
    qs = doc.get("questions")
    if qs is not None and (not isinstance(qs, list) or not all(rc.text(q) and not rc.placeholder(q) for q in qs)):
        errors.append("questions: elenco di testi veri (non segnaposto) oppure null")

    def has_data(sts):
        return any(s not in (None, "MANCANTE") for s in sts)

    usable_core = any(s in rc.SOLID for s in obj + inc)
    data_missing = not (has_data(obj) and has_data(inc))
    if outcome:
        rc.check_outcome_rules(outcome, errors, tally, usable_core, data_missing)
    if outcome == "COMPLETO":
        if not any(s in rc.SOLID for s in obj):
            errors.append("outcome COMPLETO richiede almeno un obiettivo VERIFICATO, DICHIARATO o DECISIONE_APPROVATA")
        if not any(s in rc.SOLID for s in inc):
            errors.append("outcome COMPLETO incompatibile con perimetro (cosa è incluso) ignoto o non dichiarato")
        if not any(s in rc.SOLID or s == "NON_APPLICABILE" for s in exc):
            errors.append("outcome COMPLETO richiede il perimetro escluso dichiarato (o una voce NON_APPLICABILE se non ci sono esclusioni)")
        if not any(s in rc.SOLID for s in stk):
            errors.append("outcome COMPLETO richiede almeno un interessato dichiarato o verificato")
        if not hz_ok:
            errors.append("outcome COMPLETO richiede un orizzonte temporale con inizio e fine dichiarati o verificati")
        if not scale_ok:
            errors.append("outcome COMPLETO incompatibile con una scala non approvata (DECISIONE_APPROVATA con riferimento e livelli noti)")
        if not ib_ok:
            errors.append("outcome COMPLETO richiede dimensione, unità e periodo di riferimento dell'impatto dichiarati o verificati")
        if not any(s in rc.SOLID for s in crit):
            errors.append("outcome COMPLETO richiede almeno un criterio di accettabilità dichiarato o verificato (altrimenti PARZIALE)")
        if pend:
            errors.append("outcome COMPLETO incompatibile con decisioni pendenti")
    if scale_st == "PROPOSTA" and outcome == "COMPLETO":
        errors.append("outcome COMPLETO incompatibile con una scala PROPOSTA (non approvata)")
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_risk_context.py <scheda.json>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}")
        return 1
    errors = validate(doc)
    for e in errors:
        print("ERRORE:", e)
    print("PASS" if not errors else f"FAIL: {len(errors)} errori")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
