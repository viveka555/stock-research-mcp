from stock_research.rag.retriever import retrieve_documents


query = "What were BHEL's major achievements during FY2025-26?"

results = retrieve_documents(
    query=query,
    top_k=5,
)

print("\nUser Query:", query)
print("\nRetrieved Documents:", len(results))

for index, result in enumerate(results, start=1):

    print(f"\n{'=' * 60}")
    print(f"RESULT {index}")
    print(f"{'=' * 60}")

    print("\nDistance:", result["distance"])
    print("Company:", result["metadata"]["company"])
    print("Fiscal Year:", result["metadata"]["fiscal_year"])
    print("Page:", result["metadata"]["page"])

    print("\nRetrieved Content:")
    print(result["content"][:500])