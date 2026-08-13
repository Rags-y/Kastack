import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KnowledgeRetriever:
    """
    Local TF-IDF retriever for OrbitDesk documentation.

    Current knowledge-base documents are treated as the
    primary source of truth. Resolved cases are secondary.
    """

    def __init__(
        self,
        knowledge_base_dir="knowledge_base",
        resolved_cases_path="resolved_cases.json",
    ):
        self.knowledge_base_dir = Path(knowledge_base_dir)
        self.resolved_cases_path = Path(resolved_cases_path)

        self.documents = []
        self.vectorizer = None
        self.matrix = None

        self._load_documents()
        self._build_index()

    def _load_documents(self):
        """Load current knowledge-base markdown files."""

        if not self.knowledge_base_dir.exists():
            raise FileNotFoundError(
                f"Knowledge base not found: "
                f"{self.knowledge_base_dir}"
            )

        for path in sorted(
            self.knowledge_base_dir.glob("*.md")
        ):
            text = path.read_text(
                encoding="utf-8",
                errors="replace",
            )

            document_id = self._extract_document_id(text)

            self.documents.append(
                {
                    "source_id": document_id or path.stem,
                    "filename": path.name,
                    "type": "knowledge_base",
                    "text": text,
                }
            )

        self._load_resolved_cases()

    def _load_resolved_cases(self):
        """
        Load resolved cases as secondary evidence.

        Superseded cases are deliberately excluded from
        the retrieval index so obsolete guidance cannot
        override current documentation.
        """

        if not self.resolved_cases_path.exists():
            return

        try:
            data = json.loads(
                self.resolved_cases_path.read_text(
                    encoding="utf-8"
                )
            )
        except (json.JSONDecodeError, OSError):
            return

        for case in data.get("cases", []):
            if case.get("status") == "superseded":
                continue

            case_id = case.get("case_id")

            if not case_id:
                continue

            text_parts = [
                case.get("title", ""),
                *case.get("symptoms", []),
                *case.get("resolution", []),
                case.get("important_limit", ""),
            ]

            text = "\n".join(
                part
                for part in text_parts
                if part
            )

            self.documents.append(
                {
                    "source_id": case_id,
                    "filename": "resolved_cases.json",
                    "type": "resolved_case",
                    "text": text,
                }
            )

    @staticmethod
    def _extract_document_id(text):
        """Extract document_id from YAML front matter."""

        match = re.search(
            r"document_id:\s*([A-Za-z0-9_-]+)",
            text,
            re.IGNORECASE,
        )

        if match:
            return match.group(1)

        return None

    def _build_index(self):
        """Build the local TF-IDF search index."""

        if not self.documents:
            raise ValueError(
                "No knowledge-base documents were loaded."
            )

        corpus = [
            document["text"]
            for document in self.documents
        ]

        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
        )

        self.matrix = self.vectorizer.fit_transform(
            corpus
        )

    def search(
        self,
        query,
        top_k=5,
        min_score=0.05,
    ):
        """
        Retrieve the most relevant documents.

        Returns a list containing source ID, score,
        document type and relevant text.
        """

        query = str(query).strip()

        if not query:
            return []

        query_vector = self.vectorizer.transform(
            [query]
        )

        similarities = cosine_similarity(
            query_vector,
            self.matrix,
        )[0]

        ranked_indices = similarities.argsort()[::-1]

        results = []

        for index in ranked_indices[:top_k]:
            score = float(similarities[index])

            if score < min_score:
                continue

            document = self.documents[index]

            results.append(
                {
                    "source_id": document["source_id"],
                    "filename": document["filename"],
                    "type": document["type"],
                    "score": round(score, 4),
                    "text": document["text"],
                }
            )

        return results


if __name__ == "__main__":
    retriever = KnowledgeRetriever()

    print(
        f"Loaded {len(retriever.documents)} documents."
    )

    question = (
        "How can an Analyst create an API credential?"
    )

    results = retriever.search(
        question,
        top_k=3,
    )

    for result in results:
        print(
            f"\n{result['source_id']} "
            f"({result['score']}):"
        )
        print(result["text"][:500])