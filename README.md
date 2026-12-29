# LikhSaaf

**AI ko humari wali typing samjhao** — teach the AI how we actually type.

Your chatbot doesn't understand how Pakistan and India actually type.
Hundreds of millions of people prompt in Roman Urdu / Hinglish chat spelling —
`mujhy`, `krni`, `nhi` — and models quietly drop the most important word in
the sentence: **nahi** (not).

A December 2026 evaluation of Roman Urdu understanding
([roman-urdu-frontier-model-blindspot](https://huggingface.co/datasets/mahnoor26/roman-urdu-frontier-model-blindspot),
30 intents × 4 variants) measured it:

| Input form | Accuracy |
|---|---|
| English | 93.33% |
| Clean Roman Urdu | 92.78% |
| Natural Roman Urdu | 73.89% |
| Abbreviated Roman Urdu | 60.00% |
| **Negation, abbreviated** | **35.42%** |

Clean text is fine. Real typing is not. LikhSaaf is a zero-dependency Python
guard that sits between your users and your LLM:

1. **Normalizes** messy spelling — `mujhy → mujhe`, `krni → karni`, `msg → message`
2. **Shields negations and constraints** — `rude na lage`, `salary mention nahi karni`
   are extracted into a protected block the model is told never to drop or reverse
3. **Detects** script and code-mixing (Roman Urdu / Hinglish / English / Urdu script)
4. **Estimates token cost per script** — Urdu script costs ~1.52× English tokens,
   Devanagari ~2.65× (measured Dec 2026); Roman script is usually cheapest
5. **Wraps** the message with a reply-script rule, so the model answers in the
   script the user actually used

## Hero example

```console
$ likhsaaf check "mujhy kal wali meeting cancel krni hai, boss ko msg bhej do lekin rude bilkul na lage, aur salary wali baat mention nhi krni"
Language: roman_urdu (script: roman, code-mixed)
Original:   mujhy kal wali meeting cancel krni hai, boss ko msg bhej do lekin rude bilkul na lage, aur salary wali baat mention nhi krni
Normalized: mujhe kal wali meeting cancel karni hai, boss ko message bhej do lekin rude bilkul na lage, aur salary wali baat mention nahi karni
Changes:    mujhy->mujhe, krni->karni, msg->message, nhi->nahi
Negation shields (2): "bilkul na lage"; "nahi karni"
Constraints: boss ko message bhej do lekin rude bilkul na lage
Token estimate (approx): english=33, roman_urdu=36, hinglish=36, urdu_script=50, devanagari=87  -> cheapest: english
```

```console
$ likhsaaf wrap "mujhy kal wali meeting cancel krni hai, boss ko msg bhej do lekin rude bilkul na lage, aur salary wali baat mention nhi krni"
The user wrote in Roman Urdu/Hinglish chat spelling. Read their message carefully — negations and constraints below are mandatory.

User message (spelling cleaned):
mujhe kal wali meeting cancel karni hai, boss ko message bhej do lekin rude bilkul na lage, aur salary wali baat mention nahi karni

Protected (do not drop or reverse any of these):
- Negations that MUST be honoured: "bilkul na lage"; "nahi karni"
- Constraints: boss ko message bhej do lekin rude bilkul na lage

Reply in Roman Urdu (Urdu written in English letters), the same script the user used. Do not switch to Urdu script or English.
```

Send that wrapped prompt to any LLM. No API key needed for LikhSaaf itself —
it is pure standard-library Python.

## Install

```bash
pip install git+https://github.com/realhassanabbasi/likhsaaf
```

## Use as a library

```python
from likhsaaf import wrap, analyze

prompt = wrap("mujhy kal meeting cancel krni hai, salary mention nhi krni")
report = analyze("bhai 5000 rupay bhej do, kisi ko mt btana")
report["shield"]["negations"]   # ['mat batana']
report["shield"]["numbers"]     # ['5000 rupay']
```

CLI: `likhsaaf check|wrap "<text>" [--json] [--no-normalize]`,
`likhsaaf bench` runs the preservation bench over the bundled dataset.

## The dataset is the asset

`data/intents.jsonl` ships 110 everyday chat intents × 4 forms
(English / clean Roman / natural / abbreviated) with negation and number
annotations. `likhsaaf bench` proves — deterministically, no model, no API —
that negations and numbers survive wrapping in all 330 Roman forms.
Abbreviated forms often paraphrase `mat` → `nahi`; what must survive is a
shielded negation, and the bench checks exactly that.

## How is this different?

| Project | What it does | What LikhSaaf adds |
|---|---|---|
| [dhvani](https://pypi.org/project/dhvani/) | Hinglish phonetic normalization, 1M lexicon | Negation shield, prompt wrap, reply-script rule, token routing, Roman Urdu-first dataset |
| [urduhack](https://github.com/urduhack/urduhack) | Classic Urdu-script NLP | Roman-script chat spelling, LLM-input layer |
| [fliprate](https://pypi.org/project/fliprate/) | Measures classifier flips under spelling variants | A guard for live chat input, not an eval tool |
| [urduflow](https://pypi.org/project/urduflow/) | Urdu-script normalization/chunking for RAG | Messy Roman spelling + negation protection |

Full credit to those projects — LikhSaaf deliberately does not compete on
lexicon size. It owns the layer between the user and the model.

## Contributing — add how your city spells it

The spelling lexicon (`likhsaaf/data/variants.json`, 550+ variants) is a
community asset. Karachi, Lahore, Delhi, Lucknow, Dhaka diaspora — everyone
types differently. **Good first issue:** add your city's spellings to
`variants.json`, or a new intent to `data/intents.jsonl`, and run
`python -m unittest discover -s tests`. Every contributor makes the guard
smarter for the next user.

## Playground

`docs/index.html` is a single-file, no-network playground (GitHub Pages
ready): paste a message, see normalization, shields and the wrapped prompt.

## License

MIT — see [LICENSE](LICENSE).
