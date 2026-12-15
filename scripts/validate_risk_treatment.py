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


def _inherit(part, t, st):
    """Costo o effetto NON_APPLICABILE di un'opzione NON_APPLICABILE: vale la fonte che dichiara l'opzione non praticabile."""
    if st == "NON_APPLICABILE" and isinstance(part, dict) and part.get("status") == "NON_APPLICABILE" and part.get("source") is None \
            and isinstance(t.get("source"), dict):
        return dict(part, source=t["source"])
    return part


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    rc.walk_forbidden(doc, "$", errors, FORBIDDEN)
    tally = rc.Tally()
    if doc.get("analysis_type") != "piano_opzioni_trattamento":
        errors.append("analysis_type: deve essere 'piano_opzioni_trattamento'")
    outcome = rc.check_outcome_basics(doc, errors)
    rc.check_limits(doc, errors)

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
        rc.check_text(r, "event", tag, errors, required=True, datum=True)
        st = rc.check_fact(tag, r, errors, tally, allowed=RISK_STATUSES, complete=rc.COMPLETE_OK_CHOICE)   # rischio fornito dall'utente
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
    quoted_quant = False
    for i, t in enumerate(treatments):
        tag = f"treatments[{i}]"
        if not isinstance(t, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        if not isinstance(t.get("id"), str) or not TREAT_ID.match(t["id"]) or t["id"] in tids:
            errors.append(f"{tag}.id: formato T-nn univoco")
        tids.add(t.get("id"))
        refs = rc.check_risk_refs(t, tag, errors, rids)   # risk_ids per un'opzione comune a più rischi (costi non sommati)
        opt = t.get("option")
        if opt not in OPTIONS:
            errors.append(f"{tag}.option: una tra {list(OPTIONS)}")
        rc.check_text(t, "description", tag, errors, required=True, datum=True)
        _txt(t, "description", tag, errors)
        st = t.get("status")
        if st not in rc.STATUSES:
            errors.append(f"{tag}.status: stato {st!r} non ammesso; stati ammessi: {rc.VOC}")
        elif st not in TREATMENT_STATUSES:
            errors.append(f"{tag}.status: {st} non ammesso per un trattamento; ammessi: {sorted(TREATMENT_STATUSES)} "
                          "(PROPOSTA finché manca la decisione approvata con riferimento)")
        src = t.get("source")
        if src is not None:
            # l'atto di approvazione citato e non esaminato è regolato da approval_examined, non blocca come documento mancante
            rc.check_source(src, f"{tag}.source", errors, tally if st != "DECISIONE_APPROVATA" else None)
        asrc = t.get("approval_source")
        if asrc is not None and (not rc.text(asrc) or rc.placeholder(asrc)):
            errors.append(f"{tag}.approval_source: riferimento della decisione (testo) oppure null (non un segnaposto)")
            asrc = None
        if st == "DECISIONE_APPROVATA" and not rc.text(asrc):
            errors.append(f"{tag}: DECISIONE_APPROVATA senza approval_source (l'accettazione o la scelta valgono solo con il riferimento dichiarato dall'utente)")
        rc.check_approval(t, tag, errors, tally, st)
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
        else:
            cs = rc.check_fact(f"{tag}.cost", _inherit(cost, t, st), errors, tally, datum=("value",), extra=CLAIM_ALL)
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
            quotes = cost.get("quotes")
            if quotes is not None:
                # più offerte alternative per la stessa opzione: non sono un conflitto fra fonti sullo stesso dato; il costo
                # resta null e MANCANTE finché l'organizzazione non sceglie l'offerta
                if v is not None or cs != "MANCANTE":
                    errors.append(f"{tag}.cost.quotes: con più offerte alternative value è null e lo stato MANCANTE finché non si sceglie")
                if not isinstance(quotes, list) or len(quotes) < 2:
                    errors.append(f"{tag}.cost.quotes: elenco di almeno due offerte {{value, unit, status, source, note}}")
                else:
                    for j, q in enumerate(quotes):
                        qtag = f"{tag}.cost.quotes[{j}]"
                        rc.check_fact(qtag, q, errors, tally, datum=("value",), allowed={"VERIFICATO", "DICHIARATO"},
                                           extra=CLAIM_ALL)
                        if not isinstance(q, dict):
                            continue
                        if not rc.num(q.get("value")) or q["value"] < 0:
                            errors.append(f"{qtag}.value: numero finito >= 0")
                        if q.get("source") is None:
                            errors.append(f"{qtag}.source: ogni offerta ha la sua fonte")
                        if not rc.text(q.get("unit")) or (currency is not None and q.get("unit") != currency):
                            errors.append(f"{qtag}.unit: valuta della scheda richiesta")
        eff = t.get("expected_effect")
        if not isinstance(eff, dict):
            errors.append(f"{tag}.expected_effect: oggetto {{description, status, source, note}} richiesto (description null e MANCANTE se ignoto)")
        else:
            rc.check_fact(f"{tag}.expected_effect", _inherit(eff, t, st), errors, tally, datum=("description",), extra=CLAIM_ALL)
            if _txt(eff, "description", f"{tag}.expected_effect", errors, quotes=True):
                quoted_quant = True
            if eff.get("description") is not None and eff.get("source") is None:
                errors.append(f"{tag}.expected_effect: l'effetto atteso lo dichiara l'utente o un documento (source); la skill non lo inventa")
        for rid in refs if opt in OPTIONS else []:
            by_risk.setdefault(rid, {})
            if opt in by_risk[rid]:
                errors.append(f"{tag}.option: opzione {opt!r} già presente per {rid} (un solo trattamento per opzione: più misure "
                              "vanno nella descrizione, più offerte in cost.quotes)")
            by_risk[rid][opt] = st

    if quoted_quant and not any(isinstance(x, str) and re.search(r"effett", x, re.IGNORECASE) for x in (doc.get("limits") or [])):
        errors.append("limits: un effetto dichiarato come variazione quantitativa («dimezza…», «del 30%») richiede un'avvertenza "
                      "in limits (è la stima di chi la dichiara, non un residuo né un target)")
    rc.check_pending(doc, errors, tally, rids)
    rc.check_questions(doc, errors)

    # risultato: almeno un rischio utilizzabile con almeno un trattamento; dati dell'utente mancanti: nessun rischio da trattare
    has_result = any(rid in solid_ids and by_risk.get(rid) for rid in rids)
    data_missing = not risks
    blockers = []
    for rid in sorted(x for x in rids if isinstance(x, str)):
        if rid not in solid_ids:
            blockers.append(f"rischio {rid} non utilizzabile")
        missing = [o for o in OPTIONS if o not in by_risk.get(rid, {})]
        if missing:
            blockers.append(f"opzioni non considerate per {rid}: {missing}")
    rc.finish(doc, outcome, errors, tally, has_result, data_missing, blockers)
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
