# Evaluating LikhSaaf

Run these commands in a source checkout on Python 3.8 or later.

```sh
python -m unittest discover -s tests
python -m likhsaaf.cli bench
python -m evaluation.score
python tools/expand.py sample.jsonl --scale sample
python -m likhsaaf.cli bench --data sample.jsonl
```

To compare installed wheels, run each environment's Python with the same
absolute path to `evaluation/score.py` from outside the repository. Leave
`PYTHONPATH` unset. The evaluator always reads the same original fixture.

## What the metrics mean

* **Preservation** checks that at least as many negation occurrences as
  annotated appear in separate shields and that the wrapper renders those
  shields. It also verifies the annotated numbers in the protected line.
  Phrase wording may change across forms. Extra negations can mask mistakes.
  The check cannot prove the correct verb was negated or that an LLM obeyed.
* **Routing** scores English as `english` and accepts either `roman_urdu` or
  `hinglish` for Roman chat. Unknown predictions count as errors. This does
  not evaluate the distinction between Hindi and Urdu.
* **Challenge** uses 50 Roman and 50 English messages written for this change
  before implementing the fixes. The second column counts explicit negative
  markers, including expressions like "without" and "bina". The joint score
  requires correct routing and the exact count, so over-detection also fails.
  The examples were visible during development and are a regression set.
  Collect independent, consented chat samples before estimating field accuracy.

v0.1.0 scored 378/440 on original routing and 58/100 on the joint challenge.
The proposed v0.1.1 scored 440/440 and 95/100 respectively. All original
intents contain negation and many share patterns. Do not extrapolate these
figures to general language understanding, translations or downstream models.

## Optional synthetic stress data

```sh
python tools/expand.py medium.jsonl --scale medium
python tools/expand.py full.jsonl --scale full
python -m likhsaaf.cli bench --data full.jsonl
```

The generator creates a new UTF-8 JSONL file and refuses to overwrite one.
Full output uses about 385 MB of disk. The benchmark reads one row at a time.
The data is generated locally from original patterns, with no chat logs, API
calls or model training. Names are examples. All rows have a synthetic flag,
domain, template number, stable ID, English reference, three Roman forms,
negation annotations from the clean form, and digit strings shared by all forms.

| Profile | Patterns | Subjects per pattern | Times | Names per combination | Rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| sample | 50 | 10 | 1 | 1 | 500 |
| medium | 50 | 10 | 20 | 10 | 100,000 |
| full | 50 | 10 | 40 | 50 | 1,000,000 |

These profiles overlap. The million rows are slot combinations of 50 sentence
patterns. They include affirmative controls, paraphrases, repeated prohibitions
and code-switching. Some substitutions can sound unnatural or mismatch gender.
The full set is designed for stress testing. For research, separate by template
or domain before any training or testing to avoid duplicate patterns across splits.
The generator and the generated examples use the project's MIT license.

## Wheel smoke test

With a built wheel and Python's venv/ensurepip support available, run
`python tools/smoke_wheel.py dist/likhsaaf-0.1.1-py3-none-any.whl`.
This creates a temporary environment, installs offline with no dependencies,
and runs both entry points outside the checkout. An invalid local fixture is
expected to produce exit code 2 only when explicitly requested.
