# Lesson 3 · Who chooses the next investigation step?

An analyst asks, “Why did checkout conversion drop last week?” In Lesson 2 the application found the certified metric. Now the product has to decide what to check, when it has enough evidence, and how much investigation is worth paying for.

## Does a fixed workflow use AI?

Think of an Airflow DAG. If a freshness check fails, the DAG can branch, retry, or stop. It is a fixed workflow because its author specifies those transitions. An LLM can still write the summary. An agent gets discretion over some transitions. After seeing a device breakdown, it might request app versions, look for a regional incident, or stop. The model can only choose from the tools and actions the application allows.

| Design | Who decides the next step? | What the analyst receives |
| --- | --- | --- |
| Fixed workflow | Code resolves the metric, checks completeness, requests a predefined breakdown, and ends the investigation. | A templated or LLM-written account of the results. |
| Single agent | Within application limits, a model chooses follow-ups based on intermediate evidence. | The agent's answer after its investigation. |
| Agent with critique | A reviewer evaluates the evidence before reporting, or reviews a draft before delivery. The same model can perform the review in a separate call. | A report that may incorporate an additional query, a narrower claim, or an explicit limitation. |

A practical hybrid keeps permissions, metric versions, dates, filters, freshness, arithmetic, and budgets in code. It gives the model discretion where analysts would pick different next queries depending on what they found.

## From an observed change to a defensible answer

Suppose both weeks are complete and comparable. Orders fell from 800 to 740 across 10,000 checkout starts each week. Conversion fell from 8.0% to 7.4%, a decline of **0.6 percentage points**. Desktop stayed at 400 orders per 5,000 starts. Mobile fell from 400 to 340 per 5,000. All 60 fewer orders were on mobile.

**Exercise:** You have one call left. Repeat the device query or request an app-version breakdown?

Request completed orders and checkout starts by version for both weeks. Those counts help distinguish a decline within a version from a shift in traffic toward versions with lower conversion. If the shortfall is concentrated in version 5.2, an analyst can check payment errors there. To argue that the release caused the decline, look for additional evidence such as a new checkout error after rollout that cleared after rollback.

## When does dynamic investigation earn its complexity?

Start with the user's next decision. If they only ask where the decline occurred, the device result may already answer them. If they need to choose what to investigate first, the version query could save time. If analysts always check version after a mobile decline, an ordinary DAG branch can encode that rule. Give a model discretion where the best next step varies and a comparison shows that its choices help.

For a team with multidimensional anomaly detection, use the existing BI tool as the baseline. A dashboard may already show that the West accounts for the decline across devices. An additional breakdown alone makes a weak case for AI. Consider a harder follow-up: **“Does the checkout alert affect the KPI Finance reports, and what can I tell them this morning?”** The application must reconcile two certified definitions, their reporting periods, and the populations they cover. If Finance counts settled transactions and that period is incomplete, the checkout evidence supports reporting the checkout decline. The Finance impact remains unknown.

Ship decisions resemble UAT. Give each design the same incident and score whether the analyst gets a correct answer or useful next action. Compare elapsed time and cost. For illustration only, if a fixed answer takes 3 seconds and costs $0.01 while a deeper answer takes 8 seconds and costs $0.04, ask what decision improved for the extra 5 seconds and $0.03. The classroom experiment measured data calls; these time and price examples are hypothetical.

## Two places to put critique

**After drafting.** Imagine the draft says, “Finance data is incomplete, but Finance should expect a similar decline.” The reviewer sees the question, evidence, and draft. It can accept the supported checkout finding and flag the unsupported prediction about settled transactions. Code can enforce a completeness rule. A reviewer can also inspect the inference a sentence makes even when the sentence mentions the warning. To evaluate this reviewer, score the same draft before and after critique, counting both corrected errors and good answers made worse.

**Before reporting.** In why-agent, an investigation moves through planning, decomposition, drilling, and cross-checking. The critic then receives the question, hypotheses, tool evidence, question type via its rubric, and retry count. Its verdict controls whether the graph reports or loops back to decomposition with feedback. The feedback should identify one gap that another tool call could close. [Graph implementation](https://github.com/Isa-Mapo-Hackathon/why-agent/blob/a850f1d6380ea4f4d10ac1b913395021f154401c/agent/graph.py#L308-L378)

For example, an agent investigating Campaign A versus B has measured A and learned that it targets returning customers. Before explaining a gap, it needs B's rate. For comparisons, the critic looks for both headline numbers, a direct observation supporting the leading hypothesis, and consideration of an alternative. For exploratory questions, it checks for a direct answer from tool results and internal consistency. Overlap analysis and arithmetic decomposition are advisory. A weak verdict should identify a missing required check that a targeted call could materially improve. [Question-specific checks](https://github.com/Isa-Mapo-Hackathon/why-agent/blob/a850f1d6380ea4f4d10ac1b913395021f154401c/agent/prompts/__init__.py#L36-L62) · [Critique prompt](https://github.com/Isa-Mapo-Hackathon/why-agent/blob/a850f1d6380ea4f4d10ac1b913395021f154401c/agent/prompts/critique.md)

**What happens when retries run out?** At the limit, the graph can set `critique_passed = True` to enter reporting while recording that evidence may be incomplete. The final result carries the error. The report-writing prompt requests quantified attribution and does not explicitly include the retry warning. This creates a case worth testing: does the analyst actually see the limitation? Counting passes alone would misclassify a forced exit as a successful review. [Retry and report code](https://github.com/Isa-Mapo-Hackathon/why-agent/blob/a850f1d6380ea4f4d10ac1b913395021f154401c/agent/graph.py#L343-L455)

## Did dynamic investigation earn its cost in the lab?

Across six synthetic incidents at two seeds, fixed routing passed 4/12, the single agent passed 2/12, and selective critique passed 4/12. Critique corrected one Finance claim and one campaign comparison. It also turned a cautious missing-data answer into an unsupported numerical gap. The fixed and reviewed designs had the same pass count, but their median response times were 1.06 and 4.65 seconds respectively. Evidence-backed quality matters even when the final wording sounds right: the agent sometimes identified the right app version without ever querying version-level data.

For these cases, keep the existing BI workflow and improve how claims are checked against returned evidence before exposing automated conclusions. The benchmark used a small local model, synthetic tools, and a menu of possible answers. More varied incidents and real analyst outcomes would be needed to support a broader launch decision.

Read the [original guided comparison](../../experiments/03-investigation/README.md) and the [measured three-way results and traces](../../experiments/03-investigation/results.md).
