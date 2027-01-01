<div align="center">

# AIMLSecOps

### Auditing delegated AI agent writes under record loss and export limits

**Muhammad Dayan** · Independent Researcher · Lahore, Pakistan

[![Verify benchmark](https://github.com/dayan-ai/dayan-aimlsecops/actions/workflows/verify.yml/badge.svg)](https://github.com/dayan-ai/dayan-aimlsecops/actions/workflows/verify.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-306998)](requirements.txt)
[![Preprint v1](https://img.shields.io/badge/Preprint-v1-006b6a)](https://dayan-aimlsecops.vercel.app/)

**[Interactive audit](https://dayan-aimlsecops.vercel.app/demo.html)** · [Paper (PDF)](dayan.pdf) · [Replication guide](REPLICATION.md) · [Results](results/) · [Cite](#citation)

</div>

## V1 supplement · 1 January 2027

[Read the exploratory update](https://dayan-aimlsecops.vercel.app/#update) · [Design review](supplement/Study_Design_Review.pdf) · [Pilot code and data](supplement/pilot.zip) · [Planning estimates](supplement/planning.json)

In the separate-crash pilot, forecast and historical-average errors differed by less than 0.5 percentage points across all four logging designs. The proposed simultaneous-failure study is still locked. The update also documents the missing V1 privacy stress test and limits on the original claims. Claude produced the follow-up code and analyses under the author's direction. Independent review is pending. The original paper and benchmark below are unchanged.

## Research question

A calendar agent receives permission at tick 9. The organizer withdraws it at tick 12. The calendar changes at tick 14. If the system requires permission through the write, the original approval no longer justifies the action.

**What evidence would let an independent reviewer establish that sequence?** Remove the withdrawal record and the same visible history could also describe a legitimate update. The [interactive audit](https://dayan-aimlsecops.vercel.app/demo.html) lets you switch between those histories and inspect what the reviewer can prove.

This repository contains a controlled simulation of delegated authorization. It measures the proportion of committed writes that an auditor can substantiate, the errors introduced by checking permission too early, and the extent to which exported records link separate cases to one principal.

## Main result

With **10% of capture records removed uniformly at random**, the reviewer could substantiate **56.72% of writes** (95% cohort bootstrap interval 56.24–57.22%). The denominator includes writes whose receipts disappeared.

| Outcome | Committed writes | Share |
|:---|---:|---:|
| Verdict supported by the surviving records | 12,251 | 56.72% |
| Receipt present, evidence insufficient | 7,290 | 33.75% |
| Receipt missing | 2,059 | 9.53% |
| **Total** | **21,600** | **100%** |

The reference condition uses case-specific identifiers, a full export budget and 60 held-out cohorts. Of 19,200 test cases, 2,400 produced a second write on retry. Counting only the 19,541 visible writes would raise apparent coverage to 62.69% without resolving another case.

![Supported coverage versus record loss for uniform deletion, a contiguous authority gap and a contiguous global gap](results/loss.png)

At 10% loss, each pattern removed **16,058 records**. A single gap in the time-ordered log left 89.70% of writes supported. Scattered deletion broke more histories because each verdict depended on several records. This ordering is specific to the simulator.

[Explore the loss patterns](https://dayan-aimlsecops.vercel.app/demo.html#study) · [Inspect the ten measured settings](demo-data.json) · [Review the survival calculation](analysis/survival.py)

## Reproduce the result

Use Python 3.12. After cloning, this check runs offline with the standard library.

```sh
git clone https://github.com/dayan-ai/dayan-aimlsecops.git
cd dayan-aimlsecops
python check.py
```

Expected final line

```text
Supported coverage 56.72%
```

The check verifies program hashes, regenerates synthetic histories and compares the reviewer's output with complete event replay. It covers the reference condition only.

| Task | Entry point |
|:---|:---|
| Install dependencies and run the test suite | [Environment and tests](REPLICATION.md#environment) |
| Reproduce all five methods, paired intervals and six figures | [Held-out replay](REPLICATION.md#held-out-replay) |
| Inspect the protocol, model selection and original settings | [Protocol](benchmark/protocol.html) · [Local freeze](benchmark/freeze.json) · [Observer lock](benchmark/lock.json) |
| Interpret metrics, seeds and split boundaries | [Data dictionary](REPLICATION.md#design-and-data-dictionary) |

<details>
<summary><strong>Run the interactive demo locally</strong></summary>

With Python 3.12 and Node.js installed, run these commands from the repository root.

```sh
python demo_data.py
node build.mjs
node test-demo.mjs
python -m http.server --directory dist 8000
```

Open [localhost:8000/demo.html](http://localhost:8000/demo.html). The Python reviewer precomputes two histories with 64 evidence subsets each. The browser displays the corresponding verdicts. The Node test exercises the controls with a mock DOM.

</details>

## Experimental design

The generator creates 32,000 synthetic cases across disjoint development, calibration and test populations. A separate inventory workflow adds 1,600 cases for a limited transfer check. It reuses the original adapter.

| Method | How a write is linked to authority | Evaluation time |
|:---|:---|:---|
| B0 | Latest compatible gateway event | Commitment |
| B1 | Explicit attempt ID, persistent aliases | Admission |
| B2 | Explicit attempt ID, persistent aliases | Commitment |
| M1 | Explicit attempt ID, case-specific aliases | Commitment |
| M2 | Comparisons supplied by a trusted exporter | Commitment |

The [simulator](benchmark/simulation.py) produces a complete history and a separate export with missing records. The [reviewer](benchmark/review.py) sees only the export. The [scorer](benchmark/scoring.py) checks the verdict against replay and examines its cited evidence. A separate [linkage observer](benchmark/privacy.py) estimates whether two cases belong to the same principal.

### Planned comparisons

| Hypothesis | Held-out finding | Decision |
|:---|:---|:---|
| H1 · Authorization timing | Among 4,800 writes following withdrawal, checking at commitment corrected 2,313 false approvals. | Met |
| H2 · Cross-case linkage and coverage | Linkage AUC fell from 0.9978 to 0.5069. Coverage remained equal by construction. | Both criteria met |
| H3 · Loss pattern | Uniform loss yielded 26.43 percentage points less coverage than a gap in the authority stream. | Direction reversed |
| H4 · Export budget | Halving the receipt-first export budget reduced coverage by 49.40 percentage points. | Missed margin |

[Paired estimates and confidence bounds](results/frozen.csv) · [Cohort-level differences](results/paired_differences.csv) · [Sensitivity analyses](results/sensitivity.csv) · [Analysis code](analysis/analyze.py)

## Interpretation and limitations

- **Audit scope.** The simulated tool has already written the change. The reviewer cannot prevent or undo it. Scripted agents use a shared clock and truthful assertions.
- **Privacy.** Removing identifier comparisons yielded AUC 0.5069 for both representations. The measured benefit depends on the observer. Predictable synthetic aliases cannot protect real identities.
- **Statistical scope.** The paired analysis resamples whole cohorts 10,000 times. The 16,800 main evaluation rows reuse the same cases. The local freeze has no external registration timestamp.
- **Generality.** A post hoc record-survival calculation predicted 56.61% coverage. The close fit explains the simulator's behavior. Performance on independent operational traces remains unknown.

## Independent replication and collaboration

**Would the loss-pattern result survive a different event order?** A useful replication would implement a second calendar adapter with an independent inventory of durable writes, vary delegation depth separately from scenario, and compare scattered loss with service outages at matched byte budgets.

Researchers in systems security, provenance, privacy and empirical software engineering are welcome to [propose a replication or report a discrepancy](https://github.com/dayan-ai/dayan-aimlsecops/issues/new). Include the commit, seed, environment, command and observed result. Please share only synthetic or appropriately cleared examples.

## Citation

Dayan, M. (2027). *Auditing delegated AI agent writes under record loss and export limits*. [Self-published preprint, version 1](https://dayan-aimlsecops.vercel.app/), 1 January 2027.

[BibTeX](dayan.bib) · [Citation metadata](CITATION.cff)

**Research status.** Peer review and independent replication remain outstanding. The manuscript describes availability on its release date. This repository subsequently made the code and selected results public.

**Contributions and tools.** Muhammad Dayan defined the research objective and directed the project. OpenAI ChatGPT developed the experimental design and code, ran scripted analyses, prepared figures, searched the literature and drafted the paper under his direction. Deterministic software assigned the verdicts. The study used synthetic workflows and no customer data.

**Reuse.** No repository-wide license has been selected. Please [open an issue](https://github.com/dayan-ai/dayan-aimlsecops/issues/new) to discuss permissions for reuse beyond applicable law and platform terms.
