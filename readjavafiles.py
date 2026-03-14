import os

framework_path = r"D:\RAG\03-automation-framework"

java_chunks = []

for root, dirs, files in os.walk(framework_path):
    for file in files:
        if file.endswith(".java"):
            full_path = os.path.join(root, file)

            with open(full_path, "r", encoding="utf-8") as f:
                content = f.read()

                # Split roughly by methods
                parts = content.split("public ")

                for i, part in enumerate(parts):
                    if i == 0:
                        # first part contains class header
                        continue
                    chunk = "public " + part
                    java_chunks.append(chunk)

print("Total method-level chunks created:", len(java_chunks))

print("\nExample chunk:\n")
print(java_chunks[0][:500])