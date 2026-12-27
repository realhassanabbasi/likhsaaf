"""Generate aligned Roman Urdu stress cases with the standard library.

One line per pattern: domain, English, clean, natural, short, gold phrases.
All slot values and labels are independent of the library being evaluated.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = """Areeba Salman Hina Faraz Zoya Hamza Amina Junaid Sara Asad
Mahnoor Zain Ayesha Bilal Maria Fahad Alina Talha Hafsa Danish
Sana Imran Sidra Waleed Iqra Saad Marium Shahid Saba Rehan
Mehwish Usman Saira Rizwan Kinza Raza Anum Ahmed Fatima Hassan
Nida Ali Iman Faisal Laiba Umar Aiman Amna Hira Kamran""".split()

# Use phrases that fit every action, including negative instructions.
TIMES = [
    ("today", "aaj", "aj", "aj"),
    ("tomorrow", "kal", "kal", "kl"),
    ("tonight", "aaj raat", "aj raat", "aj rat"),
    ("tomorrow morning", "kal subah", "kal subha", "kl sbh"),
    ("in the evening", "shaam ko", "sham ko", "sham ko"),
    ("this week", "is hafte", "is haftay", "is hfty"),
    ("on Friday", "jumma ko", "jumme ko", "jume ko"),
    ("after lunch", "khane ke baad", "khanay k baad", "khany k bd"),
]
for hour in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    TIMES.extend([
        (f"at {hour} today", f"aaj {hour} baje", f"aj {hour} bajay", f"aj {hour} bjy"),
        (f"at {hour} tomorrow", f"kal {hour} baje", f"kal {hour} bje", f"kl {hour} bjy"),
    ])
for hour in (4, 5, 6, 7, 8, 9, 10, 11):
    TIMES.append((f"after {hour}", f"{hour} baje ke baad",
                  f"{hour} bajay k baad", f"{hour} bje k bd"))

# Individual subjects stay in English for everyday code-mixing. A slash
# introduces a Roman translation where the English noun would sound stilted.
SUBJECTS = {
    "study": "maths|biology|physics|history|Urdu|chemistry|geography|English|economics|computer science",
    "travel": "Multan|Murree|Lahore|Karachi|Islamabad|Quetta|Peshawar|Sialkot|Rawalpindi|Abbottabad",
    "file": "invoice|report|draft|contract|timetable|receipt|form|certificate|resume|proposal",
    "food": "biryani|karahi|daal|pulao|haleem|nihari|korma|saag|soup|chana chaat",
    "home": "kitchen|lounge|balcony|store room|garage|garden|hall|guest room|terrace|bedroom",
    "device": "phone|tablet|laptop|computer|camera|smart TV|router|printer|smartwatch|scanner",
    "shopping": "school bag|suitcase|wallet|jacket|charger|umbrella|watch|water bottle|lunch box|notebook",
    "event": "meeting|workshop|match|class|interview|seminar|training session|rehearsal|webinar|orientation",
    "payments": "rent/kiraye|electricity/bijli|gas|water/paani|internet|phone|hostel|tuition|cable|transport",
    "privacy": "address|phone number|email|location|password|photo|signature|ID card|account number|voice note",
}


def patterns():
    for line in (HERE / "patterns.psv").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        domain, *parts = line.split("|")
        if len(parts) != 5 or domain not in SUBJECTS:
            raise ValueError("bad pattern: " + line)
        yield domain, parts[:4], parts[4].split(";") if parts[4] else []


def generate(scale="full"):
    # The smaller profiles cut the name/time combinations, keeping all
    # domains, constructions and subjects. IDs stay stable across profiles.
    times, names = {"sample": (1, 1), "medium": (20, 10), "full": (40, 50)}[scale]
    for pid, (domain, forms, negs) in enumerate(patterns()):
        for sid, subject in enumerate(SUBJECTS[domain].split("|")):
            en, ru = subject.split("/")[0], subject.split("/")[-1]
            for tid, time in enumerate(TIMES[:times]):
                numbers = [w for w in time[0].split() if w.isdigit()]
                for nid in range(names):
                    name = NAMES[(nid + sid + pid) % len(NAMES)]
                    texts = [f"{name}, {when} " + template.format(x=en if i == 0 else ru)
                             for i, (when, template) in enumerate(zip(time, forms))]
                    yield {
                        "id": f"syn-{pid:02}-{sid}-{tid:02}-{nid:02}",
                        "domain": domain, "template": pid, "synthetic": True,
                        "english": texts[0], "clean": texts[1],
                        "natural": texts[2], "abbreviated": texts[3],
                        "negations": negs, "numbers": numbers,
                    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", choices=("sample", "medium", "full"), default="full")
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        for row in generate(args.scale):
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
