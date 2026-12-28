
from pathlib import Path

import numpy as np
import pandas as pd

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity



# 1. PROJECT PATHS AND BUSINESS DATA


ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = ROOT / "data" / "businesses_exp3.csv"

businesses = pd.read_csv(DATA_PATH)

businesses["budget"] = pd.to_numeric(
    businesses["budget"],
    errors="coerce"
)

business_texts = (
    businesses["name"].fillna("")
    + ". Category: " + businesses["category"].fillna("")
    + ". Location: " + businesses["location"].fillna("")
    + ". Description: " + businesses["description"].fillna("")
).tolist()



# 2. TEST QUERIES AND MANUAL RELEVANCE LABELS


test_queries = [
    {
        "query": "I need an affordable wedding planner in Kathmandu.",
        "categories": ["Wedding Planner"],
        "location": "Kathmandu",
        "max_budget": 50000,
        "relevant": [30]
    },
    {
        "query": "I need wedding photography in Lalitpur.",
        "categories": ["Photography"],
        "location": "Lalitpur",
        "max_budget": 30000,
        "relevant": [2]
    },
    {
        "query": "I need birthday decorations and balloons in Kathmandu.",
        "categories": ["Event Decoration", "Birthday Planner"],
        "location": "Kathmandu",
        "max_budget": 20000,
        "relevant": [3, 16]
    },
    {
        "query": "I want a destination wedding planner in Pokhara.",
        "categories": ["Wedding Planner", "Outdoor Event Planner"],
        "location": "Pokhara",
        "max_budget": 100000,
        "relevant": [4, 29]
    },
    {
        "query": "I need wedding catering in Kathmandu.",
        "categories": ["Catering"],
        "location": "Kathmandu",
        "max_budget": 35000,
        "relevant": [5]
    },
    {
        "query": "I need sound and lighting for an event in Kathmandu.",
        "categories": ["Sound and Lighting"],
        "location": "Kathmandu",
        "max_budget": 30000,
        "relevant": [6]
    },
    {
        "query": "I need floral wedding decorations in Lalitpur.",
        "categories": ["Event Decoration"],
        "location": "Lalitpur",
        "max_budget": 40000,
        "relevant": [7]
    },
    {
        "query": "I need a corporate event planner in Kathmandu.",
        "categories": ["Corporate Event Planner"],
        "location": "Kathmandu",
        "max_budget": 70000,
        "relevant": [11]
    },
    {
        "query": "I need a traditional wedding venue in Bhaktapur.",
        "categories": ["Event Venue"],
        "location": "Bhaktapur",
        "max_budget": 70000,
        "relevant": [27]
    },
    {
        "query": "I need wedding catering in Lalitpur.",
        "categories": ["Catering"],
        "location": "Lalitpur",
        "max_budget": 45000,
        "relevant": [28]
    }
]


# 3. EVALUATION METRICS


def precision_at_k(ranked_ids, relevant_ids, k=3):

    hits = sum(
        1 for business_id in ranked_ids[:k]
        if business_id in relevant_ids
    )

    return hits / k


def recall_at_k(ranked_ids, relevant_ids, k=3):

    hits = sum(
        1 for business_id in ranked_ids[:k]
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

    ideal_hits = min(len(relevant_ids), k)

    ideal_relevance = (
        [1] * ideal_hits + [0] * (k - ideal_hits)
    )

    idcg = sum(
        rel / np.log2(rank + 1)
        for rank, rel in enumerate(ideal_relevance, start=1)
    )

    return dcg / idcg if idcg > 0 else 0


# 4. STRUCTURED MATCHING SCORE


def structured_score(business, query):

    scores = []
    weights = []

    # Category matching: 45% of structured score
    if query["categories"]:

        category_match = (
            business["category"] in query["categories"]
        )

        scores.append(float(category_match))
        weights.append(0.45)

    # Location matching: 25%
    if query["location"]:

        location_match = (
            str(business["location"]).strip().lower()
            == query["location"].strip().lower()
        )

        scores.append(float(location_match))
        weights.append(0.25)

    # Budget compatibility: 30%
    if query["max_budget"] is not None:

        budget = business["budget"]

        if pd.isna(budget):
            budget_match = 0.0

        elif budget <= query["max_budget"]:
            budget_match = 1.0

        else:
            budget_match = query["max_budget"] / budget

        scores.append(float(budget_match))
        weights.append(0.30)

    # Redistribute weights when an attribute is unspecified
    if not scores:
        return 0.0

    return np.average(scores, weights=weights)



# 5. LOAD MINI-LM-L3


print("\nLoading MiniLM-L3 model...")

model = SentenceTransformer(
    "sentence-transformers/paraphrase-MiniLM-L3-v2"
)

print("Generating business embeddings...")

business_embeddings = model.encode(
    business_texts,
    show_progress_bar=True
)



# 6. RUN THREE RECOMMENDATION METHODS


methods = {
    "Semantic-only": [],
    "Structured-only": [],
    "Combined-hybrid": []
}

detail_results = []

for query_index, query in enumerate(test_queries):

    query_embedding = model.encode([query["query"]])

    semantic_scores = cosine_similarity(
        query_embedding,
        business_embeddings
    )[0]

    # Convert cosine similarity from [-1, 1] to [0, 1]
    semantic_scores = (semantic_scores + 1) / 2

    structured_scores = np.array([
        structured_score(row, query)
        for _, row in businesses.iterrows()
    ])

    # Equal weighting for semantic and structured scores
    hybrid_scores = (
        0.50 * semantic_scores
        + 0.50 * structured_scores
    )

    method_scores = {
        "Semantic-only": semantic_scores,
        "Structured-only": structured_scores,
        "Combined-hybrid": hybrid_scores
    }

    for method_name, scores in method_scores.items():

        ranked_indices = np.argsort(scores)[::-1]

        ranked_ids = [
            int(businesses.iloc[i]["business_id"])
            for i in ranked_indices
        ]

        relevant_ids = query["relevant"]

        methods[method_name].append({
            "precision": precision_at_k(
                ranked_ids, relevant_ids
            ),
            "recall": recall_at_k(
                ranked_ids, relevant_ids
            ),
            "mrr": reciprocal_rank(
                ranked_ids, relevant_ids
            ),
            "ndcg": ndcg_at_k(
                ranked_ids, relevant_ids
            )
        })

        # Save top three recommendations
        for rank, index in enumerate(ranked_indices[:3], start=1):

            business = businesses.iloc[index]

            detail_results.append({
                "query_number": query_index + 1,
                "query": query["query"],
                "method": method_name,
                "rank": rank,
                "business_id": int(business["business_id"]),
                "business_name": business["name"],
                "category": business["category"],
                "location": business["location"],
                "budget_npr": business["budget"],
                "score": float(scores[index]),
                "is_relevant": int(
                    business["business_id"] in relevant_ids
                )
            })



# 7. CALCULATE FINAL METRICS


summary_results = []

for method_name, results in methods.items():

    summary_results.append({
        "method": method_name,

        "precision_at_3": round(
            np.mean([r["precision"] for r in results]), 4
        ),

        "recall_at_3": round(
            np.mean([r["recall"] for r in results]), 4
        ),

        "mrr": round(
            np.mean([r["mrr"] for r in results]), 4
        ),

        "ndcg_at_3": round(
            np.mean([r["ndcg"] for r in results]), 4
        )
    })



# 8. SAVE REPORTS


summary_df = pd.DataFrame(summary_results)

details_df = pd.DataFrame(detail_results)

summary_df.to_csv(
    ROOT / "data" / "exp4_summary.csv",
    index=False
)

details_df.to_csv(
    ROOT / "data" / "exp4_rankings.csv",
    index=False
)



# 9. DISPLAY RESULTS


print("\n" + "=" * 65)
print("EXPERIMENT 4: FINAL COMPARISON")
print("=" * 65)

print(summary_df.to_string(index=False))

print("\nReports saved:")
print("data/exp4_summary.csv")
print("data/exp4_rankings.csv")

print("\nExperiment completed successfully!")
