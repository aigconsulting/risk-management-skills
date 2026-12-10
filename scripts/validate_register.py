#!/usr/bin/env python3
"""Valida un registro di valutazione dei rischi (vedi risk-assessment/references/output-template.md).

Controlla coerenza e tracciabilità, non la bontà della valutazione:
indici coerenti con la scala dichiarata, residuo solo con evidenza di efficacia,
target sempre IPOTESI, nessuna fascia o perdita attesa, nessun proprietario o scadenza senza fonte.
"""
import json
import re
import sys
from datetime import date

try:
    from scripts.risk_score import score
except ImportError:  # esecuzione diretta: python3 scripts/validate_register.py file.json
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from risk_score import score

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
FORBIDDEN_KEYS = {
    "fascia", "rating", "band", "livello_rischio", "risk_level",
    "expected_loss", "perdita_attesa", "probability_percent", "probabilita_percentuale",
}
TREATMENT_OPTIONS = {"evitare", "ridurre", "condividere", "accettare"}
TREATMENT_STATUSES = {"PROPOSTA", "DECISIONE_APPROVATA", "NON_APPLICABILE"}
ID_RE = re.compile(r"^R-\d{3,}$")


def _iso(value):
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def _text(value):
    return isinstance(value, str) and value.strip() != ""


def _walk_forbidden(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in FORBIDDEN_KEYS:
                errors.append(f"{path}.{k}: campo non ammesso (nessuna fascia, percentuale o perdita attesa)")
            _walk_forbidden(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk_forbidden(v, f"{path}[{i}]", errors)


def _check_rating(rid, name, rating, pscale, iscale, errors, approved=True):
    """Verifica un blocco {probability, impact, index}; restituisce True se ha valori."""
    if not isinstance(rating, dict):
        errors.append(f"{rid}.{name}: deve essere un oggetto o null")
        return False
    p, i = rating.get("probability"), rating.get("impact")
    try:
        expected = score(p, i, pscale, iscale)
    except ValueError as exc:
        errors.append(f"{rid}.{name}: {exc}")
        return False
    if not approved:
        if rating.get("index") is not None:
            errors.append(f"{rid}.{name}.index: con scala non approvata l'indice deve essere null")
    elif rating.get("index") != expected:
        errors.append(f"{rid}.{name}: index {rating.get('index')!r} diverso dal prodotto atteso {expected!r}")
    return p is not None and i is not None


def _check_treatments(label, treatments, errors):
    """Trattamenti opzionali: proposti finché non c'è una decisione approvata con fonte."""
    if treatments is None:
        return
    if not isinstance(treatments, list):
        errors.append(f"{label}.treatments: deve essere un elenco")
        return
    for t in treatments:
        if not isinstance(t, dict) or t.get("option") not in TREATMENT_OPTIONS:
            errors.append(f"{label}.treatments: option tra {sorted(TREATMENT_OPTIONS)}")
            continue
        if not _text(t.get("description")):
            errors.append(f"{label}.treatments: description richiesta")
        st = t.get("status")
        if st not in TREATMENT_STATUSES:
            errors.append(f"{label}.treatments: status tra {sorted(TREATMENT_STATUSES)}")
        if st == "DECISIONE_APPROVATA" and not _text(t.get("approval_source")):
            errors.append(f"{label}.treatments: DECISIONE_APPROVATA senza approval_source")
        for k in ("owner", "due"):
            if t.get(k) is not None and not _text(t.get("approval_source")):
                errors.append(f"{label}.treatments.{k}: assegnazione senza approval_source (non inferire)")
        if t.get("due") is not None and not _iso(t.get("due")):
            errors.append(f"{label}.treatments.due: data ISO richiesta")


def _check_reviews(reviews, risk_ids, errors):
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
        if not _iso(rv.get("date")):
            errors.append(f"{tag}.date: data ISO richiesta")
        if rv.get("risk_id") not in risk_ids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel registro")
        if not _text(rv.get("change")):
            errors.append(f"{tag}.change: descrizione del cambiamento richiesta")
        if rv.get("closure") is True and not (rv.get("status") == "DECISIONE_APPROVATA" and _text(rv.get("approval_source"))):
            errors.append(f"{tag}: chiusura del rischio solo con DECISIONE_APPROVATA e approval_source")
        ind = rv.get("indicator")
        if ind is not None:
            if not isinstance(ind, dict) or not _text(ind.get("name")):
                errors.append(f"{tag}.indicator: name richiesto")
            elif ind.get("threshold") is not None and ind.get("status") != "IPOTESI":
                errors.append(f"{tag}.indicator: soglia proposta ma status diverso da IPOTESI")


def validate(reg):
    errors = []
    if not isinstance(reg, dict):
        return ["radice: deve essere un oggetto"]
    _walk_forbidden(reg, "$", errors)

    ctx = reg.get("context")
    pscale = iscale = None
    scale_status = None
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
    else:
        if not _iso(ctx.get("as_of")):
            errors.append("context.as_of: data ISO richiesta")
        scale = ctx.get("scale")
        if not isinstance(scale, dict):
            errors.append("context.scale: mancante")
        else:
            pscale, iscale = scale.get("probability"), scale.get("impact")
            scale_status = scale.get("status")
            if scale_status not in ("DECISIONE_APPROVATA", "PROPOSTA"):
                errors.append("context.scale.status: DECISIONE_APPROVATA oppure PROPOSTA")
            try:
                score(None, None, pscale, iscale)
            except ValueError as exc:
                errors.append(f"context.scale: {exc}")
                pscale = iscale = None

    outcome = reg.get("outcome")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: uno tra {sorted(OUTCOMES)}")
    elif outcome == "COMPLETO" and scale_status != "DECISIONE_APPROVATA":
        errors.append("outcome COMPLETO incompatibile con scala non approvata")
    if outcome in ("PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI") and not _text(reg.get("outcome_reason")):
        errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")

    risks = reg.get("risks")
    if not isinstance(risks, list) or not risks:
        errors.append("risks: elenco non vuoto richiesto")
        return errors

    seen_ids, seen_events = set(), set()
    approved = scale_status == "DECISIONE_APPROVATA"
    for n, r in enumerate(risks):
        rid = r.get("id") if isinstance(r, dict) else None
        label = rid if isinstance(rid, str) else f"risks[{n}]"
        if not isinstance(r, dict):
            errors.append(f"{label}: deve essere un oggetto")
            continue
        if not isinstance(rid, str) or not ID_RE.match(rid):
            errors.append(f"{label}: id nel formato R-nnn")
        elif rid in seen_ids:
            errors.append(f"{label}: id duplicato")
        seen_ids.add(rid)
        if not _text(r.get("event")):
            errors.append(f"{label}.event: richiesto")
        for f in ("objective", "cause", "consequence"):
            if r.get(f) is not None and not _text(r.get(f)):
                errors.append(f"{label}.{f}: testo oppure null se non noto (valori mancanti restano null)")
        ev = (r.get("event") or "").strip().lower()
        if ev and ev in seen_events:
            errors.append(f"{label}.event: duplicato di un altro rischio")
        seen_events.add(ev)
        src = r.get("source")
        if not isinstance(src, dict) or not _text(src.get("ref")):
            errors.append(f"{label}.source: ref richiesto")
        elif src.get("date") is None:
            if r.get("status") == "VERIFICATO":
                errors.append(f"{label}.source.date: richiesta per un rischio VERIFICATO")
        elif not _iso(src.get("date")):
            errors.append(f"{label}.source.date: data ISO oppure null se non nota")
        if r.get("status") not in STATUSES:
            errors.append(f"{label}.status: sigla fuori dal vocabolario comune")

        controls = r.get("controls", [])
        if not isinstance(controls, list):
            errors.append(f"{label}.controls: deve essere un elenco")
            controls = []
        effective = False
        for c in controls:
            if not isinstance(c, dict) or not _text(c.get("description")):
                errors.append(f"{label}.controls: descrizione richiesta")
                continue
            if c.get("status") not in STATUSES:
                errors.append(f"{label}.controls: status fuori dal vocabolario")
            ev_text = c.get("effectiveness_evidence")
            if ev_text is not None and not _text(ev_text):
                errors.append(f"{label}.controls: effectiveness_evidence deve essere testo o null")
            if _text(ev_text) and c.get("status") == "VERIFICATO":
                effective = True
            if c.get("status") == "VERIFICATO" and not _text(ev_text):
                errors.append(f"{label}.controls: controllo VERIFICATO senza evidenza di efficacia")

        has_inherent = False
        if pscale and iscale:
            if r.get("inherent") is None:
                errors.append(f"{label}.inherent: richiesto (anche con valori null)")
            else:
                has_inherent = _check_rating(label, "inherent", r["inherent"], pscale, iscale, errors, approved)
            if r.get("residual") is not None:
                if _check_rating(label, "residual", r["residual"], pscale, iscale, errors, approved) and not effective:
                    errors.append(f"{label}.residual: valori senza controllo VERIFICATO e evidenza di efficacia: usare target")
            if r.get("target") is not None:
                t = r["target"]
                _check_rating(label, "target", t, pscale, iscale, errors, approved)
                if t.get("status") != "IPOTESI":
                    errors.append(f"{label}.target.status: deve essere IPOTESI")
        if not has_inherent and outcome == "COMPLETO":
            errors.append(f"{label}: esito COMPLETO ma valutazione inerente incompleta")

        _check_treatments(label, r.get("treatments"), errors)

        for who in ("owner", "due"):
            if r.get(who) is not None and not _text(r.get("owner_source")):
                errors.append(f"{label}.{who}: valore senza owner_source (non inferire proprietari o scadenze)")
        if r.get("due") is not None and not _iso(r.get("due")):
            errors.append(f"{label}.due: data ISO richiesta")
        if r.get("pending_decisions") is not None and not isinstance(r["pending_decisions"], list):
            errors.append(f"{label}.pending_decisions: deve essere un elenco")
    _check_reviews(reg.get("reviews"), seen_ids, errors)
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_register.py <registro.json>", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        try:
            reg = json.load(fh)
        except json.JSONDecodeError as exc:
            print(f"FAIL: JSON non valido: {exc}")
            return 1
    errors = validate(reg)
    for e in errors:
        print("ERRORE:", e)
    print("PASS" if not errors else f"FAIL: {len(errors)} errori")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
