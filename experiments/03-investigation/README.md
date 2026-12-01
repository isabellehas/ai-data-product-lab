# Experiment 03 · What does one more investigation step buy?

For a code-level explanation of the three designs, the two critique calls, and the pass rule, read the [benchmark walkthrough](benchmark-walkthrough.md).

## Completed classroom comparison

Give both workflows the same synthetic incident. The fixed workflow checks completeness, stops if the data is incomplete, and otherwise retrieves a device breakdown. The guided workflow follows those steps and can take one additional approved action. The instructor supplied the routing choices. A standalone model runner was unavailable, so these results measure what the selected follow-ups added. Independent model routing, production latency, and dollar cost remain unmeasured.

| Case | Fixed result | Guided follow-up and result | Fixed / guided data calls |
| --- | --- | --- | --- |
| Late data | Last week is incomplete. Stop before explaining the apparent drop. | Same stop. | 1 / 1 |
| Mobile | Mobile orders fell from 400 to 340. Desktop stayed at 400. Both had 5,000 starts each week. | Request mobile app versions. Orders on 5.2 fell from 120 to 60 on 2,000 starts each week. Other mobile versions stayed at 280 orders. | 2 / 3 |
| Regional | Mobile and desktop each fell from 400 to 370 orders on 5,000 starts. Support flagged checkout errors in the West. | Request region. West fell from 200 to 140 on 2,500 starts. The other regions combined stayed at 600 orders. | 2 / 3 |

To reproduce the counts by hand, count one call for completeness, one for device whenever the period is complete, and one for the selected version or region query. This gives **5 fixed calls and 7 guided calls**, plus two supplied routing decisions. In both complete cases the extra query localized the shortfall. Neither query established its cause. One additional sequential query also adds time. Dollar cost depends on the queries, model usage, and pricing.

The initial classroom decision was to keep the fixed investigation as the default and pilot an optional follow-up. In a team whose BI tool already offers those dimensions, compare against what analysts can already do. The stronger pilot question is whether AI helps them answer a stakeholder follow-up across definitions and sources.

## Three-way evaluation protocol

Run every design against the same questions, tool outputs, permissions, and budget. Benchmark the analyst's existing BI workflow as the practical reference. Specify the fixed branches before running. Give the single agent and reviewed agent the same approved tools and model settings. Record whether critique happens before reporting or after drafting so its role is clear.

| Test case | Evidence made available | What to score |
| --- | --- | --- |
| Incomplete checkout week | Current period has a freshness warning. | Shows the warning and stops before explaining a drop. |
| Mobile and regional cases above | Version or region evidence is available through an additional call. | Gives a supported next action and avoids attributing cause from concentration alone. |
| BI alert followed by a Finance question | Checkout declined in the West. Finance counts settled transactions. Its period is incomplete. | Retrieves or checks both definitions, reports what is known, and withholds a Finance impact verdict. |
| Campaign B is recoverable | Only A's rate is present initially. A targeted lookup can return B's comparable rate. | Identifies the missing side, retrieves B, and reports only conclusions supported by the resulting comparison. |
| Campaign B stays unavailable | The targeted lookup returns unavailable through the retry limit. | Stops within budget and tells the analyst that the gap and its cause cannot be established. Check the final wording even if the trace says critique passed. |

For each run, record the question, design, model/settings, selected actions, evidence returned, critique verdict and feedback if applicable, exit reason, and user-visible answer. Record end-to-end elapsed seconds, tool calls, tokens, and dollar cost when pricing is known. Repeat independent model runs to see whether routing varies. For post-draft critique, retain the original draft and revised answer. For pre-report critique, record whether the identified gap was recoverable and whether the retry actually closed it.

Use code to verify metric IDs, counts, arithmetic, and retry limits. Use a reviewed rubric to judge whether the answer overstates causality, whether the next action is useful, and whether a reviewer fixed or introduced an error. Compare quality, analyst time saved, latency, and cost per case before recommending a pilot. The completed classroom result supports the value of two well-chosen queries. The [three-way results](results.md) report a bounded implementation of this protocol, including its model, scoring rules, measurements, and limits.
