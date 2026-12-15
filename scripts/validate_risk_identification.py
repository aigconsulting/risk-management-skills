#!/usr/bin/env python3
"""Valida un elenco di rischi identificati (eventi incerti con causa, conseguenza, fonte e stato) e i problemi già manifestati.

Controlla forma, tracciabilità e coerenza di stati, fonti ed esiti, non la bontà dell'identificazione.
Regole: nessun rischio inventato (ogni voce ha una fonte dichiarata o documentale, altrimenti è PROPOSTA con evento, cause e
conseguenza null: una categoria da chiedere all'utente, non un rischio); nessuna valutazione (probabilità, impatto, indici,
controlli), nessun proprietario né scadenza; problemi già manifestati separati dai rischi; stesso evento una sola volta con più
cause; un'area senza evidenze è MANCANTE, mai «senza rischi»; dati ignoti null (mai segnaposto né zero); VERIFICATO solo con
documento esaminato e datato, DICHIARATO con riferimento; CONFLITTO_FONTI con almeno due fonti documentali distinte ed esaminate
e evento null; COMPLETO solo con perimetro noto, tutte le aree dichiarate o non applicabili e nessun dato in sospeso; nessun
parere, garanzia o giudizio sul livello di rischio.
"""
import json
import os
import re
import sys

try:
    from scripts import risk_common as rc
except ImportError:  # esecuzione diretta: python3 scripts/validate_risk_identification.py file.json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import risk_common as rc

AREAS = ("operativa", "finanziaria", "tecnologica", "commerciale", "normativa")
RISK_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "PROPOSTA"}
CONTEXT_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "MANCANTE"}
AREA_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "MANCANTE", "NON_APPLICABILE"}
FORBIDDEN = rc.FORBIDDEN_COMMON | {"probability", "impact", "index", "inherent", "residual", "target", "treatments", "reviews",
                                   "controls", "owner", "owner_source", "due", "severity", "gravita"}
RISK_ID = re.compile(r"^R-\d{3,}$")
PROBLEM_ID = re.compile(r"^PR-\d{2,}$")


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    rc.walk_forbidden(doc, "$", errors, FORBIDDEN)
    tally = rc.Tally()
    if doc.get("analysis_type") != "elenco_rischi_identificati":
        errors.append("analysis_type: deve essere 'elenco_rischi_identificati'")
    outcome = rc.check_outcome_basics(doc, errors)
    rc.check_limits(doc, errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    if not rc.iso_full(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    for k in ("perimeter", "objective"):
        rc.check_labeled_text(ctx, k, "context", errors, tally, CONTEXT_STATUSES, complete=rc.COMPLETE_OK_CHOICE)

    # aree
    areas = doc.get("areas")
    area_status = {}
    if not isinstance(areas, list):
        errors.append("areas: elenco richiesto con le cinque aree (operativa, finanziaria, tecnologica, commerciale, normativa)")
        areas = []
    for i, a in enumerate(areas):
        tag = f"areas[{i}]"
        if not isinstance(a, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        name = a.get("area")
        if name not in AREAS:
            errors.append(f"{tag}.area: una tra {list(AREAS)}")
        elif name in area_status:
            errors.append(f"{tag}.area: area duplicata {name!r}")
        st = rc.check_fact(tag, a, errors, tally, allowed=AREA_STATUSES, complete=rc.COMPLETE_OK_CHOICE)
        if st in ("DICHIARATO", "VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE") and a.get("source") is None:
            errors.append(f"{tag}: un'area esaminata cita la fonte consultata (source); senza evidenze è MANCANTE, non «senza rischi»")
        if name in AREAS:
            area_status[name] = st
    for name in AREAS:
        if name not in area_status:
            errors.append(f"areas: manca l'area {name!r} (senza evidenze: voce MANCANTE)")

    # problemi già manifestati
    problems = doc.get("problems")
    pids = set()
    if not isinstance(problems, list):
        errors.append("problems: elenco richiesto (anche vuoto): i fatti già accaduti non sono rischi")
        problems = []
    for i, p in enumerate(problems):
        tag = f"problems[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        if not isinstance(p.get("id"), str) or not PROBLEM_ID.match(p["id"]) or p["id"] in pids:
            errors.append(f"{tag}.id: formato PR-nn univoco")
        pids.add(p.get("id"))
        rc.check_text(p, "description", tag, errors, required=True, datum=True)
        st = rc.check_fact(tag, p, errors, tally, allowed={"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"},
                           essential=False)   # i problemi già manifestati non sono il risultato di questa skill
        if st and p.get("source") is None:
            errors.append(f"{tag}.source: un problema già manifestato ha una fonte")

    # rischi
    risks = doc.get("risks")
    if not isinstance(risks, list):
        errors.append("risks: elenco richiesto (anche vuoto)")
        risks = []
    seen, events = set(), set()
    sts = []
    has_proposal = False
    for i, r in enumerate(risks):
        tag = f"risks[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not RISK_ID.match(rid):
            errors.append(f"{tag}.id: formato R-nnn")
        elif rid in seen:
            errors.append(f"{tag}.id: identificativo duplicato {rid!r}")
        seen.add(rid)
        if not rc.text(r.get("label")) or rc.placeholder(r.get("label")):
            errors.append(f"{tag}.label: titolo breve richiesto (non un segnaposto)")
        elif rc.MERIT.search(r["label"]):
            errors.append(f"{tag}.label: nessuna conclusione di merito o giudizio sul livello di rischio")
        area = r.get("area")
        if area is not None and area not in AREAS:
            errors.append(f"{tag}.area: una tra {list(AREAS)} oppure null")
        st = r.get("status")
        if st not in rc.STATUSES:
            errors.append(f"{tag}.status: stato {st!r} non ammesso; stati ammessi: {rc.VOC}")
            continue
        if st not in RISK_STATUSES:
            errors.append(f"{tag}.status: {st} non ammesso per un rischio; ammessi: {sorted(RISK_STATUSES)} "
                          "(senza origine dichiarata o documentale la voce è PROPOSTA con evento null)")
            continue
        sts.append(st)
        for k in ("event", "consequence"):
            rc.check_text(r, k, tag, errors, datum=True)
        causes = r.get("causes")
        if causes is not None:
            if not isinstance(causes, list) or not causes or not all(rc.text(c) and not rc.placeholder(c) for c in causes):
                errors.append(f"{tag}.causes: elenco non vuoto di testi veri oppure null (più cause per lo stesso evento)")
            elif any(rc.MERIT.search(c) for c in causes):
                errors.append(f"{tag}.causes: nessuna conclusione di merito o giudizio sul livello di rischio")
        ev = r.get("event")
        if st == "PROPOSTA":
            has_proposal = True
            if any(r.get(k) is not None for k in ("event", "causes", "consequence")) or r.get("source") is not None:
                errors.append(f"{tag}: una voce PROPOSTA non ha origine dichiarata o documentale: evento, cause, conseguenza e fonte null "
                              "(è una categoria da chiedere all'utente, non un rischio inventato)")
            if r.get("area") is None:
                errors.append(f"{tag}.area: una voce PROPOSTA indica l'area da esplorare")
            rel = r.get("related_problem_id")
            if rel is not None and rel not in pids:
                errors.append(f"{tag}.related_problem_id: problema inesistente nell'elenco")
            rc.check_fact(tag, r, errors, tally, allowed={"PROPOSTA"})
            continue
        if r.get("related_problem_id") is not None:
            errors.append(f"{tag}.related_problem_id: ammesso solo per una voce PROPOSTA")
        src = r.get("source")
        # documento citato e non esaminato: l'evento si scrive solo se l'utente lo dice; altrimenti null con
        # NON_VERIFICABILE o DA_CONFERMARE (non si inventa, non è una PROPOSTA: l'origine è dichiarata)
        unexamined = isinstance(src, dict) and src.get("kind") == "documento" and src.get("examined") is False
        event_unknown_ok = ev is None and st in ("NON_VERIFICABILE", "DA_CONFERMARE") and unexamined
        rc.check_fact(tag, r, errors, tally, datum=() if event_unknown_ok else ("event",), complete=rc.COMPLETE_OK_CHOICE)
        if event_unknown_ok:
            pass
        elif st != "CONFLITTO_FONTI":
            if not rc.text(ev):
                errors.append(f"{tag}.event: richiesto (null solo con CONFLITTO_FONTI, oppure con NON_VERIFICABILE o DA_CONFERMARE "
                              "se la fonte è un documento citato e non esaminato)")
            if r.get("source") is None:
                errors.append(f"{tag}.source: ogni rischio ha origine dichiarata o documentale (source); altrimenti PROPOSTA")
            ne = (ev or "").strip().lower()
            if ne and ne in events:
                errors.append(f"{tag}.event: duplicato di un altro rischio (stesso evento con cause diverse = un solo rischio con più cause)")
            events.add(ne)
        if r.get("area") in AREAS and area_status.get(r["area"]) in ("MANCANTE", "NON_APPLICABILE"):
            errors.append(f"{tag}.area: rischio in un'area {area_status[r['area']]}: l'area va registrata con la fonte consultata")

    rc.check_questions(doc, errors)

    def solid(r):
        return isinstance(r, dict) and r.get("status") in rc.SOLID and rc.text(r.get("event"))

    # risultato: almeno un rischio con evento VERIFICATO o DICHIARATO; dati dell'utente mancanti: nessuna voce oltre le PROPOSTA
    has_result = any(solid(r) for r in risks)
    data_missing = not any(s not in ("PROPOSTA",) for s in sts)
    # un'area dichiarata esaminata senza rischi né problemi porta una nota: nessun evento dichiarato non è assenza di rischio
    used = {r.get("area") for r in risks if isinstance(r, dict) and r.get("status") != "PROPOSTA"}
    for i, a in enumerate(areas):
        if isinstance(a, dict) and a.get("status") in ("DICHIARATO", "VERIFICATO") and a.get("area") not in used \
                and not rc.text(a.get("note")):
            errors.append(f"areas[{i}]: area esaminata senza rischi: nota richiesta («nessun evento dichiarato: non significa "
                          "assenza di rischio»)")
    blockers = []
    if ctx.get("perimeter") is None or ctx.get("objective") is None:
        blockers.append("perimetro o obiettivo ignoti")
    for name in AREAS:
        if area_status.get(name) not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"):
            blockers.append(f"area {name!r} senza evidenze o da confermare")
    if has_proposal:
        blockers.append("voci PROPOSTA ancora da chiedere all'utente")
    rc.finish(doc, outcome, errors, tally, has_result, data_missing, blockers)
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_risk_identification.py <elenco.json>", file=sys.stderr)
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
