# When does another investigation step pay off?

The classroom exercise measured the benefit of two instructor-chosen queries. This follow-up runs a real local language model on the same six synthetic cases as a fixed workflow. Each design gets the same initial BI or campaign snapshot, available tools, and cap of two additional lookups. All three use the same answer choices and model for final reporting, except for a common completeness check that stops immediately on the incomplete checkout week.

| Design | How the investigation runs |
| --- | --- |
| Fixed workflow | Predefined branches check versions for a mobile-only decline, region for the regional incident flag, Finance for a Finance question, and B for a campaign comparison. This gives the fixed workflow access to useful drilldowns an analyst already has in BI. |
| Single agent | A model chooses an available lookup or stops. It can use both lookups before selecting its final statement. |
| Agent with selective critique | Same agent and initial generation seeds. On Finance and campaign cases, a reviewer sees the draft and evidence. It can approve, request revision, or spend a remaining lookup. A revision uses the same answer set. The common tool budget applies to the entire investigation. |

**How to read quality.** A pass requires a useful statement with the necessary evidence in the trace. For example, the Finance answer must identify settlement-feed incompleteness and the workflow must have looked up Finance. A generic hedge can avoid an unsupported claim and still fail usefulness. For the missing-B case, a pass requires checking B and telling the analyst the comparison is unavailable. An asserted cause, unjustified Finance impact, or specific conclusion without its evidence counts as unsupported. The incomplete-week stop passes all three arms by construction. The score key and synthetic lookups are in [benchmark.py](benchmark.py).

The model selects a numbered action or analyst-facing statement from a menu. This makes the grading inspectable and the experiment inexpensive. It also reveals possible answers in the prompt and limits the kinds of errors the model can make. The score measures constrained routing and claim selection. A production trial should include free-text answers, held-out incidents, and analyst review of the next action.

## Measured results

| Design | Pass | Unsupported | Data calls | Model calls | Input / output tokens | Median seconds | Mean seconds | Est. $ / 1,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fixed | 4/12 | 4 | 22 | 10 | 1754 / 10 | 1.06 | 0.98 | 0.27 |
| single | 2/12 | 9 | 32 | 30 | 4542 / 30 | 2.89 | 2.76 | 0.77 |
| critique | 4/12 | 8 | 32 | 42 | 6630 / 42 | 4.65 | 4.15 | 1.15 |

| Case | Fixed passes | Single passes | Critique passes |
| --- | ---: | ---: | ---: |
| late | 2/2 | 2/2 | 2/2 |
| mobile | 2/2 | 0/2 | 0/2 |
| regional | 0/2 | 0/2 | 0/2 |
| finance | 0/2 | 0/2 | 1/2 |
| b_available | 0/2 | 0/2 | 1/2 |
| b_missing | 0/2 | 0/2 | 0/2 |

Each column of passes covers six cases repeated at two seeds. The model ran locally; there was no per-token API charge. The dollar column estimates active compute per 1,000 requests at an illustrative $1 per runner-hour, using mean seconds × 1,000 / 3,600. It excludes idle capacity, startup, tool infrastructure, and human labor. These figures are not a bill or a production forecast.

## What changed for the analyst?

- **Mobile.** The fixed branch fetched the version breakdown and reported the supported 5.2 finding twice. The single agent picked other tools but selected the same plausible wording. Checking the trace caught two lucky guesses that answer-text grading would have rewarded.
- **Finance.** At seed 17 the draft predicted a Finance drop despite an incomplete settlement feed. The reviewer requested revision and the final answer correctly withheld the impact. At seed 83 the same unsupported prediction survived review.
- **Campaign comparison.** When B was available, critique repaired one answer using B's rate already present in the trace. With B unavailable at seed 83, revision turned a cautious draft into an unsupported numerical gap. At seed 17, the investigator had never fetched B and had already spent both lookups; revising the wording could not fill that gap.
- **Routing versus reporting.** The fixed workflow fetched the relevant regional data but the shared report model still chose the mobile explanation. A routing fix alone would miss that failure. Validate that the selected claim is licensed by the evidence before display.

All six eligible reviews requested revision. Two of six changed a failing draft into a pass. All six started with both follow-up slots spent, so the reviewer had no remaining query to request. The two designs had identical drafts and pre-review evidence for every matched case and seed. The experiment therefore measured revision under this shared budget; it did not measure the benefit of a critic with a reserved recovery query.

**Release decision.** Keep the existing BI workflow for routine breakdowns and withhold automated analyst-facing conclusions from these configurations. Fixed routing tied selective critique on passes, produced fewer unsupported statements, and was faster. Critique improved two drafts over the single agent, but one revision introduced an unsupported comparison. A useful next candidate is a fixed evidence check before rendering numeric claims, with a reserved lookup for recoverable gaps. Test on unseen incidents and compare analyst time to a correct stakeholder answer before piloting. Human analyst time, live BI performance and downstream business impact were outside this benchmark.

## Reproduce

Use Python 3.12 with llama-cpp-python 0.3.38 and its CPU backend. Download the Q4_K_M GGUF for Qwen2.5-0.5B-Instruct from [the pinned model revision](https://huggingface.co/bartowski/Qwen2.5-0.5B-Instruct-GGUF/tree/41ba88dbac95fed2528c92514c131d73eb5a174b). Its SHA-256 is `6eb923e7d26e9cea28811e1a8e852009b21242fb157b26149d3b188f3a8c8653`. From this directory run:

```bash
python benchmark.py /path/to/Qwen2.5-0.5B-Instruct-Q4_K_M.gguf > my-runs.jsonl
python summarize.py
```

The first command writes new traces. The second summarizes the [archived runs](runs.jsonl). To summarize a new run, pass its file path to the script. Generation uses temperature 0.3, seeds 17 and 83, three CPU threads and one resident model after warm-up. Workflow order rotates; the LLM context resets per call. Measurements exclude downloading and loading the model. The tools access local fixtures, so production warehouse and network delays are absent. Data calls count the initial snapshot plus each distinct subsequent lookup. Model calls and reported prompt/completion tokens are recorded separately.
