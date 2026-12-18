# SentinelAI

**How many extra alerts should an analyst review to catch one more incident?** This local Python prototype compares a login rule with a Bernoulli naive Bayes classifier. An analyst can then ask a local Qwen model to select investigation guides and explain an alert.

[Read the two-page investigation report](Demo.pdf) · [Inspect the sample data](sample.csv) · [Explore the detection code](app.py)

## What happened in DEMO-074?

One failed login followed by success fell below the four-failure rule. A new device, off-hours activity, an unusual region and a large transfer together produced a 99.79% model score. The score reflects simulated patterns. It cannot establish that an account was compromised.

Qwen selected the authentication, context and transfer guides. Its response mentioned repeated failures as a possible explanation. Only one failure was observed. This is a useful example of why analysts need the original evidence alongside generated text.

## Run locally

Download and extract the repository. Open **Preview.html** for an offline snapshot with a recorded investigation trace. To investigate other accounts, run the following from the project folder with Python 3.10+ and Ollama running. Python uses only the standard library.

```powershell
ollama pull qwen2.5:3b
python desk.py
```

Open http://127.0.0.1:8765 and select **Investigate with Qwen**. Try asking “Which facts would I need to verify before escalating?” Compare the answer with the evidence, then export a report. Stop the server with Ctrl+C. Review decisions reset on reload.

## Detection results

The simulator generated 1,000 training examples and 200 separate evaluation examples, including 32 simulated incidents. Each example represents 15 minutes of activity.

| Detector | Incidents found | False alarms | Missed | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Login rule | 16 | 10 | 16 | 61.5% | 50.0% | 55.2% |
| Classifier | 28 | 5 | 4 | 84.8% | 87.5% | 86.2% |
| Either detector | 31 | 15 | 1 | 67.4% | 96.9% | 79.5% |

Combining detectors added 13 reviews to the classifier queue. Three caught additional incidents and ten were false alarms. The classifier alone had the best F1 score.

## How the investigation works

```mermaid
flowchart TD
    A[Account window] --> B[Login rule]
    A --> C[Naive Bayes]
    B --> D[Review queue]
    C --> D
    D --> E[Analyst selects case]
    E --> F[Qwen selects guides]
    F --> G[Policy fills missing checks]
    G --> H[Draft explanation]
    H --> I[Analyst verifies evidence]
```

The classifier threshold is 50%. The rule checks for at least four failed logins followed by success. Qwen can select up to three predefined guides. A separate generation step drafts the explanation. Neither step changes the score or takes action on an account. If Ollama is unavailable, the policy still supplies review checks.

## Reproduce the experiment

```powershell
python -m unittest -v
python experiment.py
```

The tests cover rule boundaries, model-only alerts, CSV validation, tool selection, fallback and summary generation using mocked model calls. The threshold sweep exposes a simulator limitation. Normal accounts never exceed five failed attempts, so increasing the threshold to six looks artificially effective. Real-world performance remains unknown.

## Scope

Use fictional data only. Import up to 500 account summaries using the sample CSV columns. Flags use 0 or 1. Imported rows have no labels, so the dashboard hides evaluation metrics. This single-user prototype does not ingest live logs. The optional Dockerfile supports offline review. For the local Ollama integration use the native Python instructions above.

Developed with AI assistance. The included report documents a local Qwen run on synthetic data.
