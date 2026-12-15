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
        rc.check_text(it, "description", tag, errors, required=True, datum=True)
        if "due" in it and (prefix != "O" or (it["due"] is not None and not rc.iso_partial(it["due"]))):
            errors.append(f"{tag}.due: solo per gli obiettivi, data AAAA, AAAA-MM o AAAA-MM-GG detta dall'utente oppure null")
        st = rc.check_fact(tag, it, errors, tally, complete=rc.COMPLETE_OK_CHOICE)   # voce del contesto: scelta dell'organizzazione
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
    st = rc.check_fact("context.impact_basis", ib, errors, tally, datum=("dimension", "unit", "reference_period"),
                       complete=rc.COMPLETE_OK_CHOICE)
    cand = ib.get("candidates")
    if cand is not None:
        # alternative dichiarate dall'utente («euro o giorni»): restano candidate, il dato è MANCANTE finché non si decide
        if st != "MANCANTE":
            errors.append("context.impact_basis.candidates: ammesse solo con stato MANCANTE (nessuna scelta fra le alternative)")
        if ib.get("source") is None:
            errors.append("context.impact_basis.candidates: le alternative hanno la fonte di chi le ha dette (source)")
        if not isinstance(cand, list) or len(cand) < 2:
            errors.append("context.impact_basis.candidates: elenco di almeno due alternative {dimension, unit}")
        else:
            for j, c in enumerate(cand):
                if not isinstance(c, dict) or set(c) - {"dimension", "unit"} or c.get("dimension") not in DIMENSIONS | {None} \
                        or (c.get("unit") is not None and (not rc.text(c["unit"]) or rc.placeholder(c["unit"]))) \
                        or (c.get("dimension") is None and c.get("unit") is None):
                    errors.append(f"context.impact_basis.candidates[{j}]: {{dimension, unit}} come detti dall'utente "
                                  f"(dimension tra {sorted(DIMENSIONS)} oppure null)")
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
        st = rc.check_fact(tag, it, errors, tally, complete=rc.COMPLETE_OK_CHOICE)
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
    if not isinstance(hz, dict) or set(hz) - {"start", "end"}:
        errors.append("context.time_horizon: oggetto {start, end} richiesto, ciascuno {date, status, source, note} "
                      "(date null e MANCANTE se ignote)")
    else:
        ends = {}
        for k in ("start", "end"):
            b = hz.get(k)
            tag = f"context.time_horizon.{k}"
            if not isinstance(b, dict):
                errors.append(f"{tag}: oggetto {{date, status, source, note}} richiesto (date null e MANCANTE se ignota)")
                continue
            if b.get("date") is not None and not rc.iso_partial(b["date"]):
                errors.append(f"{tag}.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null (mai testo libero)")
            ends[k] = (rc.check_fact(tag, b, errors, tally, datum=("date",), complete=rc.COMPLETE_OK_CHOICE), b.get("date"))
        if all(k in ends for k in ("start", "end")):
            (s_st, s_d), (e_st, e_d) = ends["start"], ends["end"]
            if rc.iso_partial(s_d) and rc.iso_partial(e_d) and _norm(s_d) > _norm(e_d):
                errors.append("context.time_horizon: la fine precede l'inizio")
            hz_ok = s_st in rc.SOLID and e_st in rc.SOLID and s_d is not None and e_d is not None
            # una scadenza dell'obiettivo non è l'orizzonte: fine uguale alla scadenza con inizio ignoto = dato dedotto
            dues = {o.get("due") for o in (ctx.get("objectives") or []) if isinstance(o, dict) and o.get("due")}
            if e_d is not None and e_d in dues and s_d is None:
                errors.append("context.time_horizon.end: coincide con la scadenza di un obiettivo e l'inizio è ignoto: una scadenza "
                              "non è l'orizzonte (start ed end null con MANCANTE e una domanda, salvo che l'utente dica la fine)")

    scale_st, scale_ok = _scale(ctx.get("scale"), errors, tally)
    ib_st, ib_full = _impact_basis(ctx.get("impact_basis"), errors, tally)
    ib_ok = ib_st in rc.SOLID and ib_full
    crit = _criteria(ctx.get("acceptance_criteria"), errors, tally, ids)

    pend = rc.check_pending(doc, errors, tally)
    rc.check_questions(doc, errors)

    def has_data(sts):
        return any(s not in (None, "MANCANTE") for s in sts)

    # risultato: almeno un obiettivo o un perimetro incluso utilizzabile; dati dell'utente mancanti: nessun obiettivo o perimetro
    has_result = any(s in rc.SOLID for s in obj + inc)
    data_missing = not (has_data(obj) and has_data(inc))
    blockers = []
    if not any(s in rc.SOLID for s in obj):
        blockers.append("nessun obiettivo")
    if not any(s in rc.SOLID for s in inc):
        blockers.append("perimetro incluso ignoto")
    if not any(s in rc.SOLID or s == "NON_APPLICABILE" for s in exc):
        blockers.append("perimetro escluso non dichiarato (voce NON_APPLICABILE se non ci sono esclusioni)")
    if not any(s in rc.SOLID for s in stk):
        blockers.append("nessun interessato")
    if not hz_ok:
        blockers.append("orizzonte senza inizio e fine")
    if not scale_ok:
        blockers.append("scala non approvata (DECISIONE_APPROVATA con riferimento e livelli noti)")
    if not ib_ok:
        blockers.append("base dell'impatto incompleta")
    if not any(s in rc.SOLID for s in crit):
        blockers.append("nessun criterio di accettabilità")
    if pend:
        blockers.append("decisioni pendenti")
    rc.finish(doc, outcome, errors, tally, has_result, data_missing, blockers)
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
