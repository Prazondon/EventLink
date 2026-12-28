
from sentence_transformers import SentenceTransformer
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

# Load sample business data
businesses = pd.read_csv("data/sample_businesses.csv")

# Load pretrained Hugging Face model
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

# Convert business descriptions into embeddings
descriptions = businesses["description"].tolist()

business_embeddings = model.encode(
    descriptions,
    show_progress_bar=True
)

print("Number of businesses:", len(businesses))
print("Embedding shape:", business_embeddings.shape)

# Example customer preference
customer_preference = [
    "I need a wedding planner in Kathmandu "
    "who provides decoration and catering services."
]

# Convert customer preference into embedding
customer_embedding = model.encode(customer_preference)

# Calculate similarity
similarities = cosine_similarity(
    customer_embedding,
    business_embeddings
)[0]

# Rank businesses
businesses["similarity_score"] = similarities

recommendations = businesses.sort_values(
    by="similarity_score",
    ascending=False
)

print("\nRecommended businesses:")

print(
    recommendations[
        ["name", "category", "similarity_score"]
    ].to_string(index=False)
)
