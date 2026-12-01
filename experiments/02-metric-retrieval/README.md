# Experiment 02: Can search find the right certified metric?

**Question** — Which retrieval method finds the intended metric, and when should the application clarify or withhold a result?

## Setup

Use the same synthetic catalog and five search phrases for all three methods. The phrases are already extracted from the user’s question so the comparison isolates the search step. Run the two rules below by hand.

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

## Measured vector search

We embedded the same two catalog titles and five phrases using the quantized ONNX version of all-MiniLM-L6-v2. Each text was embedded separately, mean-pooled, and normalized. The dot product of these normalized vectors gives cosine similarity. Exact lookup continued to use the registered aliases. Keyword and vector search both saw only titles.

| Phrase | Checkout score | Signup score | First ranked | Expected application action |
| --- | ---: | ---: | --- | --- |
| checkout conversion | 0.777 | 0.702 | Checkout | Select checkout |
| merchant signup | 0.640 | 0.702 | Signup | Select signup |
| conversion | 0.655 | 0.599 | Checkout | Clarify which conversion |
| how often do shoppers finish paying | 0.687 | 0.635 | Checkout | Select checkout if sufficiently supported; otherwise clarify |
| refund rate | 0.646 | 0.604 | Checkout | Report no suitable metric |

On the three cases with one intended source, vector search ranked the target first **3/3**, versus **2/3** for keyword and **1/3** for exact alias lookup. That measures retrieval. For selection, we also tried a simple rule: return no match below 0.40, ask for clarification if the top two scores differ by less than 0.08, and otherwise select the leader. All five returned **clarify**. This handled the ambiguous query, but it also asked unnecessary questions for clear matches and failed to reject the refund query. The thresholds illustrate a policy; they have not been validated on held-out queries.

## Historical Finance report

Question: “Which definition should I use to reproduce Finance’s May 2026 total payment volume (TPV) report?” All three synthetic records match TPV and are certified.

| Metric ID | Owner | Effective interval |
| --- | --- | --- |
| finance_tpv_v1 | Finance | January 1 through June 30, 2026 |
| finance_tpv_v2 | Finance | July 1, 2026 onward |
| product_tpv_v1 | Product | January 1, 2026 onward |

Filtering to certified Finance records leaves two candidates. Filtering for May 31 yields **finance_tpv_v1**. Either Finance definition covers its entire applicable month in this fixture. Taking the latest certified Finance record would incorrectly select v2 for May. As a boundary check, the same lookup for July 1 returns **finance_tpv_v2**. The script asserts the exact IDs for both dates, using an inclusive start and exclusive end.

## Reproduce the comparison

From the repository root, use a Python virtual environment and a temporary model directory. The script prints both baselines, the ranked candidates and scores, the vector policy action, and the historical lookups. The run used NumPy 2.5.5, ONNX Runtime 1.32.0, and tokenizers 0.23.3. The model revision and quantization are pinned below.

```bash
python3 -m venv /tmp/retrieval-venv
source /tmp/retrieval-venv/bin/activate
python -m pip install numpy==2.5.5 onnxruntime==1.32.0 tokenizers==0.23.3
model_dir=$(mktemp -d)
model_url=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
curl -fLsS "$model_url/tokenizer.json" -o "$model_dir/tokenizer.json"
curl -fLsS "$model_url/onnx/model_quint8_avx2.onnx" -o "$model_dir/model.onnx"
python experiments/02-metric-retrieval/compare.py "$model_dir"
```

## Product decision and limits

Use exact lookup for registered names. Keyword search helped with partial titles but produced false matches on the generic word “rate.” Vector search recovered the checkout paraphrase, so it is a candidate generator worth testing on analyst language. A first-place ranking alone was insufficient for automatic selection. Keep domain and version constraints explicit, and evaluate clarification and no-match decisions on labeled cases before rolling out an acceptance rule.

This exercise has two titles and five phrases. It establishes behavior on those inputs. A rollout decision needs a larger, held-out catalog benchmark with realistic ambiguity, unsupported requests, and more near-matching definitions.
