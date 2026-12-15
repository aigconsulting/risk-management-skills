#!/usr/bin/env python3
"""Valida un piano di opzioni di trattamento del rischio (opzioni proposte, costi ed effetti attesi dichiarati, decisioni approvate).

Controlla forma, tracciabilità e coerenza di stati, fonti ed esiti, non la bontà delle opzioni né la scelta.
Regole: ogni trattamento è PROPOSTA finché l'utente non dichiara una decisione con riferimento (DECISIONE_APPROVATA richiede
approval_source; l'accettazione di un rischio vale solo così); nessuna scelta o preferenza della skill; costo ed effetto atteso
non sono mai inventati (valore con unità e fonte dell'utente o di un documento, altrimenti null con MANCANTE); nessun residuo,
target, probabilità o impatto (sono di risk-assessment); proprietario e scadenza solo con approval_source; ogni trattamento
cita un rischio esistente; dati ignoti null (mai segnaposto né zero inventato); VERIFICATO solo con documento esaminato e datato,
DICHIARATO con riferimento; CONFLITTO_FONTI con almeno due fonti documentali distinte ed esaminate e dato null; COMPLETO solo
con le quattro opzioni considerate per ogni rischio e nessun dato di costo o effetto in sospeso; nessun parere o garanzia.
"""
import json
import os
import re
import sys

try:
    from scripts import risk_common as rc
except ImportError:  # esecuzione diretta: python3 scripts/validate_risk_treatment.py file.json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import risk_common as rc

OPTIONS = ("evitare", "ridurre", "condividere", "accettare")
TREATMENT_STATUSES = {"PROPOSTA", "DECISIONE_APPROVATA", "NON_APPLICABILE"}
RISK_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}
FORBIDDEN = rc.FORBIDDEN_COMMON | {"probability", "impact", "index", "inherent", "residual", "target", "controls", "reviews",
                                   "severity", "chosen", "selected", "scelta", "priority", "priorita", "risk_reduction",
                                   "riduzione_percentuale", "efficacy_percent", "efficacia_percentuale", "roi", "benefit"}
# Esiti attribuiti alla skill: nessun «il rischio scende a», nessun residuo, nessuna efficacia assoluta
CLAIM = re.compile(
    r"\b((riduc\w+|abbatt\w+|elimin\w+|azzer\w+|annull\w+)\s+(il|del|dal|dello)\s+rischio|rischio\s+(residuo|target)|"
    r"pi[uù] efficac\w*|molto efficac\w*|risolutiv\w*|definitiv\w*|pi[uù] economic\w*|meno costos\w*)\b", re.IGNORECASE)
# Variazioni quantitative di probabilità, impatto, rischio o efficacia (frazioni, multipli, percentuali): sono valutazioni
# (residuo o target) che spettano a risk-assessment. Un effetto dichiarato dall'utente in questi termini si riporta solo come
# citazione fra «» in expected_effect.description, con un'avvertenza in limits.
QUANT = re.compile(
    r"(\b(dimezz\w+|raddoppi\w+|triplic\w+|azzer\w+)|\b(riduc|abbatt|diminu|tagli|abbass)\w*\s+(del|di|dello)\s+\d+|"
    r"\b\d+([.,]\d+)?\s*(%|per\s*cento)|\bun\s+(terzo|quarto|decimo)\b|\bdella\s+metà\b)", re.IGNORECASE)
CLAIM_ALL = re.compile(CLAIM.pattern + "|" + QUANT.pattern, re.IGNORECASE)
RISK_ID = re.compile(r"^R-\d{3,}$")
TREAT_ID = re.compile(r"^T-\d{2,}$")


def _txt(obj, key, tag, errors, required=False, quotes=False):
    rc.check_text(obj, key, tag, errors, required, quotes=quotes)
    v = obj.get(key)
    scan = rc.unquoted(v) if quotes else v
    if isinstance(scan, str) and CLAIM.search(scan):
        errors.append(f"{tag}.{key}: nessun esito, residuo, target o confronto di efficacia o costo attribuito dalla skill "
                      "(l'effetto atteso è un dato dichiarato dall'utente nel campo expected_effect)")
    elif isinstance(scan, str) and QUANT.search(scan):
        errors.append(f"{tag}.{key}: una variazione di probabilità, impatto o efficacia espressa come frazione o percentuale "
                      "si riporta solo come citazione dell'utente fra «» in expected_effect.description, con avvertenza in limits")
        return False
    return isinstance(v, str) and QUANT.search(v) is not None


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    rc.walk_forbidden(doc, "$", errors, FORBIDDEN)
    tally = rc.Tally()
    if doc.get("analysis_type") != "piano_opzioni_trattamento":
        errors.append("analysis_type: deve essere 'piano_opzioni_trattamento'")
    outcome = rc.check_outcome_basics(doc, errors)
    limits_ok = rc.check_limits(doc, errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    if not rc.iso_full(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    rc.check_text(ctx, "currency", "context", errors)
    currency = ctx.get("currency") if rc.text(ctx.get("currency")) else None

    # rischi da trattare (riferimento al registro: la loro identificazione è di risk-identification)
    risks = doc.get("risks")
    if not isinstance(risks, list):
        errors.append("risks: elenco richiesto (anche vuoto) dei rischi da trattare")
        risks = []
    rids, solid_ids = set(), set()
    for i, r in enumerate(risks):
        tag = f"risks[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not RISK_ID.match(rid):
            errors.append(f"{tag}.id: formato R-nnn")
        elif rid in rids:
            errors.append(f"{tag}.id: identificativo duplicato {rid!r}")
        rids.add(rid)
        if not rc.text(r.get("event")) or rc.placeholder(r.get("event")):
            errors.append(f"{tag}.event: testo richiesto (non un segnaposto)")
        elif rc.MERIT.search(r["event"]):
            errors.append(f"{tag}.event: nessuna conclusione di merito o giudizio sul livello di rischio")
        st = rc.check_fact(tag, r, errors, tally, allowed=RISK_STATUSES)
        if st and r.get("source") is None:
            errors.append(f"{tag}.source: il rischio da trattare cita la sua fonte (registro o dichiarazione)")
        if st in rc.SOLID:
            solid_ids.add(rid)

    # trattamenti
    treatments = doc.get("treatments")
    if not isinstance(treatments, list):
        errors.append("treatments: elenco richiesto (anche vuoto)")
        treatments = []
    tids = set()
    by_risk = {}
    cost_effect_ok = True
    quoted_quant = False
    for i, t in enumerate(treatments):
        tag = f"treatments[{i}]"
        if not isinstance(t, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        if not isinstance(t.get("id"), str) or not TREAT_ID.match(t["id"]) or t["id"] in tids:
            errors.append(f"{tag}.id: formato T-nn univoco")
        tids.add(t.get("id"))
        if t.get("risk_id") not in rids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        opt = t.get("option")
        if opt not in OPTIONS:
            errors.append(f"{tag}.option: una tra {list(OPTIONS)}")
        if not rc.text(t.get("description")) or rc.placeholder(t.get("description")):
            errors.append(f"{tag}.description: testo richiesto (non un segnaposto)")
        else:
            _txt(t, "description", tag, errors)
        st = t.get("status")
        if st not in rc.STATUSES:
            errors.append(f"{tag}.status: stato {st!r} non ammesso; stati ammessi: {rc.VOC}")
        elif st not in TREATMENT_STATUSES:
            errors.append(f"{tag}.status: {st} non ammesso per un trattamento; ammessi: {sorted(TREATMENT_STATUSES)} "
                          "(PROPOSTA finché manca la decisione approvata con riferimento)")
        src = t.get("source")
        if src is not None:
            rc.check_source(src, f"{tag}.source", errors, tally)
        asrc = t.get("approval_source")
        if asrc is not None and (not rc.text(asrc) or rc.placeholder(asrc)):
            errors.append(f"{tag}.approval_source: riferimento della decisione (testo) oppure null (non un segnaposto)")
            asrc = None
        if st == "DECISIONE_APPROVATA" and not rc.text(asrc):
            errors.append(f"{tag}: DECISIONE_APPROVATA senza approval_source (l'accettazione o la scelta valgono solo con il riferimento dichiarato dall'utente)")
        if st != "DECISIONE_APPROVATA" and asrc is not None:
            errors.append(f"{tag}.approval_source: ammesso solo con DECISIONE_APPROVATA")
        if st == "NON_APPLICABILE" and src is None:
            errors.append(f"{tag}.source: un'opzione NON_APPLICABILE cita la dichiarazione dell'utente o il documento che lo dice")
        for k in ("owner", "due"):
            if t.get(k) is not None and not rc.text(asrc):
                errors.append(f"{tag}.{k}: assegnazione senza approval_source (non inferire proprietari o scadenze)")
        if t.get("owner") is not None and (not rc.text(t["owner"]) or rc.placeholder(t["owner"])):
            errors.append(f"{tag}.owner: testo oppure null (non un segnaposto)")
        if t.get("due") is not None and not rc.iso_full(t["due"]):
            errors.append(f"{tag}.due: data ISO (AAAA-MM-GG) oppure null")
        dep = t.get("dependencies")
        if dep is not None and (not isinstance(dep, list) or not all(rc.text(x) and not rc.placeholder(x) for x in dep)):
            errors.append(f"{tag}.dependencies: elenco di testi veri oppure null")
        _txt(t, "note", tag, errors, quotes=True)

        # costo ed effetto atteso: dati dichiarati, mai inventati
        cost = t.get("cost")
        if not isinstance(cost, dict):
            errors.append(f"{tag}.cost: oggetto {{value, unit, status, source, note}} richiesto (value null e MANCANTE se ignoto)")
            cost_effect_ok = False
        else:
            cs = rc.check_fact(f"{tag}.cost", cost, errors, tally, datum=("value",), extra=CLAIM_ALL)
            v, u = cost.get("value"), cost.get("unit")
            if v is not None:
                if not rc.num(v) or v < 0:
                    errors.append(f"{tag}.cost.value: numero finito >= 0 oppure null")
                elif v == 0 and cs not in rc.SOLID:
                    errors.append(f"{tag}.cost.value: zero ammesso solo se dichiarato o verificato con fonte (non per riempire un dato ignoto)")
                if cost.get("source") is None:
                    errors.append(f"{tag}.cost: un costo ha sempre l'origine dell'utente o di un documento (source); la skill non lo stima")
                if not rc.text(u) or rc.placeholder(u):
                    errors.append(f"{tag}.cost.unit: valuta richiesta con un importo")
                elif currency is not None and u != currency:
                    errors.append(f"{tag}.cost.unit: {u!r} diversa dalla valuta della scheda {currency!r} (nessuna conversione)")
            elif u is not None:
                errors.append(f"{tag}.cost.unit: senza importo l'unità è null")
            if cs not in rc.SOLID and cs != "NON_APPLICABILE":
                cost_effect_ok = False
        eff = t.get("expected_effect")
        if not isinstance(eff, dict):
            errors.append(f"{tag}.expected_effect: oggetto {{description, status, source, note}} richiesto (description null e MANCANTE se ignoto)")
            cost_effect_ok = False
        else:
            es = rc.check_fact(f"{tag}.expected_effect", eff, errors, tally, datum=("description",), extra=CLAIM_ALL)
            if _txt(eff, "description", f"{tag}.expected_effect", errors, quotes=True):
                quoted_quant = True
            if eff.get("description") is not None and eff.get("source") is None:
                errors.append(f"{tag}.expected_effect: l'effetto atteso lo dichiara l'utente o un documento (source); la skill non lo inventa")
            if es not in rc.SOLID and es != "NON_APPLICABILE":
                cost_effect_ok = False
        if t.get("risk_id") in rids and opt in OPTIONS:
            by_risk.setdefault(t["risk_id"], {})
            if opt in by_risk[t["risk_id"]]:
                errors.append(f"{tag}.option: opzione {opt!r} già presente per {t['risk_id']} (un solo trattamento per opzione: più misure vanno nella descrizione)")
            by_risk[t["risk_id"]][opt] = st

    if quoted_quant and not any(isinstance(x, str) and re.search(r"effett", x, re.IGNORECASE) for x in (doc.get("limits") or [])):
        errors.append("limits: un effetto dichiarato come variazione quantitativa («dimezza…», «del 30%») richiede un'avvertenza "
                      "in limits (è la stima di chi la dichiara, non un residuo né un target)")
    rc.check_pending(doc, errors, tally, rids)
    qs = doc.get("questions")
    if qs is not None and (not isinstance(qs, list) or not all(rc.text(q) and not rc.placeholder(q) for q in qs)):
        errors.append("questions: elenco di testi veri (non segnaposto) oppure null")

    usable_core = any(rid in solid_ids and by_risk.get(rid) for rid in rids)
    data_missing = not risks
    if outcome:
        rc.check_outcome_rules(outcome, errors, tally, usable_core, data_missing)
    if outcome == "COMPLETO":
        for rid in sorted(x for x in rids if isinstance(x, str)):
            if rid not in solid_ids:
                errors.append(f"outcome COMPLETO: il rischio {rid} non è VERIFICATO, DICHIARATO o DECISIONE_APPROVATA")
            missing = [o for o in OPTIONS if o not in by_risk.get(rid, {})]
            if missing:
                errors.append(f"outcome COMPLETO richiede le quattro opzioni considerate per {rid}: mancano {missing}")
        if not cost_effect_ok:
            errors.append("outcome COMPLETO incompatibile con costi o effetti attesi non dichiarati o non verificati")
        if not limits_ok:
            errors.append("outcome COMPLETO richiede limits non vuoto")
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_risk_treatment.py <piano.json>", file=sys.stderr)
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
