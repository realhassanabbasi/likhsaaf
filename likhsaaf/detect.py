"""Script and code-mixing detection for Roman Urdu / Hinglish / English text."""
import re

URDU_SCRIPT = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
TOKEN = re.compile(r"[A-Za-z']+|[\u0600-\u06FF]+|[\u0900-\u097F]+")

# Words that mark Roman-script Urdu/Hindi (shared spoken language).
ROMAN_MARKERS = {
    "mujhe", "mujhy", "tumhe", "tumhy", "aap", "ap", "nahi", "nhi", "hai", "ha",
    "hain", "karni", "krni", "karna", "krna", "karo", "kro", "kal", "aaj", "aj",
    "lekin", "lakin", "magar", "kyun", "kya", "kia", "kaise", "kesy", "kab",
    "kahan", "kaun", "kon", "bahut", "bohat", "bht", "acha", "theek", "sahi",
    "jaldi", "samajh", "pata", "pta", "batao", "btao", "baat", "kaam", "kam",
    "mera", "meri", "tera", "teri", "tumhara", "aapka", "apka", "uska", "uski",
    "hum", "tum", "main", "mein", "ko", "se", "sy", "par", "wala", "wali",
    "raha", "rha", "rahi", "gaya", "gya", "aaya", "aya", "hua", "kiya", "diya",
    "chahiye", "chahye", "bhej", "bhejo", "msg", "mat", "na", "bilkul", "kabhi",
    "zaroor", "shayad", "pehle", "baad", "saath", "sath", "liye", "lye",
    "bhai", "dost", "ghar", "khana", "paani", "pani", "chai", "shukriya",
    "assalamualaikum", "aoa", "inshallah", "mashallah", "alhamdulillah",
    "maza", "khush", "naraz", "pareshan", "yaad", "koshish", "lagta", "milta",
    "chalo", "ruko", "jao", "aao", "likho", "parho", "seekho", "samjhao",
    "dunga", "dungi", "karunga", "hoga", "hogi", "tha", "thi", "abhi", "phir",
    "kitna", "kitne", "kitni", "waqt", "subah", "shaam", "raat", "din",
}
# Leans Hinglish (Hindi-side) vs Roman Urdu (Urdu-side) — heuristic only.
HINGLISH_MARKERS = {"mera", "tera", "kaisa", "kaisi", "kaise", "ladka", "ladki",
                    "dost", "bhai", "yaar", "arre", "accha", "theek", "matlab",
                    "samjha", "samjhi", "bol", "bolo", "sun", "dekho", "chalo"}
URDU_MARKERS = {"mujhy", "nhi", "krni", "assalamualaikum", "aoa", "inshallah",
                "mashallah", "alhamdulillah", "shukriya", "meharbani", "ustad",
                "ammi", "abbu", "khuda", "allah", "jazakallah", "jzk"}
ENGLISH_MARKERS = {
    "the", "a", "an", "please", "send", "cancel", "meeting", "boss", "salary",
    "message", "call", "file", "book", "ticket", "order", "report", "notes",
    "photo", "video", "class", "teacher", "student", "office", "group",
    "forward", "mention", "rude", "before", "after", "tomorrow", "today",
    "do", "not", "don't", "never", "no", "yes", "thanks", "thank", "you",
    "i", "we", "he", "she", "they", "my", "your", "is", "are", "was", "were",
    "will", "would", "can", "cannot", "can't", "should", "must", "and", "or",
    "but", "with", "without", "for", "to", "from", "in", "on", "at", "of",
}


def _classify_token(tok):
    low = tok.lower()
    if URDU_SCRIPT.search(tok):
        return "urdu_script"
    if DEVANAGARI.search(tok):
        return "devanagari"
    if low in ROMAN_MARKERS:
        return "roman"
    if low in ENGLISH_MARKERS:
        return "english"
    return "unknown"


def detect(text):
    """Return script/language detection with code-mix spans.

    Returns dict: language (roman_urdu|hinglish|english|urdu_script|
    devanagari|mixed|unknown), script, spans [{text,label}], ratios.
    """
    tokens = TOKEN.findall(text or "")
    if not tokens:
        return {"language": "unknown", "script": "none", "spans": [],
                "roman_ratio": 0.0, "english_ratio": 0.0, "urdu_script_ratio": 0.0}
    labels = [_classify_token(t) for t in tokens]
    n = len(tokens)
    roman = labels.count("roman") / n
    english = labels.count("english") / n
    urdu_s = labels.count("urdu_script") / n
    deva = labels.count("devanagari") / n

    # Merge consecutive same-label tokens into spans.
    spans = []
    for tok, lab in zip(tokens, labels):
        if spans and spans[-1]["label"] == lab:
            spans[-1]["text"] += " " + tok
        else:
            spans.append({"text": tok, "label": lab})

    low_tokens = [t.lower() for t in tokens]
    hinglish_hits = sum(1 for t in low_tokens if t in HINGLISH_MARKERS)
    urdu_hits = sum(1 for t in low_tokens if t in URDU_MARKERS)

    if urdu_s >= 0.5:
        language, script = "urdu_script", "arabic"
    elif deva >= 0.5:
        language, script = "devanagari", "devanagari"
    elif roman >= 0.25 and english >= 0.25:
        language = "hinglish" if hinglish_hits > urdu_hits else "roman_urdu"
        script = "roman"
    elif roman >= 0.2:
        language = "hinglish" if hinglish_hits > urdu_hits + 1 else "roman_urdu"
        script = "roman"
    elif english >= 0.3:
        language, script = "english", "roman"
    elif urdu_s > 0:
        language, script = "mixed", "mixed"
    else:
        language, script = "unknown", "roman"
    return {
        "language": language,
        "script": script,
        "spans": spans,
        "roman_ratio": round(roman, 3),
        "english_ratio": round(english, 3),
        "urdu_script_ratio": round(urdu_s, 3),
        "code_mixed": roman >= 0.15 and english >= 0.15,
    }
