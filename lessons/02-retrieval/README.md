# Lesson 2: Retrieval

**AI PM objective** — Choose how an application finds evidence, and define when it should answer, ask for clarification, or stop.

In [Lesson 1](../01-model-behavior/README.md), we gave the model the conversion counts and watched how it used them. In a real product, a user might only ask, “Why did merchant conversion drop last week?” **Retrieval** is how the application finds the evidence for that question and brings it into the model’s context.

## What evidence does the application need?

| Evidence | Source | What it tells you |
| --- | --- | --- |
| Certified metric definition and version | Metric catalog in the semantic layer | Which numerator, denominator, and scope the metric uses |
| Rates and counts for two comparable periods | Metrics service | Whether the observed metric changed and whether both periods are complete |
| Segment breakdowns, data quality reports, or incident records | Metrics service and incident log | Where the change was concentrated and whether a known data issue could explain it |

Suppose the metrics service returns **8.0% for the previous week and 7.4% for last week**, with last week flagged `incomplete`. The application can show the reported values with the warning. It should hold off on confirming a drop or explaining its cause until the data is complete. Once a comparable drop is confirmed, segment and incident evidence can support an investigation. A segment breakdown can show where a drop was concentrated. Establishing a cause needs additional evidence.

Freshness is part of the evidence. If the service returns `incomplete` but the context pipeline passes only the two rates to the model, the application dropped a field that changes how the answer should read. This is the same failure pattern as losing the denominator in Lesson 1.

## Three ways to find a metric definition

| Method | How it works | Example |
| --- | --- | --- |
| Exact lookup | Resolve a known ID or registered alias. | `merchant_checkout_conversion_rate` fetches the certified definition. |
| Keyword search | Rank catalog entries by words in their titles or descriptions. | `merchant checkout conversion` matches a title with those words. |
| Semantic search | Represent the query and catalog text as numeric vectors called embeddings and rank by similarity. | “How often do shoppers finish paying?” might surface the checkout conversion metric despite little word overlap. |

Search supplies candidates. The certified catalog defines what those candidates mean. A high similarity score can surface both checkout conversion and payment authorization rate. Their denominators differ, so choosing between them changes the answer. When both interpretations are plausible, ask a focused follow-up.

The **semantic layer** defines business metrics and dimensions. **Semantic search** is one way users can find those definitions using everyday language.

## What is vector search?

Vector search finds catalog entries by comparing lists of numbers called *vectors*. In semantic search, a model learns to represent related text with similar vectors, or *embeddings*. This lets an analyst use different words from the metric owner.

Think of indexing as a DE job. For each catalog row, run its searchable text through an embedding model and store the vector alongside the metric ID. At query time, run the analyst’s question through the same model. Compare its vector with the stored vectors and return the IDs with the highest similarity. One common measure is *cosine similarity*, which compares vector directions. A similarity score is a ranking signal, not a probability that a metric is correct. The metrics service can fetch actual KPI values once the application resolves an ID.

For example, “how often do shoppers finish paying?” shares no words with “Merchant checkout conversion rate.” In the experiment below, checkout ranked first by vector similarity. It also ranked first for “refund rate,” even though this catalog contains no refund metric. The first result shows why embeddings can help; the second shows why the application needs a way to withhold a match.

## Which version should the agent retrieve?

To reproduce Finance’s May TPV report, search for the definition that was certified for Finance and effective during May. A Product definition can share the same name, and a newer Finance version can be correct for July. Use ownership, certification, and effective dates as eligibility filters. Then rank eligible entries if several plausible matches remain. Check the returned source ID against the expected historical version. The [worked TPV case](../../experiments/02-metric-retrieval/README.md#historical-finance-report) includes a boundary-date check.

## How RAG and MCP fit in

For “What was checkout conversion last week?”, the application resolves the metric ID, fetches the result for the requested dates, and passes the model the rate, counts, and freshness status. The model writes an answer based on that evidence. This is **retrieval-augmented generation (RAG)**. An exact lookup and a metrics query are enough for this example.

If the application calls the metrics service through a **Model Context Protocol (MCP)** tool, MCP provides the interface for the call. The semantic layer still defines the metric, and the metrics service still supplies the numbers.

## How to tell what went wrong

For each test question, first check whether the expected metric appeared in the retrieval results. Then check whether the application selected it, asked for clarification, or withheld a match as appropriate. If the right metric was selected and the answer omitted a freshness warning, follow the trace from the tool response through context preparation to the final answer. That shows whether the warning was lost before the model call or ignored afterward.

Aliases and keyword search give you a baseline when users use familiar metric names. If users describe metrics in their own words and the right metric is missing from the results, try semantic search. If the correct metric already appears but the application picks a similar one, focus on how it selects and confirms a match.

## Practice

A user asks, “Why did conversion drop last week?” The catalog returns two certified candidates. One divides completed orders by checkout starts and the other divides completed merchant signups by signup starts. The conversation gives no indication which one the user means. What should the agent ask first? Once the user answers, what evidence would you retrieve before explaining a drop?

<details>
<summary>Worked answer</summary>

Ask, “Do you mean checkout conversion or merchant signup conversion?” Then use the confirmed metric ID to retrieve the definition and version, the exact date ranges and filters, and the rates, counts, and freshness status for both periods. If the results are complete and comparable and they show a drop, investigate segment breakdowns and relevant data quality or incident evidence. If the recent period is incomplete, show that limitation and withhold an explanation of the drop.

</details>

Try the [metric catalog retrieval experiment](../../experiments/02-metric-retrieval/README.md) to compare all three methods and see why a result that ranks first can still be irrelevant.
