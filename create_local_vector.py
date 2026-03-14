import os
import re
import chromadb
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

# ============================================================
# CONFIGURATION
# ============================================================
load_dotenv()  
FRAMEWORK_PATH = os.getenv("FRAMEWORK_PATH")
VECTOR_DB_PATH = "./vector_db"
COLLECTION_NAME = "framework_chunks"

# Directories we NEVER want to index
EXCLUDED_DIRS = ["target", "test-output", ".idea", ".git"]

# ============================================================
# 1️⃣ Load Local Embedding Model
# ============================================================

print("🔄 Loading embedding model...")
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# ============================================================
# 2️⃣ Scan & Chunk Java Source Files
# ============================================================

print("🔍 Scanning framework for Java files...")

chunks_data = []  # we store (chunk_text, metadata) together

for root, dirs, files in os.walk(FRAMEWORK_PATH):

    # Remove unwanted directories from traversal
    dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]

    for file in files:
        if not file.endswith(".java"):
            continue

        full_path = os.path.join(root, file)

        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        # ------------------------------------------------------
        # Extract class name (simple regex)
        # ------------------------------------------------------
        class_match = re.search(r'class\s+(\w+)', content)
        class_name = class_match.group(1) if class_match else "UnknownClass"

        # ------------------------------------------------------
        # Split by method (simple approach)
        # NOTE: We split by 'public ' but keep context metadata
        # ------------------------------------------------------
        parts = content.split("public ")

        for i, part in enumerate(parts):
            if i == 0:
                continue  # skip content before first public

            method_chunk = "public " + part

            # Add structured context to improve retrieval
            chunk_text = f"""
File: {file}
Class: {class_name}
Path: {full_path}

{method_chunk}
"""

            metadata = {
                "file": file,
                "class": class_name,
                "path": full_path
            }

            chunks_data.append((chunk_text, metadata))

print(f"✅ Total method-level chunks created: {len(chunks_data)}")

# ============================================================
# 3️⃣ Create / Reset Persistent Vector DB
# ============================================================

print("🗂 Setting up vector database...")

# IMPORTANT:
# If rebuilding embeddings, manually delete ./vector_db folder before running

client = chromadb.PersistentClient(path=VECTOR_DB_PATH)

collection = client.get_or_create_collection(name=COLLECTION_NAME)

# ============================================================
# 4️⃣ Generate Embeddings & Store in Chroma
# ============================================================

print("⚡ Generating embeddings and storing...")

for i, (chunk_text, metadata) in enumerate(chunks_data):
    embedding = embedding_model.encode(chunk_text).tolist()

    collection.add(
        documents=[chunk_text],
        embeddings=[embedding],
        ids=[f"chunk_{i}"],
        metadatas=[metadata]
    )

print("🚀 Local embeddings created and stored successfully!")