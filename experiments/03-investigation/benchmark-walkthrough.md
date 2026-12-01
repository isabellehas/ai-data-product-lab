# Reading benchmark.py through one Finance investigation

How did the Finance critic earn **1/2 passes**? Follow one recorded question from its synthetic inputs to the final score. The analyst asks whether a decline in checkout conversion in the West also affects Finance's total payment volume (TPV). Checkout counts orders relative to checkout starts. Finance sums settled payment amounts, and its settlement feed is incomplete. An analyst can report the checkout decline and explain why the Finance impact is still unknown.

## What was written in advance, and what happened at runtime?

Think of this as a UAT fixture. The author supplies the input data, allowed actions, possible answers, and acceptance criteria. The workflow runs against those inputs and records its actual choices. The model used here was Qwen2.5-0.5B-Instruct, a small instruction-tuned model that could run on the workspace CPU without a hosted API. That choice made a classroom comparison practical. A production decision would need measurements with the intended deployment model. [Benchmark source](benchmark.py) · [Model revision and run settings](results.md#reproduce)

| Code | Role in the benchmark |
| --- | --- |
| `CASES` | Six synthetic incidents. Each contains the user's question, an initial snapshot, and follow-up results keyed by tool name. |
| `TOOLS` and `ANSWERS` | The actions a model can take and the statements it can select. The English wording was written in advance. |
| `EXPECTED` | The evaluator's answer key. For each graded case it specifies the expected final answer ID and required lookup. The model sees the answer options without the grading key. |
| `run()` | Executes one case in one mode with one base sampling seed. Tracks retrieved evidence, model choices, tokens, timing, and the final score. |
| Main loop | Loads the GGUF model once, warms it up, then runs six cases × three designs × two seeds (17 and 83). It rotates the mode order and prints 36 JSON records. |

## Two functions that do different work

**A data call gets information.** In production this might execute a BigQuery query. Here the starting snapshot counts as one read, and each follow-up reads a Python dictionary:

```python
def fetch(key):
    evidence[key] = data.get(key, "No relevant evidence for this investigation.")
```

For Finance, `data` holds the test fixture; `evidence` starts with only the checkout snapshot. Calling `fetch("finance")` adds the settlement result to the evidence the model will see. Calling `fetch("version")` in that same case records an unhelpful result and still consumes a lookup.

**A model call asks the LLM to make one decision.** Inside `choose()`, Python constructs a prompt from the question, evidence so far, task, and numbered options. These lines invoke the model and translate its response into an action or answer ID:

```python
llm.reset()
result = llm(prompt, grammar=grammar, max_tokens=2, temperature=0.3, seed=seed + step)
key = keys[int(result["choices"][0]["text"].strip())]
```

The grammar restricts output to a valid menu digit. In the Finance answer menu, digit 1 maps to `unknown`, the statement explaining why Finance impact is unknown. The trace can therefore contain an entire sentence even when only one output token was generated. Each invocation gets a fresh prompt. Python carries the investigation forward by including the accumulated evidence. The base seed identifies a trial; the step offset supplies the seed for an individual decision.

## Who decides what to do next?

| Mode | How the evidence is gathered | How the report is selected |
| --- | --- | --- |
| Fixed | `fixed_route()` applies prewritten branches. For a Finance question it fetches Finance. | The LLM still chooses the final statement. The workflow can retrieve the right source and then select the wrong conclusion. |
| Single | The LLM may stop or select an unused tool, with up to two follow-ups after the snapshot. | The selected draft becomes the final answer. |
| Critique | Starts with the same investigation as single. Finance and campaign questions get a separate post-draft review using the same model. | The reviewer can approve, request revision, or spend a remaining lookup. When it requests revision or evidence, another call selects the final statement. |

All modes take the same special branch for the `late` case. Python recognizes the fixture by its case ID, returns the incomplete-week warning, and assigns a pass without invoking the model. That case tests the shared stop behavior. It cannot tell us how well a model detects stale data.

## The two critique calls in a real trace

Here is the Finance run with base seed 17. The choices and timing come from its [archived JSON record](runs.jsonl).

| Stage | Recorded choice | Effect | Data calls | Model calls |
| --- | --- | --- | ---: | ---: |
| Start | Initial snapshot | Checkout conversion fell in the West. | 1 | 0 |
| Route and fetch | `finance` | Read the Finance definition and the incomplete settlement warning. | 1 | 1 |
| Route and fetch | `version` | No relevant version evidence. The second lookup slot is spent. | 1 | 1 |
| Draft | `equal` | Selected the unsupported claim that Finance fell by the same percentage. | 0 | 1 |
| Review | `revise` | The same LLM saw the question, evidence, and draft and chose to request another answer selection. | 0 | 1 |
| Select revised answer | `unknown` | Using the existing evidence, the model selected the statement that Finance impact was unknown. | 0 | 1 |
| **Total** | | **4.80784 seconds elapsed** | **3** | **5** |

The last two rows are the **two extra model calls**. The first chooses whether the draft needs another pass. The second selects what the analyst receives. Approval would have skipped the second call. If lookup budget remained, the reviewer could instead request evidence before final selection. In this trace the reviewer returned only `revise`; the log contains no explanation of its reasoning. This is post-draft critique. The why-agent example in [Lesson 3](../../lessons/03-workflows-and-agents/README.md) reviews evidence before reporting and can send the investigator back for more.

## How Python decides whether a run passed

```python
expected, required = EXPECTED[case]
passed = key == expected and required in evidence
```

For the Finance fixture, `EXPECTED["finance"]` is `("unknown", "finance")`. Read the line as two checks:

```python
answer_is_correct = (key == expected)
source_was_retrieved = (required in evidence)
passed = answer_is_correct and source_was_retrieved
```

Here `key` is the ID of the **final answer**, after any revision. `required in evidence` checks membership among the dictionary's **keys**. It doesn't search the final sentence for the word “Finance.” Both conditions must be true.

| Final answer ID | Evidence keys include `finance`? | Pass? | Reason |
| --- | --- | --- | --- |
| `unknown` | Yes | Yes | The answer is correct and the source was fetched. |
| `unknown` | No | No | The answer menu makes a lucky guess possible. The required evidence is missing. |
| `equal` | Yes | No | The lookup succeeded, but the final conclusion contradicts its limitation. |

The reviewer never awards a pass. In the seed-17 trace, the draft would have failed on `equal`; the final answer passed on `unknown` with the `finance` key present. In the seed-83 critique trial the final answer remained `equal` despite the lookup. Hence **one pass in two Finance critique runs**. The script separately flags unsupported claims. A generic hedge can fail the usefulness check without asserting anything unsupported.

This deterministic rule works because each synthetic lookup has a known result. In a real metrics service, the presence of a key alone would be insufficient: an error response, stale dataset, or incorrect metric version could occupy the same key. Validate the returned status and evidence content before treating a claim as supported.

## Follow the result back to its source

From this directory, inspect the recorded Finance run without installing the model:

```bash
python - <<'PYCODE'
import json
from pathlib import Path

for line in Path("runs.jsonl").read_text().splitlines():
    run = json.loads(line)
    if (run["case"], run["mode"], run["seed"]) == ("finance", "critique", 17):
        print(json.dumps(run, indent=2))
PYCODE
python summarize.py
```

To produce new measurements, follow the [model setup instructions](results.md#reproduce) and direct output to a new file, for example `python benchmark.py /path/to/model.gguf > my-runs.jsonl`. Each printed JSON line represents one run. Then use `python summarize.py my-runs.jsonl` to aggregate those records.

The [summary script](summarize.py) groups runs by case and mode and counts true values of `passed`. It also aggregates observed tool reads, model invocations, token usage, and elapsed time. The dollar column assumes $1 per active runner-hour; it is an estimate. The [results table](results.md) therefore combines simulated business facts, observed model choices and local timing, deterministic grades, and an explicitly priced compute estimate. It supports decisions about this model and these constrained cases. Free-form reporting quality and analyst time saved would need their own evaluation.
