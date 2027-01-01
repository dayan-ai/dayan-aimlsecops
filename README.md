# AIMLSecOps · Auditing delegated AI agent writes

**Can an auditor establish that an agent still had permission when a write took effect?**

[Muhammad Dayan](https://dayan-aimlsecops.vercel.app/) · Independent Researcher · Lahore, Pakistan<br>
[Interactive audit](https://dayan-aimlsecops.vercel.app/demo.html) · [Preprint PDF](dayan.pdf) · [Replication guide](REPLICATION.md) · [Results](results/frozen.csv) · [BibTeX](dayan.bib) · [Research collaboration](#research-collaboration)

An assistant accepts a calendar request. The organizer withdraws permission before the calendar changes. Both the admission log and the write receipt show success. Which records would an investigator need to determine whether that update was authorized?

This repository implements a **synthetic, retrospective audit benchmark**. It measures how much a reviewer can substantiate when parts of an event history disappear. It also measures how readily an observer can link exported cases to the same principal.

## Reproduce the headline result

From a clone of this repository, run the following with Python 3.12. This check uses only the standard library and needs no network access or API keys.

```sh
python check.py
```

The script regenerates the 60 main evaluation cohorts, simulates uniform loss of 10% of capture records, applies case-specific aliases and verifies these totals against replayed truth.

| Outcome | Writes | Share of all writes |
|---|---:|---:|
| Supported verdict | 12,251 | 56.72% |
| Receipt visible, evidence insufficient | 7,290 | 33.75% |
| Receipt missing | 2,059 | 9.53% |

The denominator is **21,600 writes in 19,200 cases**. Each of 2,400 retry cases contributes a second write. Counting only visible receipts would inflate measured coverage to 62.69%.

![Coverage under uniform deletion, loss from the authority stream and loss of a contiguous block across all sources](results/loss.png)

At 10% loss, the authority block preserved 83.15% coverage and the global block preserved 89.70%. Event order concentrates block damage in fewer histories. Only the authority block protects all receipts by design.

## What held up under testing?

| Planned comparison | Result | Interpretation |
|---|---|---|
| H1 · Admission vs commitment | 2,313 of 4,800 post-withdrawal approvals corrected | Passed under a policy requiring authority through commitment |
| H2 · Persistent vs case-specific IDs | Linkage AUC fell from 0.9978 to 0.5069 with equal support | Passed. Coverage equality is enforced in code. Both AUCs were 0.5069 without alias comparisons |
| H3 · Uniform vs authority block | −26.43 percentage points | Prediction reversed |
| H4 · Half vs full byte cap | −49.40 percentage points | Receipt-first packing missed the five-point tolerance |

See [paired cohort estimates and confidence bounds](results/frozen.csv). Rate differences in the CSV are proportions. [The post hoc calculation](analysis/survival.py) predicts 56.61% support from required-record counts alone. This is one reason to avoid treating 56.72% as a forecast for real services.

## How the benchmark works

1. [Generate](benchmark/simulation.py) a complete event history, replay authorization truth, then apply the same loss masks to competing exports.
2. [Review](benchmark/review.py) surviving receipts, attempt bindings, grant chains and status evidence under five strategies. The reviewer has no access to private labels.
3. [Score](benchmark/scoring.py) both the verdict and its cited evidence. A correct guess receives no support credit.
4. [Measure linkage](benchmark/privacy.py) between pairs of cases, then [resample cohorts](analysis/analyze.py) to keep repeated observations together.

The [replication guide](REPLICATION.md) covers all five methods, full runs, the data schema, tests, the six figures and the distinction between planned and exploratory analyses.

## Research collaboration

I welcome independent replication and feedback from researchers working on systems security, provenance, software testing and privacy. The most useful next experiment would test this contract against a second, independently implemented workflow.

**Proposed study.** Run a sandboxed calendar adapter with an independent write inventory. Vary grant depth separately from scenario and compare scattered loss with naturally occurring outages. Measure supported, unknown and unseen writes at matched byte budgets. A particularly informative result would be a workload where the ordering of the loss patterns reverses.

[Open a research discussion via GitHub Issues](https://github.com/dayan-ai/dayan-aimlsecops/issues/new). For replication differences, include the commit, Python version, seed, command, expected result and observed result. Please use synthetic examples only.

## Status and attribution

[Auditing delegated AI agent writes under record loss and export limits](https://dayan-aimlsecops.vercel.app/) · Muhammad Dayan · Self-published preprint v1, 1 January 2027. Peer review and independent replication are outstanding. The PDF records availability at first release. This subsequent repository provides code and selected results.

The agents are scripted. No customer data or production services were used. OpenAI ChatGPT developed the experimental design and code, ran analyses, prepared figures, searched the literature and drafted the manuscript under the author's direction. Deterministic code assigned verdicts. The synthetic identifiers provide no security guarantee. This software does not enforce access control.

Use [CITATION.cff](CITATION.cff) or [BibTeX](dayan.bib) for attribution. No reuse license has been selected. Please contact the author through an issue about permissions beyond applicable law and platform terms.

## Interactive replay

Run `python demo_data.py` to regenerate the ten coverage settings and both sets of 64 verdict pairs. Run `node build.mjs`, then run `node test-demo.mjs` to check the control logic with a mock DOM. Serve `dist/` with `python -m http.server --directory dist 8000` and open `http://localhost:8000/demo.html`. The browser displays precomputed reviewer outputs. No trace or user input is uploaded.
