<p align="center">
  <img src="assets/pipeline.svg" alt="A real GitHub event passes the signature check, is stored once, picked up by the worker and labelled by Claude. A forged request is rejected with 403." width="100%">
</p>

<h1 align="center">First Responder</h1>

<p align="center">
  A GitHub App that triages new issues for small open-source Python projects.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-webhook-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/SQLite-job%20table-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Claude-Haiku%205.5-D97757?logo=anthropic&logoColor=white" alt="Claude Haiku 5.5">
  <img src="https://img.shields.io/badge/status-building%20in%20public-8250df" alt="Status: building in public">
</p>

I'm building it so that when someone opens an issue, it suggests labels from that repo's own label list, checks for missing details, looks for likely duplicates, and posts one helpful comment.

> [!NOTE]
> **Building in public since 8 Dec 2026.** The plumbing is done and tested against real GitHub events. The AI labeller works and has a measured baseline, which I'm improving now. It doesn't post comments yet, and it isn't deployed.

## How it works

```mermaid
flowchart TD
    A["New issue on GitHub"] -->|"signed webhook"| B{"Signature valid?"}
    B -- no --> X["403, rejected"]
    B -- yes --> C{"issues + opened?"}
    C -- no --> I["ignored, 200 OK"]
    C -- yes --> D[("Job table<br/>key: delivery ID")]
    D --> E["Worker"]
    E -- "fails" --> R["retry after 2 s, then 4 s"]
    R --> E
    E --> F["AI labeller<br/>Claude Haiku 5.5"]
    G["redeliver.py"] -.->|"asks GitHub to resend lost events"| A
```

| File | Job |
|---|---|
| `server.py` | Checks the signature, keeps only `issues` + `opened`, stores a job, replies within GitHub's 10 s |
| `db.py` | SQLite job table. The delivery ID is the primary key, so a repeat delivery can't make a second job |
| `worker.py` | Claims the oldest queued job, retries with backoff, recovers jobs a crash left in `running` |
| `redeliver.py` | Logs in as the app with a short-lived JWT and resends deliveries that never arrived |
| `labeller.py` | One Claude call per issue, limited to that repo's own labels |

## What already works

I tested each of these with real GitHub events, not only fakes:

- **Forged requests get 403.** The HMAC-SHA256 signature is checked with a constant-time compare *before* the body is parsed, so garbage input can't crash the server either.
- **One job per event, even when GitHub sends it twice.** A manual redelivery from GitHub shows up as `duplicate`, and the table keeps one row.
- **Only the right events become jobs.** Opening one issue sends two `issues` events (`opened` and `status_changed`), sometimes out of order. Only `opened` counts.
- **A crash mid-job doesn't lose the job.** When the worker starts, it puts jobs left in `running` back in the queue. I killed it mid-job on purpose to check. This assumes a single worker.
- **Failures get retried.** After 2 s, then 4 s, and the job's marked `failed` after 3 attempts. I tested it with a fake outage switch.
- **Lost deliveries are rescued.** GitHub doesn't resend failed deliveries by itself. `redeliver.py` finds events with no successful attempt and asks GitHub to resend them, gives up after 3 tries, and is safe to run twice.
- **Least privilege.** Read-only access to issues until the comment code exists, installed on a sandbox repo only, secrets in git-ignored files.

## The labeller, and how I measure it

`labeller.py` sends one issue plus the repo's label menu (names and descriptions) to Claude Haiku 5.5. The answer is structured output whose allowed values are built from that repo's labels, so the model can't invent one. The system prompt treats issue text as untrusted data, never as instructions.

### Baseline

20 practice issues, 5 from each repo:

| Precision | Recall | Cost |
|:---:|:---:|:---:|
| **35%** | **58%** | $0.011 for 20 issues |

When the bot picks a label, it's right about a third of the time, so it isn't ready to touch anyone's repo yet. The per-issue results show why: it usually gets the main label right, then adds extras the maintainer didn't use (2.2 labels per issue, against the maintainers' 1.3). Fixing that is my first experiment: I'll change one thing, re-run the same 20 issues, and compare.

### The evaluation data

Everything lives in `eval/`:

- **`fetch_issues.py`** takes the 300 most recent closed issues from `python-poetry/poetry`, `pypa/pip`, `psf/black` and `pydantic/pydantic`, with the labels their maintainers applied. It drops issues with no labels and pure status labels (`S: needs triage`, `status/triage`, `pending`), which leaves 1,019 issues. They're split **by time**: the older 712 for practice (`dev.json`) and the newest 307 kept back for the final score (`test.json`), which I never use for tuning. Snapshot taken 9 Dec 2026.
- **`fetch_labels.py`** saves each repo's label menu (snapshot 10 Dec 2026). **`check_menus.py`** confirms every answer label is on its menu, and I made sure it catches a planted fake label.
- **`score_labels.py`** counts each issue's right, wrong and missed labels, then reports precision, recall and cost.

**A finding about the data:** these repos' issue templates add some labels by themselves, for example `kind/bug`, `T: bug` and `bug V2`. Those show which template the reporter picked, not a maintainer's decision, so I'll score them separately from the labels maintainers add by hand.

The issue text in `eval/data/` is a snapshot of public GitHub issues from the four repos above, kept only to evaluate the labeller.

## Roadmap

- [x] Webhook with signature check
- [x] One job per delivery, crash-safe worker, retries with backoff
- [x] Redelivery of lost events
- [x] Evaluation data and label menus, frozen as snapshots
- [x] Labeller and scorer, baseline measured
- [ ] Raise precision, one measured change at a time
- [ ] Missing-details check (version, full error, steps to reproduce)
- [ ] Duplicate detection: keyword search first, then a small agent only if it measurably wins
- [ ] One comment per issue, with a hidden marker checked before writing, so a retry never comments twice
- [ ] Prompt-injection tests, tracing per delivery, an eval gate in CI
- [ ] Deployment with a spending alert, and a runbook
- [ ] A public scorecard on real past issues (misses included), then shadow-mode installs where the bot decides but writes nothing

## Known limits

- There's one worker only, because the crash recovery depends on it.
- `redeliver.py` reads the newest 100 deliveries, and I run it by hand for now.
- I develop through smee.io, and it isn't deployed yet.
- The baseline covers only 20 issues, so it's a starting point, not a verdict.

<details>
<summary><b>Run it locally</b></summary>

<br>

You need [uv](https://docs.astral.sh/uv/), Node (for the smee client), a GitHub App, and an Anthropic API key in `ANTHROPIC_API_KEY`.

`.env` (git-ignored):

```
WEBHOOK_SECRET=...
WEBHOOK_PROXY_URL=https://smee.io/...
GITHUB_APP_CLIENT_ID=...
GITHUB_APP_PRIVATE_KEY_PATH=app.pem
```

```bash
uv run --env-file .env uvicorn server:app --port 8000 --reload             # webhook server
npx smee-client -u "$(grep '^WEBHOOK_PROXY_URL=' .env | cut -d= -f2-)" -t http://localhost:8000/webhook
uv run python worker.py                                                    # worker
uv run --env-file .env python redeliver.py                                 # resend failed deliveries
uv run python -m eval.score_labels                                         # score the labeller
```

</details>
