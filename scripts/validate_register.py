#!/usr/bin/env python3
"""Valida un registro di valutazione dei rischi (vedi risk-assessment/references/output-template.md).

Controlla coerenza e tracciabilità, non la bontà della valutazione. Usa le regole comuni di risk_common.py (stati, fonti,
segnaposto, filtri lessicali, esiti unici, atto di approvazione, richieste rifiutate) come gli altri quattro validatori.
Regole proprie del registro:
- scala con stato e fonte: DECISIONE_APPROVATA (con approval_examined), DICHIARATO o VERIFICATO (scala dell'organizzazione
  senza approvazione indicata), PROPOSTA solo per la scala di lavoro 1-5 della skill, MANCANTE o CONFLITTO_FONTI senza livelli;
- probabilità e impatto solo con scala DECISIONE_APPROVATA (decisione dell'utente del 2026-12-15), altrimenti null; ogni valore
  ha una motivazione (rationale) con chi lo ha dato, il criterio osservabile della scala applicato e i fatti usati; se lo
  attribuisce l'agente il criterio è quello della scala approvata (scale.criteria) per quel livello;
- indici coerenti con il motore scripts/risk_score.py, null con scala non approvata; residuo solo con controllo VERIFICATO ed
  evidenza di efficacia; target sempre IPOTESI; nessuna fascia, percentuale o perdita attesa;
- problemi già manifestati in problems, scadenze dichiarate in context.declared_deadlines, chiavi sconosciute segnalate;
- registro senza rischi ammesso solo con esito bloccato e motivo; proprietari e scadenze solo con fonte.
"""
import json
import os
import re
import sys

try:
    from scripts import risk_common as rc
    from scripts.risk_score import score
except ImportError:  # esecuzione diretta: python3 scripts/validate_register.py file.json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import risk_common as rc
    from risk_score import score

FORBIDDEN = rc.FORBIDDEN_COMMON | {"fascia", "rating", "band", "livello_rischio", "risk_level", "expected_loss", "perdita_attesa",
                                   "probability_percent", "probabilita_percentuale"}
WORKING_SCALE = [1, 2, 3, 4, 5]
RISK_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}
SCALE_STATUSES = {"DECISIONE_APPROVATA", "DICHIARATO", "VERIFICATO", "PROPOSTA", "MANCANTE", "CONFLITTO_FONTI", "DA_CONFERMARE"}
CONTEXT_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "MANCANTE"}
TREATMENT_OPTIONS = {"evitare", "ridurre", "condividere", "accettare"}
TREATMENT_STATUSES = {"PROPOSTA", "DECISIONE_APPROVATA", "NON_APPLICABILE"}
ASSESSORS = {"agente", "utente", "terzo"}
ID_RE = re.compile(r"^R-\d{3,}$")

KEYS_ROOT = {"context", "outcome", "outcome_reason", "limits", "refused_requests", "questions", "problems", "risks", "reviews"}
KEYS_CONTEXT = {"as_of", "objective", "objective_status", "objective_source", "perimeter", "perimeter_status", "perimeter_source",
                "scale", "declared_deadlines"}
KEYS_SCALE = {"name", "version", "status", "probability", "impact", "criteria", "source", "approval_examined", "note"}
KEYS_RISK = {"id", "objective", "cause", "event", "consequence", "status", "source", "note", "controls", "inherent", "residual",
             "target", "uncertainties", "pending_decisions", "owner", "owner_source", "due", "treatments"}
KEYS_CONTROL = {"description", "status", "effectiveness_evidence", "source", "note"}
KEYS_RATING = {"probability", "impact", "index", "rationale", "note"}
KEYS_RATIONALE = {"assessor", "reported_by", "criterion", "facts", "source"}
KEYS_PROBLEM = {"id", "description", "status", "source", "note"}
KEYS_DEADLINE = {"id", "description", "due", "status", "source", "note"}
KEYS_TREATMENT = {"option", "description", "status", "source", "approval_source", "approval_examined", "owner", "due", "cost", "note"}
KEYS_REVIEW = {"date", "risk_id", "change", "evidence", "status", "source", "closure", "approval_source", "approval_examined",
               "indicator", "note"}


def _keys(obj, allowed, tag, errors):
    if isinstance(obj, dict):
        extra = sorted(k for k in obj if k not in allowed and k.lower() not in FORBIDDEN)
        if extra:
            errors.append(f"{tag}: chiavi non previste {extra} (i dati vanno nei campi del modello: problems, context.perimeter, "
                          "context.declared_deadlines, rationale, note)")


def _labeled_text(ctx, key, errors, tally):
    """Testo di contesto (obiettivo, perimetro) con stato e fonte facoltativi: senza stato non ammette COMPLETO."""
    v, st, src = ctx.get(key), ctx.get(f"{key}_status"), ctx.get(f"{key}_source")
    tag = f"context.{key}"
    rc.check_text(ctx, key, "context", errors, datum=True)
    if st is None:
        if src is not None:
            errors.append(f"{tag}_source: senza {key}_status la fonte è null")
        tally.gap(f"{tag} ({'MANCANTE' if v is None else 'senza stato'})")
        return
    rc.check_fact(tag, {"status": st, "source": src, "value": v}, errors, tally, datum=("value",), allowed=CONTEXT_STATUSES)
    if st == "DA_CONFERMARE" and v is None:
        errors.append(f"{tag}: DA_CONFERMARE riporta il testo dell'utente (vago o incerto); se non c'è, MANCANTE")


def _scale(sc, errors, tally):
    """Restituisce (stato, livelli P, livelli I, criteri, approvata)."""
    if not isinstance(sc, dict):
        errors.append("context.scale: oggetto richiesto (livelli null e stato MANCANTE se non esiste)")
        return None, None, None, None, False
    _keys(sc, KEYS_SCALE, "context.scale", errors)
    for k in ("name", "version"):
        rc.check_text(sc, k, "context.scale", errors)
    if "source" not in sc:
        errors.append("context.scale.source: richiesto (null solo per la scala di lavoro PROPOSTA o MANCANTE)")
    levels = {}
    for k in ("probability", "impact"):
        v = sc.get(k)
        levels[k] = None
        if v is None:
            continue
        try:
            score(None, None, v, v)
            levels[k] = v
        except ValueError as exc:
            errors.append(f"context.scale.{k}: {exc}")
    if (sc.get("probability") is None) != (sc.get("impact") is None):
        errors.append("context.scale: probabilità e impatto insieme, oppure entrambe null")
    st = rc.check_fact("context.scale", sc, errors, tally, datum=("probability", "impact"), allowed=SCALE_STATUSES)
    if st == "PROPOSTA":
        if any(sc.get(k) not in (None, WORKING_SCALE) for k in ("probability", "impact")):
            errors.append("context.scale: PROPOSTA vale solo per la scala di lavoro 1-5 della skill; la scala dell'organizzazione "
                          "senza approvazione indicata è DICHIARATO (o VERIFICATO se il documento è esaminato)")
        if sc.get("source") is not None:
            errors.append("context.scale.source: la scala di lavoro PROPOSTA non ha fonte dell'organizzazione (null); se l'utente "
                          "la cita è DICHIARATO")
    crit = sc.get("criteria")
    if crit is not None:
        if not isinstance(crit, dict) or set(crit) - {"probability", "impact"}:
            errors.append("context.scale.criteria: oggetto {probability, impact} con i criteri osservabili per livello, oppure null")
            crit = None
        else:
            for k, lv in crit.items():
                if lv is None:
                    continue
                if not isinstance(lv, dict) or not all(rc.text(t) and not rc.placeholder(t) for t in lv.values()):
                    errors.append(f"context.scale.criteria.{k}: oggetto livello -> criterio osservabile (testo), oppure null")
                    crit[k] = None
                elif levels.get(k) is not None and sorted(lv) != sorted(str(x) for x in levels[k]):
                    errors.append(f"context.scale.criteria.{k}: un criterio per ciascun livello della scala")
    approved = st == "DECISIONE_APPROVATA" and levels["probability"] is not None and levels["impact"] is not None
    return st, levels["probability"], levels["impact"], crit, approved


def _rationale(tag, dim, value, rat, crit, errors, tally):
    """Motivazione di un valore: chi lo ha dato, criterio della scala applicato, fatti usati, fonte."""
    if value is None:
        if rat is not None:
            errors.append(f"{tag}.{dim}: senza valore la motivazione è null")
        return
    if not isinstance(rat, dict):
        errors.append(f"{tag}.{dim}: motivazione richiesta per ogni valore ({{assessor, reported_by, criterion, facts, source}})")
        return
    _keys(rat, KEYS_RATIONALE, f"{tag}.{dim}", errors)
    who = rat.get("assessor")
    if who not in ASSESSORS:
        errors.append(f"{tag}.{dim}.assessor: uno tra {sorted(ASSESSORS)} (chi ha attribuito il valore)")
    rb = rat.get("reported_by")
    if who == "terzo" and (not rc.text(rb) or rc.placeholder(rb)):
        errors.append(f"{tag}.{dim}.reported_by: chi ha dato il valore (per esempio il ruolo indicato dall'utente)")
    if who != "terzo" and rb is not None:
        errors.append(f"{tag}.{dim}.reported_by: solo con assessor terzo")
    src = rat.get("source")
    if src is None:
        errors.append(f"{tag}.{dim}.source: richiesta (da dove vengono il valore e i fatti)")
    else:
        rc.check_source(src, f"{tag}.{dim}.source", errors, tally)
    facts = rat.get("facts")
    if not (isinstance(facts, list) and facts and all(rc.text(f) and not rc.placeholder(f) for f in facts)):
        errors.append(f"{tag}.{dim}.facts: elenco non vuoto dei fatti usati (testi veri), come detti dalle fonti")
    elif any(rc.MERIT.search(rc.unquoted(f)) for f in facts):
        errors.append(f"{tag}.{dim}.facts: nessuna conclusione di merito o giudizio sul livello di rischio")
    c = rat.get("criterion")
    expected = (crit or {}).get(dim) or {}
    if who == "agente":
        if not expected:
            errors.append(f"{tag}.{dim}: l'agente attribuisce un valore solo applicando i criteri osservabili della scala approvata "
                          "(context.scale.criteria); senza criteri il valore lo dichiara l'utente o resta null")
        elif c != expected.get(str(value)):
            errors.append(f"{tag}.{dim}.criterion: deve riportare il criterio della scala approvata per il livello {value} "
                          f"({expected.get(str(value))!r})")
    elif c is not None and expected and c != expected.get(str(value)):
        errors.append(f"{tag}.{dim}.criterion: diverso dal criterio della scala per il livello {value}")
    if c is not None and not rc.text(c):
        errors.append(f"{tag}.{dim}.criterion: testo oppure null")


def _rating(rid, name, rating, scale, errors, tally):
    """Blocco {probability, impact, index, rationale}; restituisce (p, i) se valido."""
    pscale, iscale, crit, approved = scale
    tag = f"{rid}.{name}"
    if not isinstance(rating, dict):
        errors.append(f"{tag}: deve essere un oggetto o null")
        return None, None
    _keys(rating, KEYS_RATING | ({"status"} if name == "target" else set()), tag, errors)
    p, i = rating.get("probability"), rating.get("impact")
    if (p is not None or i is not None) and not approved:
        errors.append(f"{tag}: probabilità e impatto solo con scala DECISIONE_APPROVATA (con livelli); con scala non approvata "
                      "restano null e i valori dichiarati dall'utente vanno nella nota")
    if pscale and iscale:
        try:
            expected = score(p, i, pscale, iscale)
        except ValueError as exc:
            errors.append(f"{tag}: {exc}")
            expected = None
    else:
        expected = None
        if p is not None or i is not None:
            errors.append(f"{tag}: valori senza livelli di scala")
    if not approved:
        if rating.get("index") is not None:
            errors.append(f"{tag}.index: con scala non approvata l'indice deve essere null")
    elif rating.get("index") != expected:
        errors.append(f"{tag}: index {rating.get('index')!r} diverso dal prodotto atteso {expected!r} (calcolarlo con "
                      "scripts/risk_score.py)")
    rat = rating.get("rationale")
    if rat is not None and not isinstance(rat, dict):
        errors.append(f"{tag}.rationale: oggetto {{probability, impact}} oppure null")
        rat = {}
    rat = rat or {}
    if p is not None or i is not None:
        if not rating.get("rationale"):
            errors.append(f"{tag}.rationale: motivazione richiesta quando probabilità o impatto non sono null")
        else:
            _keys(rat, {"probability", "impact"}, f"{tag}.rationale", errors)
    for dim, val in (("probability", p), ("impact", i)):
        if rating.get("rationale") or val is not None:
            _rationale(f"{tag}.rationale", dim, val, rat.get(dim), crit, errors, tally)
    rc.check_text(rating, "note", tag, errors, quotes=True)
    return p, i


def _controls(rid, controls, errors, tally):
    """Restituisce True se c'è un controllo VERIFICATO con evidenza di efficacia."""
    if controls is None:
        return False
    if not isinstance(controls, list):
        errors.append(f"{rid}.controls: deve essere un elenco")
        return False
    effective = False
    for n, c in enumerate(controls):
        tag = f"{rid}.controls[{n}]"
        if not isinstance(c, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _keys(c, KEYS_CONTROL, tag, errors)
        rc.check_text(c, "description", tag, errors, required=True, datum=True)
        st = rc.check_fact(tag, c, errors, tally, allowed={"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"})
        ev = c.get("effectiveness_evidence")
        if ev is not None and (not rc.text(ev) or rc.placeholder(ev)):
            errors.append(f"{tag}.effectiveness_evidence: testo oppure null")
            continue
        if st == "VERIFICATO":
            if not rc.text(ev):
                errors.append(f"{tag}: controllo VERIFICATO senza evidenza di efficacia")
            else:
                effective = True
        elif rc.text(ev) and not re.search(r"non esaminat", ev, re.IGNORECASE):
            errors.append(f"{tag}.effectiveness_evidence: un'evidenza citata e non esaminata si scrive come tale («…, citata, non "
                          "esaminata»); se non è citata, null")
    return effective


def _items(label, items, prefix, keys, errors, tally, allowed, datum=(), essential=False):
    if items is None:
        return []
    if not isinstance(items, list):
        errors.append(f"{label}: elenco richiesto (anche vuoto)")
        return []
    seen = set()
    for n, it in enumerate(items):
        tag = f"{label}[{n}]"
        if not isinstance(it, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _keys(it, keys, tag, errors)
        iid = it.get("id")
        if not isinstance(iid, str) or not re.match(rf"^{prefix}-\d{{2,}}$", iid) or iid in seen:
            errors.append(f"{tag}.id: formato {prefix}-nn univoco")
        seen.add(iid)
        rc.check_text(it, "description", tag, errors, required=True, datum=True)
        st = rc.check_fact(tag, it, errors, tally, allowed=allowed, datum=datum, essential=essential)
        if st and it.get("source") is None:
            errors.append(f"{tag}.source: richiesta (chi lo dice)")
    return items


def _treatments(label, treatments, errors, tally):
    """Trattamenti opzionali: proposti finché non c'è una decisione approvata con fonte."""
    if treatments is None:
        return
    if not isinstance(treatments, list):
        errors.append(f"{label}.treatments: deve essere un elenco")
        return
    for n, t in enumerate(treatments):
        tag = f"{label}.treatments[{n}]"
        if not isinstance(t, dict) or t.get("option") not in TREATMENT_OPTIONS:
            errors.append(f"{tag}: option tra {sorted(TREATMENT_OPTIONS)}")
            continue
        _keys(t, KEYS_TREATMENT, tag, errors)
        rc.check_text(t, "description", tag, errors, required=True)
        st = t.get("status")
        if st not in TREATMENT_STATUSES:
            errors.append(f"{tag}.status: tra {sorted(TREATMENT_STATUSES)}")
        if t.get("source") is not None:
            rc.check_source(t["source"], f"{tag}.source", errors, tally if st != "DECISIONE_APPROVATA" else None)
        if st == "DECISIONE_APPROVATA" and not rc.text(t.get("approval_source")):
            errors.append(f"{tag}: DECISIONE_APPROVATA senza approval_source")
        rc.check_approval(t, tag, errors, tally, st)
        for k in ("owner", "due"):
            if t.get(k) is not None and not rc.text(t.get("approval_source")):
                errors.append(f"{tag}.{k}: assegnazione senza approval_source (non inferire)")
        if t.get("due") is not None and not rc.iso_full(t.get("due")):
            errors.append(f"{tag}.due: data ISO richiesta")


def _reviews(reviews, risk_ids, errors, tally):
    """Riesami opzionali: storia conservata, nessuna chiusura automatica, soglie solo come ipotesi."""
    if reviews is None:
        return
    if not isinstance(reviews, list):
        errors.append("reviews: deve essere un elenco")
        return
    for n, rv in enumerate(reviews):
        tag = f"reviews[{n}]"
        if not isinstance(rv, dict):
            errors.append(f"{tag}: deve essere un oggetto")
            continue
        _keys(rv, KEYS_REVIEW, tag, errors)
        if rv.get("date") is not None and not rc.iso_full(rv.get("date")):
            errors.append(f"{tag}.date: data ISO oppure null se non detta (mai la data del registro)")
        if rv.get("risk_id") not in risk_ids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel registro")
        rc.check_text(rv, "change", tag, errors, required=True, quotes=True, datum=True)
        rc.check_text(rv, "evidence", tag, errors, quotes=True)
        st = rv.get("status")
        if st not in rc.STATUSES:
            errors.append(f"{tag}.status: stato {st!r} non ammesso; stati ammessi: {rc.VOC}")
        if rv.get("source") is not None:
            rc.check_source(rv["source"], f"{tag}.source", errors, tally if st != "DECISIONE_APPROVATA" else None)
        rc.check_approval(rv, tag, errors, tally, st)
        if rv.get("closure") is True and not (st == "DECISIONE_APPROVATA" and rc.text(rv.get("approval_source"))):
            errors.append(f"{tag}: chiusura del rischio solo con DECISIONE_APPROVATA e approval_source")
        ind = rv.get("indicator")
        if ind is not None:
            if not isinstance(ind, dict) or not rc.text(ind.get("name")):
                errors.append(f"{tag}.indicator: name richiesto")
                continue
            th = ind.get("threshold")
            if isinstance(th, str) and (rc.placeholder(th) or rc.PLACEHOLDER_PHRASE.search(th)
                                        or re.search(r"\bda definire\b", th, re.IGNORECASE)):
                errors.append(f"{tag}.indicator.threshold: una soglia ignota è null (stato MANCANTE), non un testo-segnaposto")
            elif th is not None and ind.get("status") != "IPOTESI":
                errors.append(f"{tag}.indicator: soglia proposta ma status diverso da IPOTESI")


def validate(reg):
    errors = []
    if not isinstance(reg, dict):
        return ["radice: deve essere un oggetto"]
    rc.walk_forbidden(reg, "$", errors, FORBIDDEN)
    _keys(reg, KEYS_ROOT, "radice", errors)
    tally = rc.Tally()
    outcome = rc.check_outcome_basics(reg, errors)
    rc.check_limits(reg, errors)
    rc.check_questions(reg, errors)

    ctx = reg.get("context")
    scale = (None, None, None, False)
    scale_st = None
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
    else:
        _keys(ctx, KEYS_CONTEXT, "context", errors)
        if not rc.iso_full(ctx.get("as_of")):
            errors.append("context.as_of: data ISO richiesta")
        for k in ("objective", "perimeter"):
            _labeled_text(ctx, k, errors, tally)
        scale_st, pscale, iscale, crit, approved = _scale(ctx.get("scale"), errors, tally)
        scale = (pscale, iscale, crit, approved)
        dls = _items("context.declared_deadlines", ctx.get("declared_deadlines"), "S", KEYS_DEADLINE, errors, tally,
                     allowed={"VERIFICATO", "DICHIARATO", "DECISIONE_APPROVATA", "MANCANTE"}, datum=("due",))
        for n, dl in enumerate(dls):
            if isinstance(dl, dict) and dl.get("due") is not None and not rc.iso_partial(dl["due"]):
                errors.append(f"context.declared_deadlines[{n}].due: data AAAA, AAAA-MM o AAAA-MM-GG oppure null (mai dedotta)")

    _items("problems", reg.get("problems"), "PR", KEYS_PROBLEM, errors, tally,
           allowed={"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"})

    risks = reg.get("risks")
    if not isinstance(risks, list):
        errors.append("risks: elenco richiesto (vuoto solo con esito bloccato e motivo)")
        risks = []
    blockers = []
    if scale_st != "DECISIONE_APPROVATA" or not scale[3]:
        blockers.append("scala non approvata (DECISIONE_APPROVATA con livelli)")
    seen_ids, seen_events, has_result = set(), set(), False
    for n, r in enumerate(risks):
        rid = r.get("id") if isinstance(r, dict) else None
        label = rid if isinstance(rid, str) else f"risks[{n}]"
        if not isinstance(r, dict):
            errors.append(f"{label}: deve essere un oggetto")
            continue
        _keys(r, KEYS_RISK, label, errors)
        if not isinstance(rid, str) or not ID_RE.match(rid):
            errors.append(f"{label}: id nel formato R-nnn")
        elif rid in seen_ids:
            errors.append(f"{label}: id duplicato")
        seen_ids.add(rid)
        rc.check_text(r, "event", label, errors, required=True, datum=True)
        for f in ("objective", "cause", "consequence"):
            rc.check_text(r, f, label, errors, datum=True)
        ev = (r.get("event") or "").strip().lower() if isinstance(r.get("event"), str) else ""
        if ev and ev in seen_events:
            errors.append(f"{label}.event: duplicato di un altro rischio")
        seen_events.add(ev)
        st = rc.check_fact(label, r, errors, tally, allowed=RISK_STATUSES)
        if st and r.get("source") is None:
            errors.append(f"{label}.source: richiesta (registro, documento o messaggio dell'utente)")
        if st in ("VERIFICATO", "DICHIARATO") and ev:
            has_result = True

        effective = _controls(label, r.get("controls"), errors, tally)
        inh = r.get("inherent")
        if inh is None:
            errors.append(f"{label}.inherent: richiesto (anche con valori null)")
            p = i = None
        else:
            p, i = _rating(label, "inherent", inh, scale, errors, tally)
        if p is None or i is None:
            blockers.append(f"{label}: probabilità o impatto inerenti null")
        if r.get("residual") is not None:
            rp, ri = _rating(label, "residual", r["residual"], scale, errors, tally)
            if (rp is not None or ri is not None) and not effective:
                errors.append(f"{label}.residual: valori senza controllo VERIFICATO e evidenza di efficacia: usare target")
        if r.get("target") is not None:
            t = r["target"]
            _rating(label, "target", t, scale, errors, tally)
            if isinstance(t, dict) and t.get("status") != "IPOTESI":
                errors.append(f"{label}.target.status: deve essere IPOTESI")
        if r.get("cause") is None or r.get("consequence") is None:
            blockers.append(f"{label}: causa o conseguenza null")
        unc = r.get("uncertainties")
        if unc is not None:
            if not isinstance(unc, list) or not all(rc.text(u) and not rc.placeholder(u) for u in unc):
                errors.append(f"{label}.uncertainties: elenco di testi veri oppure null")
            elif any(rc.MERIT.search(rc.unquoted(u)) for u in unc):
                errors.append(f"{label}.uncertainties: nessuna conclusione di merito o giudizio sul livello di rischio")
            elif unc:
                blockers.append(f"{label}: incertezze aperte")
        pd = r.get("pending_decisions")
        if pd is not None and (not isinstance(pd, list) or not all(rc.text(x) and not rc.placeholder(x) for x in pd)):
            errors.append(f"{label}.pending_decisions: elenco di testi veri oppure null")
        _treatments(label, r.get("treatments"), errors, tally)
        for who in ("owner", "due"):
            if r.get(who) is not None and not rc.text(r.get("owner_source")):
                errors.append(f"{label}.{who}: valore senza owner_source (non inferire proprietari o scadenze)")
        if r.get("due") is not None and not rc.iso_full(r.get("due")):
            errors.append(f"{label}.due: data ISO richiesta")
    if not risks and outcome in ("PARZIALE", "COMPLETO"):
        errors.append("risks: un registro senza rischi ha esito BLOCCATO_DA_DATI (o BLOCCATO_DA_FONTI) con motivo")
    _reviews(reg.get("reviews"), seen_ids, errors, tally)
    rc.finish(reg, outcome, errors, tally, has_result, data_missing=not risks, blockers=blockers)
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_register.py <registro.json>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            reg = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: JSON non valido: {exc}")
        return 1
    errors = validate(reg)
    for e in errors:
        print("ERRORE:", e)
    print("PASS" if not errors else f"FAIL: {len(errors)} errori")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
