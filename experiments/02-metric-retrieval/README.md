# Experiment 02: Can search find the right certified metric?

**Question** — Does keyword search help a data agent find a metric when the user does not know its registered alias?

## Setup

Use the same synthetic catalog and five search phrases for both methods. The phrases are already extracted from the user’s question so the comparison isolates the search step. Run the two rules below by hand.

| Catalog title | Registered alias | Definition |
| --- | --- | --- |
| Merchant checkout conversion rate | `checkout conversion` | Completed orders divided by checkout starts |
| Merchant signup conversion rate | `signup conversion` | Completed merchant signups divided by signup starts |

1. **Exact lookup.** Lowercase the phrase and look for an exact registered alias. Return no match when no alias matches.
2. **Keyword search.** Lowercase and split the phrase and titles into words. Score each title by its number of shared words. Return the highest scoring title, keeping all ties. Return no match if every score is zero.

## Cases and hand-scored results

| Search phrase | Expected product behavior | Exact lookup | Keyword search |
| --- | --- | --- | --- |
| `checkout conversion` | Select checkout conversion. | Checkout | Checkout |
| `merchant signup` | Select signup conversion. | No match | Signup |
| `conversion` | Ask whether the user means checkout or signup. | No match | Both metrics |
| `how often do shoppers finish paying` | Select checkout conversion if supported by the search. Ask a follow-up when the match is uncertain. | No match | No match |
| `refund rate` | Report that this catalog has no certified refund metric. | No match | Both metrics |

Of the three phrases with a single intended metric, exact lookup retrieved **1 of 3** and keyword search retrieved **2 of 3**. The remaining two cases check how the product handles ambiguity and requests outside the catalog. For `conversion`, both matches are plausible and support a focused follow-up. For `refund rate`, both matches come from the shared word `rate`. Offering either conversion metric would mislead the user.

## Product decision

Use exact lookup for registered aliases and keyword search as a fallback. Specify what the application should do when search returns multiple plausible matches or only irrelevant candidates. Score the retrieval results and the application's decision separately. In these examples, the relevant action might be selecting the metric, asking for clarification, or reporting that the catalog has no suitable match.

## Limitations and extension

These are hand-scored results from a two-entry catalog and a simple word overlap rule. They describe this setup. A larger benchmark would give a better picture of how the methods behave on real catalog queries.

To add semantic search, embed the same catalog titles and five phrases, then record which candidates the search returns and how the application responds. Check whether “how often do shoppers finish paying?” retrieves checkout conversion and whether the application still withholds a match for `refund rate`. If you enrich the searchable catalog text with definitions, give keyword and semantic search the same fields for that comparison. Record the embedding model and matching rules. This extension is proposed and has no measured result yet.
