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

When someone opens an issue, it adds one type label from that repo's own label list, checks for missing details, and posts at most one comment. Looking for likely duplicates comes later.

> [!NOTE]
> **Building in public since 8 Dec 2026.** The plumbing is done and tested against real GitHub events. The AI labeller picks exactly one type label per issue (bug, feature request, question), enforced by the output schema, and it's right 78 to 79% of the time on practice issues. It can label and comment on real issues, but so far only on my own test repo: posting is off by default, it isn't deployed, and nobody else uses it yet.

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
    E --> S{"Own comment<br/>already there?"}
    S -- yes --> Z["stop, job done"]
    S -- no --> F["One type label<br/>the one already there, or Claude Haiku 5.5"]
    F --> M{"Bug, on a repo<br/>with a details check?"}
    M -- yes --> V["Missing details<br/>Claude Haiku 5.5, 3 runs"]
    V --> L["Add the label first,<br/>post the comment last"]
    M -- no --> L2["Add the label only"]
    A -.- G["redeliver.py<br/>asks GitHub to resend lost events"]
```

| File | Job |
|---|---|
| `server.py` | Checks the signature, keeps only `issues` + `opened`, stores a job, replies within GitHub's 10 s |
| `db.py` | SQLite job table. The delivery ID is the primary key, so a repeat delivery can't make a second job |
| `worker.py` | Claims the oldest queued job, retries with backoff, recovers jobs a crash left in `running` |
| `redeliver.py` | Logs in as the app with a short-lived JWT and resends deliveries that never arrived |
| `process.py` | Runs one issue: looks for its own comment, fetches the current text, decides, then posts or only logs |
| `triage.py` | Decides the label and the comment text. Never talks to GitHub, so it's easy to test |
| `labeller.py` | One Claude call per issue, limited to that repo's own labels |
| `details.py` | Finds missing details with three Claude calls that have to agree. The older rules are kept as a baseline for the evals |
| `projects.py` | The facts that differ per project: its name, what it is, how to print its version, how to ask for steps |
| `comment.py` | Every sentence the bot can post, and the check for "did I already comment?" |
| `github_app.py` | Every call to GitHub: login, issues, labels, comments |

## What already works

I tested each of these with real GitHub events, not only fakes:

- **Forged requests get 403.** The HMAC-SHA256 signature is checked with a constant-time compare *before* the body is parsed, so garbage input can't crash the server either.
- **One job per event, even when GitHub sends it twice.** A manual redelivery from GitHub shows up as `duplicate`, and the table keeps one row.
- **Only the right events become jobs.** Opening one issue sends two `issues` events (`opened` and `status_changed`), sometimes out of order. Only `opened` counts.
- **A crash mid-job doesn't lose the job.** When the worker starts, it puts jobs left in `running` back in the queue. I killed it mid-job on purpose to check. This assumes a single worker.
- **Failures get retried.** After 2 s, then 4 s, and the job's marked `failed` after 3 attempts. I tested it with a fake outage switch.
- **Lost deliveries are rescued.** GitHub doesn't resend failed deliveries by itself. `redeliver.py` finds events with no successful attempt and asks GitHub to resend them, gives up after 3 tries, and is safe to run twice.
- **Least privilege.** The app could only read issues until the comment code existed. Now it can write to issues and nothing else. It's installed on a sandbox repo only, and secrets stay in git-ignored files.

## Writing on GitHub, exactly once

The bot starts in **shadow mode**: it runs everything on a real issue and only logs the label and comment it would have posted. It writes to GitHub only when `FIRST_RESPONDER_LIVE` is exactly `1`, so a missing or misspelled setting keeps it quiet.

**The hard case is a crash right after the comment goes up.** The comment is public, but the database never heard about it, so the job runs again. I added a switch that kills the worker at exactly that point and tried it on my sandbox repo:

| Moment | GitHub | Job table |
|---|---|---|
| Right after the crash | 1 comment | `running` |
| After the restart | **still 1 comment** | `done` |

- **It asks GitHub, not its own database.** Before doing anything else, it reads the issue's comments and looks for its own. If it's there, the rerun stops without a single Claude call.
- **It recognises its comment by the author and a hidden marker.** The marker alone isn't enough, because anyone could paste it and switch the bot off.
- **Label first, comment last.** Adding a label twice changes nothing, but a rerun stops as soon as it finds the comment. In the other order, a crash in between would leave the issue without a label for good.
- **It keeps a type label that's already there,** from a template, a maintainer or an earlier run, instead of adding a second one.
- **The model never writes public text.** It picks from fixed lists, and every sentence is written in advance. Otherwise a stranger could put a link in an issue and get the bot to repeat it.

## The labeller, and how I measure it

`labeller.py` sends one issue plus the repo's label menu (names and descriptions) to Claude Haiku 5.5. The answer is structured output with one required label, and the only allowed values are that repo's type labels. So the model can't invent a label, skip it, or add a second one. The system prompt treats issue text as untrusted data, never as instructions.

### Where it stands

I measure everything on 80 practice issues (20 per repo) with Claude Haiku 5.5, at about $0.05 a run:

| What the bot is asked to do | Precision | Recall |
|---|:---:|:---:|
| **Type label** (bug, feature request, question, docs) | **78 to 79%** | **82 to 83%** |
| Other labels (area, component, status) | n/a | 0% |

When it says "this is a bug" or "this is a feature request", it's right about 4 times in 5. Other labels aren't attempted yet: the schema only allows type labels, so the bot adds none (precision n/a, nothing to measure) and finds none of the 28 the maintainers added (recall 0%). That row is the starting point for the next step, not a result.

**How I got here: one change at a time, every run logged** in [`eval/results/runs.txt`](eval/results/runs.txt):

| Version | n | Precision | Recall | What I learned |
|---|:---:|:---:|:---:|---|
| Baseline: "usually pick 1 to 2 labels" | 20 | 35% | 58% | It got the main label right, then added extras (2.2 labels per issue, maintainers use 1.3) |
| Exp 1: one label by default | 80 | 48% | 55% | Fewer extras, but counting the misses showed it dropped the **type** label (`T: bug` missed 15 times) and picked a component like `C: crash` instead |
| Exp 2: type label first, then at most one more | 80 | 46% | 72% | The type label came back, but the extra label was usually wrong |
| Exp 3: the type label only | 80 | 68% | 62% | Type labels were good (83% precision), everything else wasn't |
| **Exp 4: the schema forces exactly one type label** (current) | 80 | 79% | 61% | 80 issues got exactly 80 type labels (exp 3: 72). The wrong extras are gone, so precision rose 11 points with recall unchanged |

Repeat runs of the same version at n=80 differ by 1 to 3 points (exp 1: 48% and 49%, exp 3: 65% and 68%, exp 4: 79% and 78%), so any gap under about 3 points is noise. That makes the jumps from exp 1 to exp 3 and from exp 3 to exp 4 real, but exp 2's 2-point drop in precision is not. I moved from 20 issues to 80 because the only n=20 run of exp 1 said 39% precision, while both n=80 runs said 48 to 49%.

**Honest notes:**
- The type labels are partly easy, and I don't want to hide that. These repos' issue templates add some of them automatically (`kind/bug`, `T: bug`, `bug V2`), and the template's headings end up in the issue text. That's why I report type labels separately instead of one blended number.
- A prompt is a request, not a guarantee. Exp 3 asked for exactly one label, yet the bot still added 24 other labels on 80 issues, and 19 of them were wrong. Exp 4 moved the rule into the output schema (one string field, type labels only), and now 80 issues get exactly 80 type labels.
- The guarantee has a cost. 4 of the 80 issues have no type label from the maintainers, but the schema forces one, so those 4 are always wrong. Some type labels are also near-synonyms: on poetry #10050 the maintainers chose `kind/feature` and the bot chose `kind/enhancement`.
- I tuned the prompt on the practice set. I haven't touched the held-back test set, and the final score will come from it.

### Choosing a model

Same 80 practice issues, same prompt and schema (exp 4), five setups. Cost is for one run of 80 issues. Time is per issue, measured with the same timer for every model, so it includes network time.

| Setup | Precision | Recall | Cost / run | Avg time | Slowest |
|---|:---:|:---:|:---:|:---:|:---:|
| **Claude Haiku 5.5, effort low** (current) | **78%** (3 runs: 79, 78, 78) | 60% | $0.044 | 1.2 s | 2.2 s |
| Claude Haiku 5.5, effort medium | 74% | 57% | $0.047 | 1.4 s | 3.0 s |
| Claude Sonnet 5.5, effort low | 74% | 57% | $0.88 | 1.1 s | 3.1 s |
| OpenAI gpt-6-luna, effort low | 76% | 59% | $0.028 | 1.8 s | 4.9 s |
| Qwen 3.5 4B on my laptop (Ollama, no thinking) | 75% | 58% | $0 per call | 6.4 s | 61.6 s |

What I learned:
- A bigger model didn't help. Sonnet costs 20 times more and scored 74%. The remaining mistakes look like ambiguous labels (`kind/feature` vs `kind/enhancement`, `bug V1` vs `bug V2`), not a lack of intelligence.
- More thinking didn't help either. Haiku at medium effort was slower and scored 74%.
- gpt-6-luna has the same listed price as Haiku but costs 38% less per run, because its tokenizer counts fewer tokens for the same text. It scored 2 points lower (inside the noise) and was slower. Switching would save about $0.20 a month at 1,000 issues, which isn't worth a second vendor.
- A 4B model on a laptop matched Sonnet at $0 per call. But the bot is a webhook server that has to answer at any hour, so "free" really means paying for an always-on machine with enough memory, which costs more than Haiku's few cents. One issue also took 62 seconds.
- Ollama's and OpenAI's docs don't promise that the schema is always followed, so both of those paths check the label against the allowed list in code. Neither model invented a label in these runs.
- I didn't repeat runs whose result couldn't change the decision, such as a second Sonnet run.

**Decision: Claude Haiku 5.5 at low effort.**

### Asking for missing details

Maintainers often have to reply "which version?" or "can you paste the full error?" before they can even start. On pip that shows up as the `S: awaiting response` label. The bot should ask first, but only when it's clearly right, because a wrong question to a stranger costs trust.

**Rules first.** pip's bug form has fixed headings (`pip version`, `How to Reproduce`, `Output`), and GitHub writes `_No response_` under any field left empty. So the first check was plain Python: a field is missing if it's empty, and a version must contain a number like `25.0`. On the 72 pip issues labelled `type: bug`, that first version flagged 37. Reading the flagged issues showed most of those flags were wrong, for three reasons I fixed one at a time:

| Change | Issues flagged |
|---|:---:|
| First rules | 37 |
| Ask for output only if the issue mentions an error | 27 |
| ...and not if the reporter already pasted a code block | 14 |
| Accept "any", "latest", "main" and "tip of tree" as a version | 11 |

**Where rules stop.** Some reporters paste the error inline or as plain text, mention the version in the description, or give steps nobody could follow ("I did not test if this is reproducible"). Only reading can judge those, so the bot asks Claude Haiku 5.5 instead, with ten rules in the prompt that come straight from the issues I read. One detail mattered: Claude writes JSON in the schema's order, and with the answer field first it once answered "output missing" and then explained that nothing was missing. Putting the explanation first fixed that.

**Unsure means ask a person.** On borderline issues Haiku's answer changed from run to run, so each issue gets three runs. If all three agree a detail is missing, the bot asks the reporter. If only one or two do, it leaves a short note for maintainers with the reason instead.

**A change that looked safe made it worse.** I added reason codes to the prompt, so the note could say why, and tested them on two or three issues. When I reran all 72 bug reports two days later, the bot asked more people, and some of the new questions were bad: two went to reporters who had already found the cause in the code. I went through the new ones one by one and fixed what they had in common:

| Version | Questions to reporters | Notes for maintainers |
|---|:---:|:---:|
| Before the reason codes (17 Dec) | 5 | 4 |
| With the reason codes (22 Dec) | 9 | 7 |
| Two new rules: a known cause needs no error output, and a linked script counts as given | 7, then 5 on a repeat | 2, then 5 |
| If the report looks impossible to reproduce, tell the maintainer instead of asking | 3 | 4 |
| An error in a screenshot counts as given (29 Dec) | 5 | 3 |
| A wider definition of "can't reproduce" | 3 | 5 |
| **Complete runnable code means the output isn't missing (30 Dec, current)** | **4** | **5** |

The rule about reports that can't be reproduced came from one I'd been counting as a success. All three runs agreed every time, but the bot was asking for exact steps from someone who had just written that they weren't sure how to reproduce it. Three runs agreeing shows the model is consistent, not that the question is useful. It also came back once: in a rerun a week later, the same question was there again, because the reporter had written "not sure how to reproduce" and my prompt only said "couldn't reproduce". The model had read the report correctly, and my definition was too narrow. The full outputs from 22 December on are in [`eval/results/`](eval/results), and every prompt change now gets a full rerun: 216 calls, roughly 10 cents by my estimate.

**Then Poetry.** The rules stay the same, and only the project's name and version command change (`projects.py`). On 25 old Poetry bug reports the bot would have asked 3 questions, and I'd call 2 of them fair. The third asked for an error the reporter had already shown in a screenshot, which the bot can't see, so that became a rule. On 25 more reports it had never seen, it would have asked nobody and left 3 notes. That's a good sign, not proof: 0 out of 25 still allows a real rate of up to about 12%.

**Then Pydantic.** A bug in a library lives in someone's code, so here the bot asks for "a short code example" instead of "the exact commands". Two things came out of reading the first 50 reports:

- **Never question the project's own team.** One of the bot's questions would have gone to a Pydantic team member who had written a two-class reminder. GitHub says how an author is connected to the repo, so owners, members and collaborators are skipped in plain Python, before any Claude call.
- **Runnable code beats a pasted error.** 7 of the first 10 reports it flagged were flagged for a missing error, and most of them had a complete example that shows the error when you run it.

On 25 more reports it had never seen, it would have asked one person, and I'd call that question fair. I had set the limit beforehand: at most 1 annoying question, or Pydantic stays off.

**Honest notes:**
- The answer key is weak. Only 4 of the 72 bug reports carry `S: awaiting response`, and maintainers often ask in a comment or just close the issue, so I read the issues by hand instead of trusting the label.
- The bot asks none of those 4 reporters, and only sometimes leaves the maintainer a note on one of them. That's the trade-off I chose: it stays quiet unless it's sure.
- On pip, I'd call 3 of the 4 questions in the latest run fair. The fourth is a known miss: a reporter who gave the command but not their project file gets asked for the command, because the bot has no sentence for a missing file yet. Borderline issues move between runs, so expect 3 to 5 questions on these 72 reports.
- My own hand check had a mistake. I judged one issue as missing its traceback after reading a truncated preview. The full text had it, and Haiku was right.
- All of this was tuned on the practice set. The held-back test set is still untouched.

### The evaluation data

Everything lives in `eval/`:

- **`fetch_issues.py`** takes the 300 most recent closed issues from `python-poetry/poetry`, `pypa/pip`, `psf/black` and `pydantic/pydantic`, with the labels their maintainers applied. It drops issues with no labels and pure status labels (`S: needs triage`, `status/triage`, `pending`), which leaves 1,019 issues. They're split **by time**: the older 712 for practice (`dev.json`) and the newest 307 kept back for the final score (`test.json`), which I never use for tuning. Snapshot taken 9 Dec 2026.
- **`fetch_labels.py`** saves each repo's label menu (snapshot 10 Dec 2026). **`check_menus.py`** confirms every answer label is on its menu, and I made sure it catches a planted fake label.
- **`score_labels.py`** counts each issue's right, wrong and missed labels, then reports precision, recall and cost.

- **`score_labels.py`** also sorts every label into **type** or **other** for each repo (by prefix: `kind/`, `type:`, `T:`, plus a short list for pydantic) and scores the two groups separately.

The issue text in `eval/data/` is a snapshot of public GitHub issues from the four repos above, kept only to evaluate the labeller.

## Roadmap

- [x] Webhook with signature check
- [x] One job per delivery, crash-safe worker, retries with backoff
- [x] Redelivery of lost events
- [x] Evaluation data and label menus, frozen as snapshots
- [x] Labeller and scorer, baseline measured
- [x] First round of experiments: type labels at 83% precision, every run logged
- [x] Enforce one type label in code, not only in the prompt (exp 4: precision 68% to 79%)
- [x] Model comparison: Haiku, Sonnet, gpt-6-luna and a local Qwen model on the same 80 issues (Haiku stays)
- [ ] Area and component labels: explored and parked for now. The most common area label in each repo has only 7 to 12 examples in the practice set, too few to measure
- [x] Missing-details check for pip, Poetry and Pydantic: Haiku, three runs per issue, with a rules-only baseline on pip. Black has no issue form and isn't covered
- [ ] Duplicate detection: keyword search first, then a small agent only if it measurably wins
- [x] One comment per issue, with a hidden marker checked before writing, so a retry never comments twice (crash-tested on the sandbox)
- [ ] Prompt-injection tests, tracing per delivery, an eval gate in CI
- [ ] Deployment with a spending alert, and a runbook
- [ ] A public scorecard on real past issues (misses included), then shadow-mode installs where the bot decides but writes nothing

## Known limits

- There's one worker only, because the crash recovery depends on it. Two workers could also both look for the comment, both find nothing, and both post.
- Posting has only run on my own test repo, on a handful of issues.
- `redeliver.py` reads the newest 100 deliveries, and I run it by hand for now.
- I develop through smee.io, and it isn't deployed yet.
- The numbers come from 80 practice issues. They're good for comparing versions, but they're not the final score yet.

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
uv run --env-file .env python worker.py                                    # worker (shadow mode: logs, posts nothing)
FIRST_RESPONDER_LIVE=1 uv run --env-file .env python worker.py             # worker that really labels and comments
uv run --env-file .env python redeliver.py                                 # resend failed deliveries
uv run python -m eval.score_labels                                         # score the labeller
uv run python -m eval.score_details                                        # missing details on the 72 pip bug reports
uv run python -m eval.ask_details                                          # what the bot would ask on another repo
```

</details>
