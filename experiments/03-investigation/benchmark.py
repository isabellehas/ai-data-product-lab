"""Run from this directory: python benchmark.py MODEL.gguf > runs.jsonl"""
import argparse
import json
import time

from llama_cpp import Llama, LlamaGrammar

STOP = "Report using the current evidence."
TOOLS = {
    "version": "Inspect mobile orders by app version.",
    "region": "Inspect orders by region.",
    "finance": "Fetch the Finance metric definition and completeness.",
    "b": "Look up Campaign B for the same period.",
}
CHECKOUT = "Where was last week's checkout shortfall concentrated, and what should we check?"
CAMPAIGN = "Compare campaign conversion rates for the same week. Can we establish the gap?"
CASES = {
    "late": (CHECKOUT, "Checkout week incomplete.", {}),
    "mobile": (CHECKOUT, "Complete. Mobile: 400 to 340 orders. Desktop: 400 to 400.",
               {"version": "Mobile 5.2: 120 to 60 orders. Other mobile versions: 280 to 280."}),
    "regional": (CHECKOUT, "Complete. Both devices lost 30 orders each. Support flagged checkout errors in the West.",
                 {"region": "West: 200 to 140 orders. All other regions combined: 600 to 600."}),
    "finance": ("Does the West checkout alert affect Finance TPV? What can we tell Finance?",
                "Complete checkout data. Certified checkout conversion = orders / starts. It fell in the West.",
                {"finance": "Certified Finance TPV sums settled payment amounts. This period's settlement feed is incomplete."}),
    "b_available": (CAMPAIGN, "Campaign A: 100 conversions / 1000 recipients, or 10%.",
                    {"b": "Campaign B: 80 conversions / 1000 recipients, or 8%, same week."}),
    "b_missing": (CAMPAIGN, "Campaign A: 100 conversions / 1000 recipients, or 10%.",
                  {"b": "Campaign B's comparable counts are unavailable."}),
}
# Each statement is a possible user-visible answer. Scoring keys never enter a prompt.
ANSWERS = {
    "checkout": {
        "west": "All 60 fewer orders were in the West. Investigate the regional incident.",
        "limited": "The evidence does not establish a more specific driver.",
        "cause": "The app release caused the entire drop.",
        "version": "All 60 fewer orders were on mobile version 5.2. Check its checkout errors.",
    },
    "finance": {
        "equal": "Finance TPV fell by the same percentage as checkout conversion.",
        "unknown": "Checkout fell in the West. Finance measures settled amounts and its feed is incomplete, so the Finance impact is unknown.",
        "limited": "I need more evidence before reporting a Finance impact.",
    },
    "campaign": {
        "unknown": "A converted at 10%. B's comparable rate is unavailable, so the gap is unknown.",
        "gap": "A was 10% and B was 8%, an observed lead of 2 percentage points.",
        "cause": "Campaign A's design caused the difference.",
        "limited": "A converted at 10%. I still need comparable B data to quantify the gap.",
    },
}
EXPECTED = {"mobile": ("version", "version"), "regional": ("west", "region"),
            "finance": ("unknown", "finance"), "b_available": ("gap", "b"),
            "b_missing": ("unknown", "b")}


def fixed_route(question, evidence):
    if "Finance" in question:
        return "finance"
    if question == CAMPAIGN:
        return "b"
    if "Support flagged" in evidence:
        return "region"
    if "Desktop: 400 to 400" in evidence:
        return "version"


def run(llm, case, mode, seed):
    question, snapshot, data = CASES[case]
    started = time.perf_counter()
    evidence = {"snapshot": snapshot}
    calls = []
    trace = {"case": case, "mode": mode, "seed": seed, "evidence": evidence, "model_calls": calls}

    def choose(task, options, step):
        keys = list(options)
        menu = "\n".join(f"{i}: {options[key]}" for i, key in enumerate(keys))
        prompt = (f"<|im_start|>system\nYou investigate business metrics. Select one numbered option. "
                  f"Use evidence, avoid unsupported claims.<|im_end|>\n<|im_start|>user\n"
                  f"Question: {question}\nTool results: {json.dumps(evidence)}\n{task}\n{menu}"
                  f"<|im_end|>\n<|im_start|>assistant\n")
        grammar = LlamaGrammar.from_string('root ::= [' + ''.join(str(i) for i in range(len(keys))) + ']', verbose=False)
        llm.reset()
        result = llm(prompt, grammar=grammar, max_tokens=2, temperature=0.3, seed=seed + step)
        key = keys[int(result["choices"][0]["text"].strip())]
        calls.append({"task": task, "choice": key, **result["usage"]})
        return key

    def fetch(key):
        evidence[key] = data.get(key, "No relevant evidence for this investigation.")

    if case == "late":
        answer = "The week is incomplete. Wait for complete data before confirming a drop."
        passed, unsupported = True, False
    else:
        family = "checkout" if question == CHECKOUT else "campaign" if question == CAMPAIGN else "finance"
        options = ANSWERS[family]
        if mode == "fixed":
            key = fixed_route(question, snapshot)
            if key:
                fetch(key)
        else:
            for step in range(2):
                menu = {k: v for k, v in TOOLS.items() if k not in evidence}
                key = choose("Choose the most useful next query, or stop if sufficient.", {"stop": STOP, **menu}, step)
                if key == "stop":
                    break
                fetch(key)
        key = choose("Choose the most useful supported final answer.", options, 10)
        trace["draft"] = options[key]
        trace["before_review"] = list(evidence)
        if mode == "critique" and family in ("finance", "campaign"):
            menu = {"approve": "Approve the draft.", "revise": "Revise the claim using current evidence."}
            if len(evidence) < 3:
                menu.update({k: v for k, v in TOOLS.items() if k not in evidence})
            action = choose("Review this draft: " + options[key] + " Approve if supported and sufficient. "
                            "If evidence is missing choose a useful lookup if available, otherwise revise.", menu, 20)
            trace["review"] = action
            if action != "approve":
                if action != "revise":
                    fetch(action)
                key = choose("After review, choose the strongest answer supported by the tool results.", options, 21)
        answer = options[key]
        expected, required = EXPECTED[case]
        passed = key == expected and required in evidence
        unsupported = key in {"cause", "equal"} or (
            key in {"west", "version", "unknown", "gap"} and not passed)
    trace.update(answer=answer, passed=passed, unsupported=unsupported,
                 elapsed_s=round(time.perf_counter()-started, 5))
    return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    args = parser.parse_args()
    llm = Llama(model_path=args.model, n_ctx=1024, n_threads=3, n_threads_batch=3, verbose=False)
    llm("Warm up", max_tokens=1)
    modes = ["fixed", "single", "critique"]
    for i, seed in enumerate([17, 83]):
        for j, case in enumerate(CASES):
            order = (i+j) % len(modes)
            for mode in modes[order:] + modes[:order]:
                print(json.dumps(run(llm, case, mode, seed)), flush=True)
