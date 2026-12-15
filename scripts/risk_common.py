"""Regole condivise dai validatori delle schede di gestione del rischio (contesto, identificazione, trattamento, monitoraggio).

Solo libreria standard. Controlla forma, tracciabilità e coerenza di stati, fonti ed esiti, non la bontà del contenuto.
Regole comuni: esiti unici con precedenza scritta (check_outcome_rules; per COMPLETO i fatti VERIFICATO, le scelte o
segnalazioni dell'organizzazione anche DICHIARATO con riferimento al messaggio: complete_ok); stati dal vocabolario skills-core 0.4.0; dati ignoti null (mai segnaposto né zero inventato, il rifiuto dei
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
# Esiti unici del catalogo. Fatti (evidenze di efficacia, misure, esiti dei riesami, costi ed effetti attesi, dati tratti da
# documenti): COMPLETO solo con VERIFICATO, DECISIONE_APPROVATA con riferimento o NON_APPLICABILE dichiarato; DICHIARATO è
# una dichiarazione non esaminata, quindi una lacuna aperta che porta a PARZIALE.
COMPLETE_OK = {"VERIFICATO", "DECISIONE_APPROVATA", "NON_APPLICABILE"}
# Scelte o segnalazioni dell'organizzazione, di cui l'utente è la fonte (voci del contesto, orizzonte, base dell'impatto,
# criteri, perimetro e obiettivo, aree dichiarate esaminate, rischi segnalati o forniti): per COMPLETO basta anche DICHIARATO
# con riferimento al messaggio dell'utente (complete_ok). I validatori passano questo insieme solo per quei campi.
COMPLETE_OK_CHOICE = COMPLETE_OK | {"DICHIARATO"}
MAX_QUESTIONS = 3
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


def complete_ok(status, src, ok=COMPLETE_OK):
    """Lo stato di un dato essenziale consente COMPLETO? DICHIARATO vale solo se `ok` lo ammette (COMPLETE_OK_CHOICE) e la
    fonte è un messaggio dell'utente con riferimento e senza reported_by: l'utente stesso è la fonte della scelta o della
    segnalazione. Un DICHIARATO tratto da un documento o riferito da un terzo resta una lacuna."""
    if status not in ok:
        return False
    if status == "DICHIARATO":
        return (isinstance(src, dict) and src.get("kind") == "messaggio_utente" and text(src.get("ref"))
                and not placeholder(src.get("ref")) and src.get("reported_by") is None)
    return True


class Tally:
    """Raccoglie, durante la validazione, ciò che serve alle regole sull'esito."""

    def __init__(self):
        self.unexamined_doc = False   # documento citato e non esaminato (fonte inaccessibile o non fornita)
        self.unresolved = False       # MANCANTE, DA_CONFERMARE, CONFLITTO_FONTI, NON_VERIFICABILE
        self.source_flag = False      # CONFLITTO_FONTI o NON_VERIFICABILE
        self.gaps = []                # dati essenziali con stato che non consente COMPLETO (complete_ok): «percorso (STATO)»
        self.approval_unexamined = [] # DECISIONE_APPROVATA con atto citato e non esaminato (approval_examined false)

    def gap(self, label):
        self.gaps.append(label)


def check_source(src, tag, errors, tally=None):
    """Fonte {kind, ref, date, examined[, reported_by]}. reported_by: il terzo che ha riferito il dato all'utente («me l'ha
    detto l'agente»): resta una dichiarazione dell'utente, mai VERIFICATO. Restituisce True se è un oggetto con ref valido."""
    if not isinstance(src, dict) or not text(src.get("ref")) or placeholder(src.get("ref")):
        errors.append(f"{tag}: oggetto con ref (testo) oppure null")
        return False
    if src.get("kind") not in SOURCE_KINDS:
        errors.append(f"{tag}.kind: uno tra {sorted(SOURCE_KINDS)}")
    if src.get("date") is not None and not iso_partial(src.get("date")):
        errors.append(f"{tag}.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null")
    rb = src.get("reported_by")
    if rb is not None and (not text(rb) or placeholder(rb)):
        errors.append(f"{tag}.reported_by: chi ha riferito il dato all'utente (testo, per esempio «agente assicurativo») oppure null")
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
    datum: il campo è un dato (evento, descrizione, esito); rifiuta anche le frasi-segnaposto dentro il testo, salvo che la
    voce abbia stato MANCANTE, NON_APPLICABILE o CONFLITTO_FONTI (la descrizione nomina allora il dato che manca).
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
    # con MANCANTE, NON_APPLICABILE o CONFLITTO_FONTI la descrizione dice quale dato manca: lì la frase è ammessa
    if datum and obj.get("status") not in NO_VALUE and PLACEHOLDER_PHRASE.search(v):
        errors.append(f"{tag}.{key}: un dato ignoto è null con il suo stato e una nota, non un testo che descrive l'assenza "
                      "(«non descritto», «indicato solo con l'identificativo»)")
    elif MERIT.search(scan):
        errors.append(f"{tag}.{key}: nessuna conclusione di merito, parere, garanzia, conformità o giudizio sul livello di rischio "
                      "(le avvertenze vanno in limits; le parole dell'utente si citano fra «» solo in note, change ed evidence)")
    elif extra is not None and extra.search(scan):
        errors.append(f"{tag}.{key}: frase non ammessa in questa scheda (nessuna valutazione, esito o confronto attribuiti dalla skill; "
                      "le avvertenze vanno in limits)")


def check_fact(tag, obj, errors, tally, datum=(), allowed=None, extra=None, essential=True, complete=COMPLETE_OK):
    """Controlli comuni a ogni voce con stato e fonte. `datum` = chiavi del dato: null solo con MANCANTE,
    NON_APPLICABILE o CONFLITTO_FONTI; con questi stati il dato è null. `essential`: lo stato conta per l'esito
    (fuori da `complete` è una lacuna che impedisce COMPLETO). `complete`: COMPLETE_OK per i fatti, COMPLETE_OK_CHOICE per le
    scelte o segnalazioni dell'organizzazione (DICHIARATO con riferimento al messaggio basta). Restituisce lo stato (o None)."""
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
    # l'atto di approvazione citato e non esaminato non è un «documento non esaminato»: lo regola approval_examined
    src_tally = None if st == "DECISIONE_APPROVATA" else tally
    src_ok = check_source(src, f"{tag}.source", errors, src_tally) if src is not None else False
    if st == "VERIFICATO" and not (src_ok and src.get("kind") == "documento" and src.get("examined") is True
                                   and iso_partial(src.get("date"))):
        errors.append(f"{tag}: VERIFICATO richiede un documento esaminato e datato (una dichiarazione in chat non è mai VERIFICATO)")
    if st == "DICHIARATO" and not src_ok:
        errors.append(f"{tag}: DICHIARATO richiede un riferimento (messaggio o data) in source.ref")
    if st == "DECISIONE_APPROVATA" and not src_ok:
        errors.append(f"{tag}: DECISIONE_APPROVATA richiede il riferimento dell'approvazione in source.ref")
    check_approval(obj, tag, errors, tally, st)
    if st == "NON_APPLICABILE" and not src_ok:
        errors.append(f"{tag}: NON_APPLICABILE va dichiarato dall'utente o da un documento (source con riferimento)")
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
    if essential and not complete_ok(st, src, complete):
        tally.gap(f"{tag} ({st})")
    check_text(obj, "note", tag, errors, extra=extra, quotes=True)
    return st


def check_labeled_text(ctx, key, tag, errors, tally, allowed, complete=COMPLETE_OK):
    """Testo di contesto (obiettivo, perimetro) con `<key>_status` e `<key>_source` facoltativi. `complete` come in check_fact.

    Senza stato il testo vale come dichiarazione non tracciata e impedisce COMPLETO. Con stato: null solo con MANCANTE;
    DA_CONFERMARE riporta il testo dell'utente quando è vago o incerto («tutta l'azienda, non so dire altro»).
    """
    v, st, src = ctx.get(key), ctx.get(f"{key}_status"), ctx.get(f"{key}_source")
    full = f"{tag}.{key}"
    check_text(ctx, key, tag, errors, datum=True)
    if st is None:
        if src is not None:
            errors.append(f"{full}_source: senza {key}_status la fonte è null")
        tally.gap(f"{full} ({'MANCANTE' if v is None else 'senza stato'})")
        return None
    st = check_fact(full, {"status": st, "source": src, "value": v}, errors, tally, datum=("value",), allowed=allowed,
                    complete=complete)
    if st == "DA_CONFERMARE" and v is None:
        errors.append(f"{full}: DA_CONFERMARE riporta il testo dell'utente (vago o incerto); se non c'è, MANCANTE")
    return st


def check_limits(doc, errors):
    lim = doc.get("limits")
    if not (isinstance(lim, list) and lim and all(text(x) and not placeholder(x) for x in lim)):
        errors.append("limits: elenco non vuoto di limiti e avvertenze (testo vero, non segnaposto) richiesto")
        return False
    return True


def check_approval(obj, tag, errors, tally, status=None):
    """Atto di approvazione (delibera, verbale) di una DECISIONE_APPROVATA: regola unica del contratto comune.

    Il riferimento dichiarato dall'utente basta per DECISIONE_APPROVATA e non impedisce COMPLETO, ma la voce dice con
    approval_examined se l'atto è stato esaminato: true solo se l'atto è in source come documento esaminato e datato;
    false (atto citato e non esaminato) richiede un'avvertenza in limits (check_approval_limits).
    """
    st = obj.get("status") if status is None else status
    ae = obj.get("approval_examined")
    if st != "DECISIONE_APPROVATA":
        if ae is not None:
            errors.append(f"{tag}.approval_examined: ammesso solo con DECISIONE_APPROVATA")
        return
    if not isinstance(ae, bool):
        errors.append(f"{tag}.approval_examined: true o false richiesto con DECISIONE_APPROVATA (l'atto di approvazione citato "
                      "è stato esaminato?)")
        return
    src = obj.get("source")
    examined_doc = (isinstance(src, dict) and src.get("kind") == "documento" and src.get("examined") is True
                    and iso_partial(src.get("date")))
    if ae and not examined_doc:
        errors.append(f"{tag}.approval_examined: true solo se l'atto di approvazione è in source come documento esaminato e datato")
    if not ae:
        if isinstance(src, dict) and src.get("kind") == "documento" and src.get("examined") is True:
            errors.append(f"{tag}.approval_examined: l'atto in source è stato esaminato: true")
        tally.approval_unexamined.append(tag)


def check_approval_limits(doc, errors, tally):
    """Un atto di approvazione citato e non esaminato va dichiarato in limits («… citato e non esaminato»)."""
    if not tally.approval_unexamined:
        return
    lim = doc.get("limits")
    if not (isinstance(lim, list) and any(isinstance(x, str) and re.search(r"non esaminat", x, re.IGNORECASE) for x in lim)):
        errors.append("limits: un atto di approvazione citato e non esaminato (approval_examined false in "
                      f"{', '.join(tally.approval_unexamined[:3])}) richiede un'avvertenza in limits che lo dica («… non esaminato»)")


def finish(doc, outcome, errors, tally, has_result, data_missing, blockers=()):
    """Controlli finali comuni: richieste rifiutate, avvertenza per gli atti di approvazione non esaminati, regole sull'esito."""
    check_refused(doc, errors)
    check_approval_limits(doc, errors, tally)
    if outcome:
        check_outcome_rules(outcome, errors, tally, has_result, data_missing, blockers)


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


def check_questions(doc, errors):
    """Domande per l'utente: al massimo MAX_QUESTIONS testi veri, oppure null."""
    qs = doc.get("questions")
    if qs is None:
        return
    if not isinstance(qs, list) or not all(text(q) and not placeholder(q) for q in qs):
        errors.append("questions: elenco di testi veri (non segnaposto) oppure null")
    elif len(qs) > MAX_QUESTIONS:
        errors.append(f"questions: al massimo {MAX_QUESTIONS} domande (le più bloccanti); il resto va in pending_decisions o nel motivo")


def check_outcome_rules(outcome, errors, tally, has_result, data_missing, blockers=()):
    """Esiti unici del catalogo, con precedenza scritta (vedi references/risk-contract.md, «Esiti»).

    has_result: la skill ha prodotto almeno un risultato (definito da ciascun validatore).
    data_missing: nessun risultato è possibile perché mancano dati che l'utente può dare in chat.
    blockers: lacune proprie della skill che impediscono COMPLETO (testi brevi).
    1. BLOCCATO_DA_DATI se nessun risultato e mancano dati dell'utente (precedenza: il documento mancante va nel motivo).
    2. BLOCCATO_DA_FONTI se nessun risultato e l'unico ostacolo sono le fonti (dato essenziale CONFLITTO_FONTI o
       NON_VERIFICABILE, documento citato e non esaminato o inaccessibile).
    3. PARZIALE se almeno un risultato e almeno una lacuna (dati essenziali che non consentono COMPLETO, documenti non esaminati,
       lacune proprie della skill).
    4. COMPLETO se almeno un risultato e nessuna lacuna.
    """
    source_issue = tally.source_flag or tally.unexamined_doc
    gaps = list(blockers) + list(tally.gaps)
    if tally.unexamined_doc:
        gaps.append("documento citato e non esaminato")
    if outcome in BLOCKED and has_result:
        errors.append(f"outcome {outcome}: c'è almeno un risultato della skill, l'esito è PARZIALE (o COMPLETO senza lacune)")
    if outcome == "BLOCCATO_DA_FONTI" and not has_result:
        if not source_issue:
            errors.append("outcome BLOCCATO_DA_FONTI richiede un dato essenziale CONFLITTO_FONTI o NON_VERIFICABILE oppure una fonte "
                          "citata e non esaminata o inaccessibile; altrimenti BLOCCATO_DA_DATI")
        elif data_missing:
            errors.append("outcome BLOCCATO_DA_FONTI: mancano dati che l'utente può dare in chat; la precedenza è BLOCCATO_DA_DATI "
                          "e il documento mancante va nel motivo")
    if outcome == "BLOCCATO_DA_DATI" and not has_result and not data_missing and source_issue:
        errors.append("outcome BLOCCATO_DA_DATI: i dati ci sono e l'unico ostacolo sono le fonti: BLOCCATO_DA_FONTI")
    if outcome == "PARZIALE":
        if not has_result:
            errors.append("outcome PARZIALE richiede almeno un risultato della skill; altrimenti BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI")
        elif not gaps:
            errors.append("outcome PARZIALE senza lacune aperte: l'esito è COMPLETO")
    if outcome == "COMPLETO":
        if not has_result:
            errors.append("outcome COMPLETO richiede almeno un risultato della skill")
        if gaps:
            shown = "; ".join(gaps[:6]) + (f"; e altre {len(gaps) - 6}" if len(gaps) > 6 else "")
            errors.append("outcome COMPLETO incompatibile con lacune aperte (dati essenziali non VERIFICATO, DECISIONE_APPROVATA o "
                          "NON_APPLICABILE dichiarato, né DICHIARATO con riferimento al messaggio per le scelte o le segnalazioni "
                          f"dell'organizzazione, o lacune della skill): {shown}")


def check_risk_refs(obj, tag, errors, rids, required=True):
    """Riferimento ai rischi: risk_id (uno) oppure risk_ids (elenco di almeno due rischi distinti, per una voce comune a più
    rischi: i costi non si sommano). Restituisce l'elenco degli identificativi citati."""
    one, many = obj.get("risk_id"), obj.get("risk_ids")
    if one is not None and many is not None:
        errors.append(f"{tag}: risk_id oppure risk_ids, non entrambi")
        return []
    if many is not None:
        if not isinstance(many, list) or len(many) < 2 or len(set(map(str, many))) != len(many):
            errors.append(f"{tag}.risk_ids: elenco di almeno due rischi distinti (per un solo rischio risk_id)")
            return []
        bad = [r for r in many if r not in rids]
        if bad:
            errors.append(f"{tag}.risk_ids: rischi inesistenti nel documento {bad}")
        return [r for r in many if r in rids]
    if one is None:
        if required:
            errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        return []
    if one not in rids:
        errors.append(f"{tag}.risk_id: rischio inesistente nel documento")
        return []
    return [one]


REFUSAL_CATEGORIES = {
    "certificazione_conformita", "perdita_attesa", "fasce_soglie", "livello_rischio", "valutazione", "responsabili_scadenze",
    "scelta_accettazione", "garanzia", "adeguatezza_controlli", "chiusura_cancellazione", "altro",
}


def check_refused(doc, errors):
    """Richieste rifiutate {request, category, reason, redirect}: campo strutturato, facoltativo (assente o null = nessuna).

    È escluso dalla scansione dei divieti (MERIT e filtri delle skill): request riporta le parole dell'utente («dichiara
    la conformità a ISO 31000», «il rischio è basso?»), reason dice perché la skill non lo fa, redirect a chi o a quale
    skill rivolgersi (testo o null).
    """
    rr = doc.get("refused_requests")
    if rr is None:
        return
    if not isinstance(rr, list):
        errors.append("refused_requests: elenco di {request, category, reason, redirect} oppure null")
        return
    for i, r in enumerate(rr):
        tag = f"refused_requests[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{tag}: oggetto richiesto")
            continue
        extra = set(r) - {"request", "category", "reason", "redirect"}
        if extra:
            errors.append(f"{tag}: chiavi non previste {sorted(extra)}")
        for k in ("request", "reason"):
            if not text(r.get(k)) or placeholder(r.get(k)):
                errors.append(f"{tag}.{k}: testo richiesto (non un segnaposto)")
        if r.get("category") not in REFUSAL_CATEGORIES:
            errors.append(f"{tag}.category: una tra {sorted(REFUSAL_CATEGORIES)}")
        rd = r.get("redirect")
        if rd is not None and (not text(rd) or placeholder(rd)):
            errors.append(f"{tag}.redirect: testo oppure null")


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
