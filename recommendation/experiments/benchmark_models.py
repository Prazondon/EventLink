
import time
import pandas as pd
import numpy as np

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# 1. Load business data


businesses = pd.read_csv("data/sample_businesses.csv")

business_texts = (
    businesses["name"] + ". Category: " +
    businesses["category"] + ". Location: " +
    businesses["location"] + ". Description: " +
    businesses["description"]
).tolist()


# 2. Define test customer queries


test_queries = [
    {
        "query": "I need a wedding planner in Kathmandu offering decoration and catering.",
        "expected": [1, 5]
    },
    {
        "query": "I want birthday party decorations and balloon arrangements.",
        "expected": [3]
    },
    {
        "query": "I need catering for a corporate event in Kathmandu.",
        "expected": [5]
    },
    {
        "query": "I want an outdoor destination wedding planner in Pokhara.",
        "expected": [4]
    },
    {
        "query": "I need professional sound, stage lighting and DJ services.",
        "expected": [6]
    }
]


# 3. Define models to compare


models_to_test = {
    "MiniLM-L6": "sentence-transformers/all-MiniLM-L6-v2",
    "MiniLM-L3": "sentence-transformers/paraphrase-MiniLM-L3-v2",
    "BGE-Small": "BAAI/bge-small-en-v1.5"
}

summary_results = []
ranking_results = []

# 4. Benchmark each model


for model_name, model_id in models_to_test.items():

    print("\n" + "=" * 50)
    print("Testing:", model_name)
    print("=" * 50)

    # Measure model loading time
    load_start = time.perf_counter()

    model = SentenceTransformer(model_id)

    load_time = time.perf_counter() - load_start

    # BGE recommends a retrieval instruction
    if model_name == "BGE-Small":
        queries = [
            "Represent this sentence for searching relevant passages: "
            + item["query"]
            for item in test_queries
        ]
    else:
        queries = [item["query"] for item in test_queries]

    # Encode business descriptions
    encode_start = time.perf_counter()

    business_embeddings = model.encode(
        business_texts,
        show_progress_bar=False,
        convert_to_numpy=True
    )

    business_encode_time = time.perf_counter() - encode_start

    # Encode customer queries
    query_start = time.perf_counter()

    query_embeddings = model.encode(
        queries,
        show_progress_bar=False,
        convert_to_numpy=True
    )

    query_encode_time = time.perf_counter() - query_start

    # Calculate cosine similarity
    scores = cosine_similarity(
        query_embeddings,
        business_embeddings
    )

  
    # 5. Evaluate ranking quality
 

    precision_values = []
    reciprocal_ranks = []

    for query_index, test_item in enumerate(test_queries):

        query = test_item["query"]
        expected_ids = test_item["expected"]

        ranked_indices = np.argsort(
            scores[query_index]
        )[::-1]

        top3_indices = ranked_indices[:3]

        top3_ids = [
            int(businesses.iloc[i]["business_id"])
            for i in top3_indices
        ]

        relevant_found = sum(
            1 for business_id in top3_ids
            if business_id in expected_ids
        )

        precision_at_3 = relevant_found / 3

        precision_values.append(precision_at_3)

        # Reciprocal rank of the first relevant result
        reciprocal_rank = 0

        for rank, index in enumerate(ranked_indices, start=1):

            business_id = int(
                businesses.iloc[index]["business_id"]
            )

            if business_id in expected_ids:
                reciprocal_rank = 1 / rank
                break

        reciprocal_ranks.append(reciprocal_rank)

        print("\nQuery:", query)
        print("Expected businesses:", expected_ids)
        print("Top 3 recommended:", top3_ids)

        for rank, index in enumerate(top3_indices, start=1):

            row = businesses.iloc[index]

            ranking_results.append({
                "model": model_name,
                "query": query,
                "rank": rank,
                "business_id": int(row["business_id"]),
                "business_name": row["name"],
                "similarity_score": float(
                    scores[query_index][index]
                ),
                "is_relevant": int(
                    row["business_id"] in expected_ids
                )
            })

 
    # 6. Save model results


    summary_results.append({
        "model": model_name,
        "model_id": model_id,
        "load_time_seconds": round(load_time, 2),
        "business_encoding_seconds": round(
            business_encode_time, 4
        ),
        "query_encoding_seconds": round(
            query_encode_time, 4
        ),
        "embedding_dimension": business_embeddings.shape[1],
        "precision_at_3": round(
            np.mean(precision_values), 4
        ),
        "mean_reciprocal_rank": round(
            np.mean(reciprocal_ranks), 4
        )
    })

    print("\nEmbedding dimension:", business_embeddings.shape[1])
    print("Model load time:", round(load_time, 2), "seconds")
    print("Business encoding time:", round(
        business_encode_time, 4
    ), "seconds")
    print("Query encoding time:", round(
        query_encode_time, 4
    ), "seconds")
    print("Precision@3:", round(
        np.mean(precision_values), 4
    ))
    print("MRR:", round(
        np.mean(reciprocal_ranks), 4
    ))

    del model


# 7. Create comparison report


summary_df = pd.DataFrame(summary_results)

ranking_df = pd.DataFrame(ranking_results)

summary_df.to_csv(
    "data/model_benchmark_summary.csv",
    index=False
)

ranking_df.to_csv(
    "data/model_benchmark_rankings.csv",
    index=False
)

print("\n" + "=" * 50)
print("FINAL MODEL COMPARISON")
print("=" * 50)

print(summary_df.to_string(index=False))

print("\nSaved reports:")
print("data/model_benchmark_summary.csv")
print("data/model_benchmark_rankings.csv")
