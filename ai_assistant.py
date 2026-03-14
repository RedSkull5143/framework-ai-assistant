import os
import chromadb
from sentence_transformers import SentenceTransformer
from groq import Groq
from dotenv import load_dotenv

# ==============================
# CONFIG
# ==============================
load_dotenv()  
VECTOR_DB_PATH = "./vector_db"
COLLECTION_NAME = "framework_chunks"
TOP_K = 6
MODEL_NAME = "llama-3.1-8b-instant"
MAX_TOKENS = 800

# ==============================
# 1️⃣ Load local embedding model
# ==============================

print("Loading embedding model...")
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# ==============================
# 2️⃣ Load persistent vector DB
# ==============================

print("Loading vector database...")
client = chromadb.PersistentClient(path=VECTOR_DB_PATH)
collection = client.get_collection(name=COLLECTION_NAME)

# ==============================
# 3️⃣ Setup Groq client
# ==============================

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY not found. Set it using environment variable.")

groq_client = Groq(api_key=api_key)

print("\n" + "="*70)
print("🚀 AI-Native Selenium Framework Assistant")
print("="*70)
print(f"Model: {MODEL_NAME} | Top-K: {TOP_K}")
print("Type 'exit' to quit.\n")

while True:
    try:
        query = input("🧠 Ask: ").strip()

        if not query:
            continue

        if query.lower() == "exit":
            print("\n👋 Exiting assistant. Goodbye!\n")
            break

        # Generate embedding
        query_embedding = embedding_model.encode(query).tolist()

        # Retrieve relevant chunks
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=TOP_K
        )

        retrieved_chunks = results.get("documents", [[]])[0]
        retrieved_metadata = results.get("metadatas", [[]])[0]

        if not retrieved_chunks:
            print("⚠ No relevant context found.\n")
            continue

        # Build context
        context_blocks = []
        for chunk, meta in zip(retrieved_chunks, retrieved_metadata):
            source_file = meta.get("file", "Unknown")
            context_blocks.append(
                f"[Source: {source_file}]\n{chunk}"
            )
        print("\n--- Retrieved Chunks ---\n")

        for chunk in retrieved_chunks:
            print(chunk)
            print("\n----------------------\n")
        context = "\n\n".join(context_blocks)

        prompt = f"""
You are a strict Selenium automation assistant.

STRICT RULES:
- Answer ONLY using the provided framework context.
- Do NOT invent methods or architecture.
- If not found, respond exactly:
  "Not implemented in this framework."

Framework Context:
{context}

Question:
{query}
"""

        response = groq_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a strict automation assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
            max_tokens=MAX_TOKENS
        )

        answer = response.choices[0].message.content

        print("\n" + "-"*70)
        print("📘 AI RESPONSE")
        print("-"*70)
        print(answer)

        print("\n📂 Sources:")
        for meta in retrieved_metadata:
            print("-", meta.get("file", "Unknown"))

        print("\n" + "="*70 + "\n")

    except KeyboardInterrupt:
        print("\n\n👋 Interrupted. Exiting.\n")
        break

    except Exception as e:
        print(f"\n❌ Error: {e}\n")