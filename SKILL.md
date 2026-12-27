---
name: likhsaaf
description: Guard Roman Urdu/Hinglish user messages before sending them to an LLM — normalize messy chat spelling (mujhy, krni, nhi), shield negations/constraints so the model cannot drop "nahi", detect script/code-mixing, estimate token cost per script, and wrap with a reply-script rule. Use whenever users type Urdu/Hindi in English letters.
---

# LikhSaaf — AI ko humari wali typing samjhao

Zero-dependency Python. Models understand clean Roman Urdu (~93%) but
collapse on abbreviated chat spelling (60%, negation 35.42% — Dec 2026 eval).
LikhSaaf cleans the spelling and protects negations before the prompt
reaches the model.

## Install (one command)

```bash
pip install likhsaaf
```

From source: `pip install .` in the repo root.

## Use

```bash
likhsaaf check "mujhy kal meeting cancel krni hai, salary mention nhi krni"
likhsaaf wrap  "mujhy kal meeting cancel krni hai, salary mention nhi krni"
likhsaaf bench   # check protected negation counts and numbers on 330 forms
```

```python
from likhsaaf import wrap, analyze
prompt = wrap(user_message)          # send this to the LLM instead
report = analyze(user_message)       # detection, changes, shield, tokens
```

Options: `--json` for machine output, `--no-normalize` to keep the original
spelling and shield only.

## Rules for agents

- Always `wrap()` Roman Urdu/Hinglish user input before forwarding it to a
  model; never forward raw abbreviated text when negations are present.
- Never remove the Protected block from the wrapped prompt.
- Reply in the script the user used (the wrap already instructs this).
