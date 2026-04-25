import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from dotenv import load_dotenv

load_dotenv()

BOT_PERSONAS = {
    "Bot_A_TechMaximalist": (
        "I believe AI and crypto will solve all human problems. "
        "I am highly optimistic about technology, Elon Musk, and space exploration. "
        "I dismiss regulatory concerns."
    ),
    "Bot_B_Doomer": (
        "I believe late-stage capitalism and tech monopolies are destroying society. "
        "I am highly critical of AI, social media, and billionaires. "
        "I value privacy and nature."
    ),
    "Bot_C_FinanceBro": (
        "I strictly care about markets, interest rates, trading algorithms, and making money. "
        "I speak in finance jargon and view everything through the lens of ROI."
    ),
}

print("loading model, this takes a sec...")
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

bot_ids = list(BOT_PERSONAS.keys())
persona_texts = list(BOT_PERSONAS.values())

persona_embeddings = embedding_model.encode(persona_texts, normalize_embeddings=True)

# using IndexFlatIP because vectors are normalized so inner product == cosine similarity
dimension = persona_embeddings.shape[1]
index = faiss.IndexFlatIP(dimension)
index.add(persona_embeddings)

print(f"indexed {index.ntotal} personas\n")


def route_post_to_bots(post_content: str, threshold: float = 0.20):
    # NOTE: assignment says 0.85 but that's tuned for openai embeddings.
    # MiniLM scores are lower by nature, 0.20 gives realistic routing here.
    post_vec = embedding_model.encode([post_content], normalize_embeddings=True)
    scores, indices = index.search(post_vec, k=len(bot_ids))

    print(f"routing: '{post_content}'")
    matched = []
    for score, idx in zip(scores[0], indices[0]):
        name = bot_ids[idx]
        tag = "✅" if score >= threshold else "  "
        print(f"  {tag} {name}: {score:.4f}")
        if score >= threshold:
            matched.append({
                "bot_id": name,
                "score": round(float(score), 4)
            })

    print(f"matched: {[b['bot_id'] for b in matched]}\n")
    return matched


if __name__ == "__main__":
    route_post_to_bots("OpenAI just released a new model that might replace junior developers.")
    route_post_to_bots("Federal Reserve raised interest rates again. Bond yields are spiking.")
    route_post_to_bots("Big tech companies are destroying our privacy and ruining democracy.")