#!/usr/bin/env python3
"""Valida una scheda di monitoraggio del rischio (indicatori, esiti di riesame e scadenze dichiarati, rischi emergenti).

Controlla forma, tracciabilità e coerenza di stati, fonti ed esiti, non la bontà del monitoraggio.
Regole: la scheda registra solo ciò che l'utente o un documento esaminato dichiara (indicatori, misure, soglie, esiti di riesame,
scadenze); nessuna valutazione di adeguatezza o di efficacia dei controlli, nessuna conclusione sul livello di rischio, nessun
confronto automatico fra misura e soglia, nessun trend; la storia dei riesami si conserva (voci in ordine di data, mai
retrodatate oltre la data della scheda); nessuna chiusura automatica (closure true solo con DECISIONE_APPROVATA e
approval_source); una soglia ha sempre l'origine dell'utente o di un documento; dati ignoti null (mai segnaposto né zero
inventato); VERIFICATO solo con documento esaminato e datato, DICHIARATO con riferimento; CONFLITTO_FONTI con almeno due fonti
documentali distinte ed esaminate e dato null; COMPLETO solo con ogni rischio riesaminato, indicatori misurati e nessun dato in
sospeso; nessun parere o garanzia.
"""
import json
import os
import re
import sys

try:
    from scripts import risk_common as rc
except ImportError:  # esecuzione diretta: python3 scripts/validate_risk_monitoring.py file.json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import risk_common as rc

RISK_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}
REVIEW_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "DECISIONE_APPROVATA"}
EMERGING_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "PROPOSTA"}
FORBIDDEN = rc.FORBIDDEN_COMMON | {"probability", "impact", "index", "inherent", "residual", "target", "severity", "controls",
                                   "effectiveness", "efficacia", "adequacy", "adeguatezza", "conclusion", "conclusione",
                                   "trend", "breach", "superata", "alert", "allarme", "treatments"}
# Valutazioni di adeguatezza, giudizi sull'efficacia, confronti misura-soglia e andamenti: mai nei campi
ADEQUACY = re.compile(
    r"\b(adegua\w+|inadegua\w+|sufficient\w*|insufficient\w*|efficace|efficaci|inefficac\w+|"
    r"fuori soglia|oltre (la )?soglia|sopra (la )?soglia|sotto (la )?soglia|soglia (superata|rispettata)|"
    r"rientr\w+ (nei|nella|nel)|peggiorat\w*|migliorat\w*|in aumento|in calo|sotto controllo)\b", re.IGNORECASE)
RISK_ID = re.compile(r"^R-\d{3,}$")


def _fact(tag, obj, errors, tally, **kw):
    return rc.check_fact(tag, obj, errors, tally, extra=ADEQUACY, **kw)


def _txt(obj, key, tag, errors, required=False, quotes=False):
    rc.check_text(obj, key, tag, errors, required, quotes=quotes)
    v = obj.get(key)
    scan = rc.unquoted(v) if quotes else v
    if isinstance(scan, str) and ADEQUACY.search(scan):
        errors.append(f"{tag}.{key}: nessuna valutazione di adeguatezza o di efficacia, nessun confronto con la soglia né andamento "
                      "(la scheda registra solo ciò che è dichiarato; le parole dell'utente si citano fra «» in change, evidence e note)")


def _ident(obj, tag, pattern, seen, errors, label):
    i = obj.get("id")
    if not isinstance(i, str) or not re.match(pattern, i):
        errors.append(f"{tag}.id: formato {label}")
    elif i in seen:
        errors.append(f"{tag}.id: identificativo duplicato {i!r}")
    seen.add(i)


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    rc.walk_forbidden(doc, "$", errors, FORBIDDEN)
    tally = rc.Tally()
    if doc.get("analysis_type") != "scheda_monitoraggio_rischi":
        errors.append("analysis_type: deve essere 'scheda_monitoraggio_rischi'")
    outcome = rc.check_outcome_basics(doc, errors)
    if isinstance(doc.get("outcome_reason"), str) and ADEQUACY.search(doc["outcome_reason"]):
        errors.append("outcome_reason: nessuna valutazione di adeguatezza o di efficacia né conclusione sul livello di rischio")
    rc.check_limits(doc, errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    as_of = ctx.get("as_of")
    if not rc.iso_full(as_of):
        errors.append("context.as_of: data ISO richiesta (data della scheda)")
    reg = doc.get("register_errors")
    if reg is not None and (not isinstance(reg, list) or not all(rc.text(x) and not rc.placeholder(x) for x in reg)):
        errors.append("register_errors: elenco di errori riportati dal validatore del registro (testi veri) oppure null se il registro non è stato fornito")

    # rischi riesaminati
    risks = doc.get("risks")
    if not isinstance(risks, list):
        errors.append("risks: elenco richiesto (anche vuoto) dei rischi del registro")
        risks = []
    rids, solid_ids, seen = set(), set(), set()
    for i, r in enumerate(risks):
        tag = f"risks[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _ident(r, tag, RISK_ID.pattern, seen, errors, "R-nnn")
        rids.add(r.get("id"))
        # evento ignoto (rischio indicato solo con l'identificativo): null con una nota, mai un testo che descrive l'assenza
        rc.check_text(r, "event", tag, errors, datum=True)
        if r.get("event") is None:
            if not rc.text(r.get("note")):
                errors.append(f"{tag}.event: null solo con una nota che dica che l'evento non è stato descritto (e una domanda)")
            tally.gap(f"{tag}.event (MANCANTE)")
        st = _fact(tag, r, errors, tally, allowed=RISK_STATUSES)
        if st and r.get("source") is None:
            errors.append(f"{tag}.source: il rischio cita la sua fonte (registro o dichiarazione)")
        if st in rc.SOLID:
            solid_ids.add(r.get("id"))

    # indicatori
    inds = doc.get("indicators")
    if not isinstance(inds, list):
        errors.append("indicators: elenco richiesto (anche vuoto)")
        inds = []
    iids, ind_sts = set(), []
    for i, ind in enumerate(inds):
        tag = f"indicators[{i}]"
        if not isinstance(ind, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _ident(ind, tag, r"^I-\d{2,}$", iids, errors, "I-nn")
        rc.check_text(ind, "name", tag, errors, required=True, datum=True)
        _txt(ind, "name", tag, errors)
        if ind.get("risk_id") is not None and ind["risk_id"] not in rids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        unit = ind.get("unit")
        if unit is not None and (not rc.text(unit) or rc.placeholder(unit)):
            errors.append(f"{tag}.unit: testo oppure null (non un segnaposto)")
        ind_sts.append(_fact(tag, ind, errors, tally,
                                     allowed={"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}))
        if ind.get("source") is None:
            errors.append(f"{tag}.source: l'indicatore è dichiarato dall'utente o da un documento (source); la skill non lo inventa")
        for part in ("measurement", "threshold"):
            p = ind.get(part)
            ptag = f"{tag}.{part}"
            if not isinstance(p, dict):
                errors.append(f"{ptag}: oggetto richiesto (value null e MANCANTE se ignoto)")
                continue
            _fact(ptag, p, errors, tally, datum=("value",))
            v = p.get("value")
            if v is not None:
                if not rc.num(v):
                    errors.append(f"{ptag}.value: numero finito oppure null")
                if p.get("source") is None:
                    errors.append(f"{ptag}: un valore ha sempre l'origine dell'utente o di un documento (source); la skill non lo ricava")
                if unit is None:
                    errors.append(f"{ptag}: con un valore l'unità dell'indicatore è richiesta (separare valore, unità e fonte)")
            if part == "measurement":
                mo = p.get("measured_on")
                if mo is not None and not rc.iso_partial(mo):
                    errors.append(f"{ptag}.measured_on: data AAAA, AAAA-MM o AAAA-MM-GG oppure null (mai testo libero)")
                if v is not None and mo is None:
                    errors.append(f"{ptag}.measured_on: una misura ha la sua data")
                if v is None and mo is not None and p.get("status") != "CONFLITTO_FONTI":
                    errors.append(f"{ptag}.measured_on: senza misura la data è null (salvo CONFLITTO_FONTI: la data comune ai "
                                  "valori in conflitto resta)")
                if rc.iso_full(as_of) and rc.iso_partial(mo) and len(mo) == 10 and mo > as_of:
                    errors.append(f"{ptag}.measured_on: data successiva alla data della scheda")

    # riesami: storia conservata
    revs = doc.get("reviews")
    if not isinstance(revs, list):
        errors.append("reviews: elenco richiesto (anche vuoto); le voci precedenti si conservano, si aggiunge un riesame")
        revs = []
    rvids, rev_sts, reviewed, last = set(), [], set(), None
    for i, rv in enumerate(revs):
        tag = f"reviews[{i}]"
        if not isinstance(rv, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _ident(rv, tag, r"^RV-\d{2,}$", rvids, errors, "RV-nn")
        d = rv.get("date")
        ds = rv.get("date_status")
        if d is None:
            # data del riesame non detta: null con date_status MANCANTE, mai la data della scheda; impedisce COMPLETO
            if ds != "MANCANTE":
                errors.append(f"{tag}.date: data non detta = null con date_status MANCANTE (mai la data della scheda)")
            tally.gap(f"{tag}.date (MANCANTE)")
        elif ds is not None and ds not in rc.SOLID:
            errors.append(f"{tag}.date_status: con una data, null oppure VERIFICATO, DICHIARATO o DECISIONE_APPROVATA")
        if d is not None and not rc.iso_full(d):
            errors.append(f"{tag}.date: data ISO (AAAA-MM-GG) oppure null con date_status MANCANTE")
        elif d is not None:
            if last is not None and d < last:
                errors.append(f"{tag}.date: i riesami si elencano in ordine di data (la storia non si riscrive né si riordina)")
            last = d
            if rc.iso_full(as_of) and d > as_of:
                errors.append(f"{tag}.date: riesame successivo alla data della scheda")
        if rv.get("risk_id") not in rids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        else:
            reviewed.add(rv["risk_id"])
        if rv.get("indicator_id") is not None and rv["indicator_id"] not in iids:
            errors.append(f"{tag}.indicator_id: indicatore inesistente nel documento")
        if rv.get("change") is None:
            # esito non dichiarato (per esempio solo misure): null con una nota; impedisce COMPLETO
            if not rc.text(rv.get("note")):
                errors.append(f"{tag}.change: esito o cambiamento dichiarato (testo), oppure null con una nota se l'utente non lo dice")
            tally.gap(f"{tag}.change (MANCANTE)")
        else:
            rc.check_text(rv, "change", tag, errors, quotes=True, datum=True)
            _txt(rv, "change", tag, errors, quotes=True)
        _txt(rv, "evidence", tag, errors, quotes=True)
        st = _fact(tag, rv, errors, tally, allowed=REVIEW_STATUSES)
        rev_sts.append(st)
        if st and rv.get("source") is None:
            errors.append(f"{tag}.source: l'esito del riesame lo dichiara l'utente o un documento (source)")
        asrc = rv.get("approval_source")
        if asrc is not None and (not rc.text(asrc) or rc.placeholder(asrc)):
            errors.append(f"{tag}.approval_source: riferimento (testo) oppure null (non un segnaposto)")
            asrc = None
        if not isinstance(rv.get("closure"), bool):
            errors.append(f"{tag}.closure: true o false")
        if st == "DECISIONE_APPROVATA" and not rc.text(asrc):
            errors.append(f"{tag}: DECISIONE_APPROVATA senza approval_source")
        if st != "DECISIONE_APPROVATA" and asrc is not None:
            errors.append(f"{tag}.approval_source: ammesso solo con DECISIONE_APPROVATA")
        if rv.get("closure") is True and not (st == "DECISIONE_APPROVATA" and rc.text(asrc)):
            errors.append(f"{tag}: chiusura del rischio solo con DECISIONE_APPROVATA e approval_source (nessuna chiusura automatica)")

    # scadenze dichiarate
    dls = doc.get("deadlines")
    if not isinstance(dls, list):
        errors.append("deadlines: elenco richiesto (anche vuoto)")
        dls = []
    dids, dl_sts = set(), []
    for i, dl in enumerate(dls):
        tag = f"deadlines[{i}]"
        if not isinstance(dl, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _ident(dl, tag, r"^S-\d{2,}$", dids, errors, "S-nn")
        rc.check_text(dl, "description", tag, errors, required=True, datum=True)
        _txt(dl, "description", tag, errors)
        if dl.get("risk_id") is not None and dl["risk_id"] not in rids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        if dl.get("due") is not None and not rc.iso_full(dl["due"]):
            errors.append(f"{tag}.due: data ISO (AAAA-MM-GG) oppure null (mai testo libero)")
        st = _fact(tag, dl, errors, tally, datum=("due",))
        dl_sts.append(st)
        if dl.get("due") is not None and st not in rc.SOLID:
            errors.append(f"{tag}: una scadenza è ammessa solo se VERIFICATO, DICHIARATO o DECISIONE_APPROVATA con fonte (non si inferisce)")

    # rischi emergenti
    em = doc.get("emerging_risks")
    if not isinstance(em, list):
        errors.append("emerging_risks: elenco richiesto (anche vuoto); vanno inseriti nel registro tramite risk-identification")
        em = []
    eids, has_prop = set(), False
    for i, e in enumerate(em):
        tag = f"emerging_risks[{i}]"
        if not isinstance(e, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        _ident(e, tag, r"^E-\d{2,}$", eids, errors, "E-nn")
        st = e.get("status")
        if st == "PROPOSTA":
            has_prop = True
            if e.get("description") is not None or e.get("source") is not None:
                errors.append(f"{tag}: una voce PROPOSTA non ha origine dichiarata o documentale: description e source null (nessun rischio inventato)")
            _fact(tag, e, errors, tally, allowed=EMERGING_STATUSES)
        else:
            rc.check_text(e, "description", tag, errors, required=True, datum=True)
            _txt(e, "description", tag, errors)
            _fact(tag, e, errors, tally, allowed=EMERGING_STATUSES)
            if st in rc.STATUSES and e.get("source") is None:
                errors.append(f"{tag}.source: un rischio emergente ha origine dichiarata o documentale; altrimenti PROPOSTA")

    rc.check_pending(doc, errors, tally, rids)
    rc.check_questions(doc, errors)

    # risultato: almeno un riesame, indicatore o scadenza utilizzabile; dati dell'utente mancanti: nessuna di queste voci
    has_result = any(s in rc.SOLID for s in rev_sts + ind_sts + dl_sts)
    data_missing = not (revs or inds or dls)
    blockers = []
    for rid in sorted(x for x in rids if isinstance(x, str)):
        if rid not in reviewed:
            blockers.append(f"nessun riesame dichiarato per {rid}")
    if not rids:
        blockers.append("rischi del registro assenti in risks")
    if has_prop:
        blockers.append("rischi emergenti PROPOSTA ancora da chiedere all'utente")
    if reg:
        blockers.append("errori del registro riportati in register_errors")
    rc.finish(doc, outcome, errors, tally, has_result, data_missing, blockers)
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_risk_monitoring.py <scheda.json>", file=sys.stderr)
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
