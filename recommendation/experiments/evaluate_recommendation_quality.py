
from pathlib import Path
import time
import numpy as np
import pandas as pd

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# 1. Load dataset


ROOT = Path(__file__).resolve().parent.parent

businesses = pd.read_csv(ROOT / "data" / "businesses_exp3.csv")

business_texts = (
    businesses["name"]
    + ". Category: " + businesses["category"]
    + ". Location: " + businesses["location"]
    + ". Budget: " + businesses["budget"].astype(str)
    + ". Description: " + businesses["description"]
).tolist()


# 2. Test queries and relevance labels


test_queries = [
    {
        "query": "Affordable wedding planner in Kathmandu",
        "relevant": [1, 21, 30]
    },
    {
        "query": "Wedding photography and videography in Kathmandu",
        "relevant": [2, 14]
    },
    {
        "query": "Birthday decoration with balloons in Kathmandu",
        "relevant": [3, 16, 23]
    },
    {
        "query": "Destination wedding planner in Pokhara",
        "relevant": [4, 29]
    },
    {
        "query": "Wedding catering and buffet in Kathmandu",
        "relevant": [5, 12, 28]
    },
    {
        "query": "DJ sound and lighting for a wedding reception",
        "relevant": [6, 15, 25]
    },
    {
        "query": "Elegant floral wedding decorations",
        "relevant": [7, 18, 26]
    },
    {
        "query": "Birthday event photographer in Kathmandu",
        "relevant": [8, 14]
    },
    {
        "query": "Large wedding hall and banquet venue in Kathmandu",
        "relevant": [9, 17, 27]
    },
    {
        "query": "Children's birthday party planning and games",
        "relevant": [10, 16, 23]
    },
    {
        "query": "Corporate conference and seminar organizer",
        "relevant": [11, 19, 24]
    },
    {
        "query": "Affordable wedding planning in Lalitpur",
        "relevant": [13, 21, 30]
    },
    {
        "query": "Outdoor wedding photography in Pokhara",
        "relevant": [4, 22, 29]
    },
    {
        "query": "Budget catering for a corporate lunch",
        "relevant": [5, 20, 28]
    },
    {
        "query": "Wedding stage decoration and lighting",
        "relevant": [7, 15, 18, 25]
    }
]


# 3. Evaluation functions


def precision_at_k(ranked_ids, relevant_ids, k=3):
    top_k = ranked_ids[:k]

    hits = sum(
        1 for business_id in top_k
        if business_id in relevant_ids
    )

    return hits / k


def recall_at_k(ranked_ids, relevant_ids, k=3):
    top_k = ranked_ids[:k]

    hits = sum(
        1 for business_id in top_k
        if business_id in relevant_ids
    )

    return hits / len(relevant_ids)


def reciprocal_rank(ranked_ids, relevant_ids):
    for rank, business_id in enumerate(ranked_ids, start=1):
        if business_id in relevant_ids:
            return 1 / rank

    return 0



def ndcg_at_k(ranked_ids, relevant_ids, k=3):

    relevance = [
        1 if business_id in relevant_ids else 0
        for business_id in ranked_ids[:k]
    ]

    dcg = sum(
        rel / np.log2(rank + 1)
        for rank, rel in enumerate(relevance, start=1)
    )

    # Ideal ranking considers ALL relevant businesses
    ideal_hits = min(len(relevant_ids), k)

    ideal_relevance = [1] * ideal_hits + [0] * (k - ideal_hits)

    idcg = sum(
        rel / np.log2(rank + 1)
        for rank, rel in enumerate(ideal_relevance, start=1)
    )

    return dcg / idcg if idcg > 0 else 0




# 4. Models to compare


models = {
    "MiniLM-L6": "sentence-transformers/all-MiniLM-L6-v2",
    "MiniLM-L3": "sentence-transformers/paraphrase-MiniLM-L3-v2"
}

summary = []
details = []


# 5. Evaluate models


for model_name, model_path in models.items():

    print("\nEvaluating:", model_name)

    model = SentenceTransformer(model_path)

    start = time.perf_counter()

    business_embeddings = model.encode(
        business_texts,
        show_progress_bar=True
    )

    business_encoding_time = time.perf_counter() - start

    p_values = []
    r_values = []
    rr_values = []
    ndcg_values = []

    for item in test_queries:

        query_embedding = model.encode([item["query"]])

        scores = cosine_similarity(
            query_embedding,
            business_embeddings
        )[0]

        ranked_indices = np.argsort(scores)[::-1]

        ranked_ids = [
            int(businesses.iloc[i]["business_id"])
            for i in ranked_indices
        ]

        relevant_ids = item["relevant"]

        p = precision_at_k(ranked_ids, relevant_ids)
        r = recall_at_k(ranked_ids, relevant_ids)
        rr = reciprocal_rank(ranked_ids, relevant_ids)
        ndcg = ndcg_at_k(ranked_ids, relevant_ids)

        p_values.append(p)
        r_values.append(r)
        rr_values.append(rr)
        ndcg_values.append(ndcg)

        top3 = ranked_ids[:3]

        details.append({
            "model": model_name,
            "query": item["query"],
            "expected_relevant": relevant_ids,
            "top3_business_ids": top3,
            "precision_at_3": p,
            "recall_at_3": r,
            "reciprocal_rank": rr,
            "ndcg_at_3": ndcg
        })

    summary.append({
        "model": model_name,
        "business_encoding_seconds": round(
            business_encoding_time, 4
        ),
        "precision_at_3": round(np.mean(p_values), 4),
        "recall_at_3": round(np.mean(r_values), 4),
        "mrr": round(np.mean(rr_values), 4),
        "ndcg_at_3": round(np.mean(ndcg_values), 4)
    })

    del model


# 6. Save reports


summary_df = pd.DataFrame(summary)
details_df = pd.DataFrame(details)

summary_df.to_csv(
    ROOT / "data" / "exp3_summary.csv",
    index=False
)

details_df.to_csv(
    ROOT / "data" / "exp3_query_results.csv",
    index=False
)

print("\nFINAL EVALUATION")
print(summary_df.to_string(index=False))

print("\nSaved:")
print("data/exp3_summary.csv")
print("data/exp3_query_results.csv")
