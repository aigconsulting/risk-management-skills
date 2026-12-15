"""Regole condivise dai validatori delle schede di gestione del rischio (contesto, identificazione, trattamento, monitoraggio).

Solo libreria standard. Controlla forma, tracciabilità e coerenza di stati, fonti ed esiti, non la bontà del contenuto.
Regole comuni: stati dal vocabolario skills-core 0.4.0; dati ignoti null (mai segnaposto né zero inventato, il rifiuto dei
segnaposto vale solo per il valore intero del campo); VERIFICATO solo con documento esaminato e datato; DICHIARATO con
riferimento; DECISIONE_APPROVATA con riferimento dell'approvazione; CONFLITTO_FONTI solo con almeno due fonti documentali
distinte ed esaminate e dato null; nessuna conclusione di merito, garanzia, parere o dichiarazione di conformità nei campi.
"""
import math
import re
from datetime import date

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
BLOCKED = {"BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
SOLID = {"VERIFICATO", "DICHIARATO", "DECISIONE_APPROVATA"}
NO_VALUE = {"MANCANTE", "NON_APPLICABILE", "CONFLITTO_FONTI"}   # stati che richiedono dato null
UNRESOLVED = {"MANCANTE", "DA_CONFERMARE", "CONFLITTO_FONTI", "NON_VERIFICABILE"}
SOURCE_KINDS = {"documento", "messaggio_utente"}
VOC = ", ".join(sorted(STATUSES))
OUT = ", ".join(sorted(OUTCOMES))

PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
PLACEHOLDER = re.compile(
    r"^\s*(n\.?\s?d\.?|n/?a|tbd|todo|-+|—|\?+|\.\.\.|nessuna|nessuno|ignot[oa]|unknown|"
    r"non (indicat[oa]|fornit[oa]|disponibile|specificat[oa]|noto|nota)|da (definire|indicare|compilare))\s*\.?\s*$",
    re.IGNORECASE)
# Conclusioni di merito, garanzie, pareri, dichiarazioni di conformità e giudizi sul livello di rischio: mai nei campi.
# «consigli…» non scatta sul nome di un organo: né «Consiglio»/«Consigli» con l'iniziale maiuscola come parola intera, né
# «consiglio» seguito da «di amministrazione», «direttivo» e simili. «Consigliamo», «consigliato», «ti consiglio» restano vietati.
ORGANS = r"(?:di\s+amministrazione|d'amministrazione|direttivo|di\s+gestione|di\s+sorveglianza|generale|comunale|regionale|di\s+stato|dei\s+ministri)"
MERIT = re.compile(
    r"\b(garantit\w*|(?!(?-i:Consigli(?:o)?\b))consigli\w*\b(?!\s+" + ORGANS + r")|raccomand\w*|parere|sicuramente|ottimale|conviene|migliore|migliori|"
    r"preferibile|da preferire|conform[ei] a|certificazione di conformit\w+|certificato di conformit\w+|"
    r"rischio\s+(alto|medio|basso|elevato|critico|trascurabile|accettabile|tollerabile|null[oa]|assente|inesistente)|livello di rischio|"
    r"sotto controllo|priorit[aà]\s+(alta|bassa|massima))\b",
    re.IGNORECASE)
# Testo dell'utente citato fra «»: nei campi che ammettono citazioni (note, change, evidence, effetto dichiarato) non si scansiona.
QUOTED = re.compile(r"«[^»]*»")
# Frasi-segnaposto dentro un testo (non solo come valore intero): un dato ignoto è null con il suo stato, non una descrizione.
PLACEHOLDER_PHRASE = re.compile(
    r"\b(non descritt\w+|non (?:ancora )?(?:indicat|specificat|fornit|precisat)\w+ (?:dall'utente|nel messaggio)|"
    r"indicat\w+ (?:dall'utente )?solo con (?:l'|il |la |un |una )?(?:identificativo|codice|sigla|id\b|numero)|"
    r"(?:evento|descrizione|data) (?:ignot[oa]|non not[oa]|sconosciut[oa]|da (?:definire|descrivere|indicare|precisare)))",
    re.IGNORECASE)
FORBIDDEN_COMMON = {
    "fascia", "rating", "band", "bands", "livello_rischio", "risk_level", "expected_loss", "perdita_attesa",
    "probability_percent", "probabilita_percentuale", "garantito", "guarantee", "garanzia", "parere", "consulenza",
    "raccomandazione", "recommendation", "conformita", "compliance", "certificazione", "ranking", "classifica",
    "best_option", "preferred", "preferito", "punteggio", "score",
}


def iso_full(v):
    if not isinstance(v, str) or not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return False
    try:
        date.fromisoformat(v)
        return True
    except ValueError:
        return False


def iso_partial(v):
    """AAAA, AAAA-MM o AAAA-MM-GG."""
    if not isinstance(v, str) or not PARTIAL_DATE.match(v):
        return False
    try:
        date.fromisoformat(v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01"))
        return True
    except ValueError:
        return False


def text(v):
    return isinstance(v, str) and v.strip() != ""


def placeholder(v):
    return isinstance(v, str) and bool(PLACEHOLDER.match(v))


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def walk_forbidden(node, path, errors, forbidden):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(k, str) and k.lower() in forbidden:
                errors.append(f"{path}.{k}: campo non ammesso in questa scheda (nessuna valutazione, fascia, garanzia, parere, "
                              "conformità o classifica; ciò che appartiene a un'altra skill resta lì)")
            walk_forbidden(v, f"{path}.{k}", errors, forbidden)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk_forbidden(v, f"{path}[{i}]", errors, forbidden)


class Tally:
    """Raccoglie, durante la validazione, ciò che serve alle regole sull'esito."""

    def __init__(self):
        self.unexamined_doc = False   # documento citato e non esaminato
        self.unresolved = False       # MANCANTE, DA_CONFERMARE, CONFLITTO_FONTI, NON_VERIFICABILE
        self.source_flag = False      # CONFLITTO_FONTI o NON_VERIFICABILE


def check_source(src, tag, errors, tally=None):
    """Fonte {kind, ref, date, examined}. Restituisce True se è un oggetto con ref valido."""
    if not isinstance(src, dict) or not text(src.get("ref")) or placeholder(src.get("ref")):
        errors.append(f"{tag}: oggetto con ref (testo) oppure null")
        return False
    if src.get("kind") not in SOURCE_KINDS:
        errors.append(f"{tag}.kind: uno tra {sorted(SOURCE_KINDS)}")
    if src.get("date") is not None and not iso_partial(src.get("date")):
        errors.append(f"{tag}.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null")
    if not isinstance(src.get("examined"), bool):
        errors.append(f"{tag}.examined: true o false")
    elif src.get("kind") == "messaggio_utente" and src.get("examined") is True:
        errors.append(f"{tag}: un messaggio dell'utente non è un documento esaminato (examined false)")
    elif src.get("kind") == "documento" and src.get("examined") is False and tally is not None:
        tally.unexamined_doc = True
    return True


def unquoted(v):
    """Il testo senza le citazioni dell'utente fra «»."""
    return QUOTED.sub("«»", v) if isinstance(v, str) else v


def check_text(obj, key, tag, errors, required=False, extra=None, quotes=False, datum=False):
    """Testo non segnaposto e senza conclusioni di merito (né frasi del filtro `extra`); null ammesso se non obbligatorio.

    quotes: il testo dell'utente citato fra «» non si scansiona (vale per note, change, evidence ed effetti dichiarati).
    datum: il campo è un dato (evento, descrizione, esito); rifiuta anche le frasi-segnaposto dentro il testo.
    """
    v = obj.get(key)
    if v is None:
        if required:
            errors.append(f"{tag}.{key}: richiesto")
        return
    if not text(v) or placeholder(v):
        errors.append(f"{tag}.{key}: testo oppure null se non fornito (non un segnaposto)")
        return
    scan = unquoted(v) if quotes else v
    if datum and PLACEHOLDER_PHRASE.search(v):
        errors.append(f"{tag}.{key}: un dato ignoto è null con il suo stato e una nota, non un testo che descrive l'assenza "
                      "(«non descritto», «indicato solo con l'identificativo»)")
    elif MERIT.search(scan):
        errors.append(f"{tag}.{key}: nessuna conclusione di merito, parere, garanzia, conformità o giudizio sul livello di rischio "
                      "(le avvertenze vanno in limits; le parole dell'utente si citano fra «» solo in note, change ed evidence)")
    elif extra is not None and extra.search(scan):
        errors.append(f"{tag}.{key}: frase non ammessa in questa scheda (nessuna valutazione, esito o confronto attribuiti dalla skill; "
                      "le avvertenze vanno in limits)")


def check_fact(tag, obj, errors, tally, datum=(), allowed=None, extra=None):
    """Controlli comuni a ogni voce con stato e fonte. `datum` = chiavi del dato: null solo con MANCANTE,
    NON_APPLICABILE o CONFLITTO_FONTI; con questi stati il dato è null. Restituisce lo stato (o None)."""
    if not isinstance(obj, dict):
        errors.append(f"{tag}: oggetto richiesto")
        return None
    st = obj.get("status")
    if st not in STATUSES:
        errors.append(f"{tag}.status: stato {st!r} non ammesso; stati ammessi: {VOC}")
        return None
    if allowed is not None and st not in allowed:
        errors.append(f"{tag}.status: {st} non ammesso qui; ammessi: {sorted(allowed)}")
    src = obj.get("source")
    src_ok = check_source(src, f"{tag}.source", errors, tally) if src is not None else False
    if st == "VERIFICATO" and not (src_ok and src.get("kind") == "documento" and src.get("examined") is True
                                   and iso_partial(src.get("date"))):
        errors.append(f"{tag}: VERIFICATO richiede un documento esaminato e datato (una dichiarazione in chat non è mai VERIFICATO)")
    if st == "DICHIARATO" and not src_ok:
        errors.append(f"{tag}: DICHIARATO richiede un riferimento (messaggio o data) in source.ref")
    if st == "DECISIONE_APPROVATA" and not src_ok:
        errors.append(f"{tag}: DECISIONE_APPROVATA richiede il riferimento dell'approvazione in source.ref")
    conf = obj.get("conflict_sources")
    if st == "CONFLITTO_FONTI":
        good = []
        if isinstance(conf, list):
            for j, c in enumerate(conf):
                if check_source(c, f"{tag}.conflict_sources[{j}]", errors, tally) and c.get("kind") == "documento" \
                        and c.get("examined") is True:
                    good.append(c["ref"])
        if len(set(good)) < 2:
            errors.append(f"{tag}: CONFLITTO_FONTI richiede almeno due fonti documentali distinte ed esaminate in conflict_sources")
    elif conf is not None:
        errors.append(f"{tag}.conflict_sources: ammesso solo con stato CONFLITTO_FONTI")
    if datum:
        has = any(obj.get(k) is not None for k in datum)
        if st in NO_VALUE and has:
            errors.append(f"{tag}: con stato {st} il dato deve essere null")
        if st not in NO_VALUE and not has:
            errors.append(f"{tag}: dato null richiede stato MANCANTE, NON_APPLICABILE o CONFLITTO_FONTI (un dato ignoto non è zero né un valore presunto)")
    if st in UNRESOLVED:
        tally.unresolved = True
    if st in ("CONFLITTO_FONTI", "NON_VERIFICABILE"):
        tally.source_flag = True
    check_text(obj, "note", tag, errors, extra=extra, quotes=True)
    return st


def check_limits(doc, errors):
    lim = doc.get("limits")
    if not (isinstance(lim, list) and lim and all(text(x) and not placeholder(x) for x in lim)):
        errors.append("limits: elenco non vuoto di limiti e avvertenze (testo vero, non segnaposto) richiesto")
        return False
    return True


def check_outcome_basics(doc, errors):
    """Esito ammesso e motivo. Restituisce l'esito (o None)."""
    outcome = doc.get("outcome")
    reason = doc.get("outcome_reason")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: esito {outcome!r} non ammesso; esiti ammessi: {OUT}")
        return None
    if outcome != "COMPLETO":
        if not text(reason):
            errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")
        elif placeholder(reason):
            errors.append("outcome_reason: motivo reale richiesto, non un segnaposto")
    if isinstance(reason, str) and MERIT.search(reason):
        errors.append("outcome_reason: nessuna conclusione di merito, parere o garanzia (le avvertenze vanno in limits)")
    return outcome


def check_outcome_rules(outcome, errors, tally, usable_core, data_missing):
    """Regole PARZIALE / BLOCCATO_DA_DATI / BLOCCATO_DA_FONTI / COMPLETO comuni.

    usable_core: almeno un elemento essenziale con stato VERIFICATO, DICHIARATO o DECISIONE_APPROVATA.
    data_missing: un blocco essenziale è vuoto o solo MANCANTE (dato che l'utente può fornire in chat).
    BLOCCATO_DA_DATI ha la precedenza: se manca un dato che l'utente può dare, l'esito è questo anche se manca pure un documento.
    """
    source_issue = tally.source_flag or tally.unexamined_doc
    if outcome == "PARZIALE" and not usable_core:
        errors.append("outcome PARZIALE richiede almeno un elemento essenziale VERIFICATO, DICHIARATO o DECISIONE_APPROVATA; "
                      "altrimenti BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI")
    if outcome in BLOCKED and usable_core:
        errors.append(f"outcome {outcome}: c'è almeno un elemento essenziale utilizzabile, l'esito è PARZIALE")
    if outcome == "BLOCCATO_DA_FONTI" and not usable_core:
        if not source_issue:
            errors.append("outcome BLOCCATO_DA_FONTI richiede un dato CONFLITTO_FONTI o NON_VERIFICABILE oppure un documento citato "
                          "e non esaminato; altrimenti BLOCCATO_DA_DATI")
        elif data_missing:
            errors.append("outcome BLOCCATO_DA_FONTI: mancano dati che l'utente può dare in chat; la precedenza è BLOCCATO_DA_DATI "
                          "e il documento mancante va nel motivo")
    if outcome == "BLOCCATO_DA_DATI" and not usable_core and not data_missing and source_issue:
        errors.append("outcome BLOCCATO_DA_DATI: i dati ci sono e l'unico ostacolo sono le fonti: BLOCCATO_DA_FONTI")
    if outcome == "COMPLETO":
        if tally.unresolved:
            errors.append("outcome COMPLETO incompatibile con dati MANCANTE, DA_CONFERMARE, CONFLITTO_FONTI o NON_VERIFICABILE")
        if tally.unexamined_doc:
            errors.append("outcome COMPLETO incompatibile con documenti citati e non esaminati")
        if not usable_core:
            errors.append("outcome COMPLETO richiede elementi essenziali VERIFICATO, DICHIARATO o DECISIONE_APPROVATA")


def check_pending(doc, errors, tally, risk_ids=None):
    """Decisioni pendenti {id D-nn, decision, decider, decider_source, status[, risk_id]}; chi decide solo se una fonte lo indica."""
    pend = doc.get("pending_decisions")
    if not isinstance(pend, list):
        errors.append("pending_decisions: elenco richiesto (anche vuoto)")
        return []
    pids = set()
    for i, p in enumerate(pend):
        tag = f"pending_decisions[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        if not isinstance(p.get("id"), str) or not re.match(r"^D-\d{2,}$", p["id"]) or p["id"] in pids:
            errors.append(f"{tag}.id: formato D-nn univoco")
        pids.add(p.get("id"))
        check_text(p, "decision", tag, errors, required=True)
        check_text(p, "decider", tag, errors)
        if p.get("status") not in ("DA_CONFERMARE", "PROPOSTA"):
            errors.append(f"{tag}.status: DA_CONFERMARE oppure PROPOSTA")
        if risk_ids is not None and p.get("risk_id") is not None and p["risk_id"] not in risk_ids:
            errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        ds = p.get("decider_source")
        if ds is not None:
            check_source(ds, f"{tag}.decider_source", errors, tally)
        if p.get("decider") is not None and ds is None:
            errors.append(f"{tag}.decider: chi decide solo se una fonte lo indica (decider_source); altrimenti null")
        if p.get("decider") is None and ds is not None:
            errors.append(f"{tag}.decider_source: senza decider la fonte è null")
    return pend
