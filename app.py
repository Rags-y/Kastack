from src.router import SupportRouter
from src.answerer import SupportAnswerer
from src.retriever import KnowledgeRetriever


def main():
    router = SupportRouter()
    retriever = KnowledgeRetriever()
    answerer = SupportAnswerer(retriever)

    print("=" * 60)
    print("Kastack - OrbitDesk Support Assistant")
    print("=" * 60)
    print("Type 'exit' to quit.\n")

    while True:
        question = input("You: ").strip()

        if question.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        if not question:
            print("Please enter a support question.\n")
            continue

        route = router.route(question)
        response = answerer.answer(question, route)

        print("\nClassification:", response["classification"])
        print("Confidence:", response["confidence"])
        print("Answer:", response["answer"])

        if response.get("requires_human"):
            print("Requires human:", True)

        if response.get("sources"):
            print("\nSources:")
            for source in response["sources"]:
                print(
                    f"- {source['source_id']}: "
                    f"{source['passage']}"
                )

        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    main()