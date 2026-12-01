"""Run the five catalog searches using the model files in the supplied directory."""
import argparse
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


CATALOG = [
    ("checkout", "Merchant checkout conversion rate", "checkout conversion"),
    ("signup", "Merchant signup conversion rate", "signup conversion"),
]
QUERIES = [
    "checkout conversion",
    "merchant signup",
    "conversion",
    "how often do shoppers finish paying",
    "refund rate",
]


def embed(text, tokenizer, session):
    tokens = tokenizer.encode(text)
    inputs = {
        "input_ids": np.array([tokens.ids], dtype=np.int64),
        "attention_mask": np.array([tokens.attention_mask], dtype=np.int64),
        "token_type_ids": np.array([tokens.type_ids], dtype=np.int64),
    }
    # One unpadded input per call. Mean-pool all non-padding token embeddings.
    hidden = session.run(None, inputs)[0][0]
    vector = hidden.mean(axis=0)
    return vector / np.linalg.norm(vector)


def main(model_dir):
    tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    session = ort.InferenceSession(str(model_dir / "model.onnx"), providers=["CPUExecutionProvider"])
    titles = np.stack([embed(title, tokenizer, session) for _, title, _ in CATALOG])
    for question in QUERIES:
        exact = [key for key, _, alias in CATALOG if alias == question.lower()]
        words = set(question.lower().split())
        counts = [len(words.intersection(title.lower().split())) for _, title, _ in CATALOG]
        keyword = [row[0] for row, count in zip(CATALOG, counts) if count and count == max(counts)]
        scores = titles @ embed(question, tokenizer, session)
        ranked = np.argsort(-scores)
        first, second = ranked
        # Illustrative selection rule, fixed for all five queries.
        if scores[first] < 0.40:
            action = "no match"
        elif scores[first] - scores[second] < 0.08:
            action = "clarify"
        else:
            action = CATALOG[first][0]
        print(question, exact, keyword,
              [(CATALOG[i][0], round(float(scores[i]), 3)) for i in ranked], action, sep=" | ")


def historical_case():
    # Effective-to dates are exclusive. YYYY-MM-DD strings sort chronologically.
    rows = [
        ("finance_tpv_v1", "Finance", True, "2026-01-01", "2026-07-01"),
        ("finance_tpv_v2", "Finance", True, "2026-07-01", "9999-12-31"),
        ("product_tpv_v1", "Product", True, "2026-01-01", "9999-12-31"),
    ]
    for as_of, expected in [("2026-05-31", "finance_tpv_v1"), ("2026-07-01", "finance_tpv_v2")]:
        ids = [key for key, owner, certified, start, end in rows
               if owner == "Finance" and certified and start <= as_of < end]
        assert ids == [expected], ids
        print(as_of, ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    main(parser.parse_args().model_dir)
    historical_case()
