from typing import Any, Dict, List


class SupportAnswerer:
    """
    Generates grounded OrbitDesk support responses from
    retrieved evidence.

    This component does not use external knowledge or an LLM.
    Answers are constructed from the supplied knowledge base
    and resolved cases only.
    """

    def __init__(self, retriever):
        self.retriever = retriever

    def answer(
        self,
        question: str,
        route: Dict[str, Any],
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """
        Produce a structured support response.

        Output follows the assignment's output_schema.json.
        """

        question = str(question or "").strip()
        classification = route.get(
            "classification",
            "safe_failure",
        )

        # -------------------------------------------------
        # 1. Empty question
        # -------------------------------------------------

        if not question:
            return self._response(
                classification="requires_clarification",
                answer="Please provide your OrbitDesk support question.",
                sources=[],
                confidence=0.99,
                requires_human=False,
                reason="No question was provided.",
                clarification_question=(
                    "What OrbitDesk feature or issue do you need help with?"
                ),
            )

        # -------------------------------------------------
        # 2. Out-of-scope
        # -------------------------------------------------

        if classification == "out_of_scope":
            return self._response(
                classification="out_of_scope",
                answer=(
                    "I can only help with OrbitDesk support topics "
                    "covered by the supplied documentation."
                ),
                sources=[],
                confidence=route.get("confidence", 0.96),
                requires_human=False,
                reason=route.get(
                    "reason",
                    "The request is outside the supplied knowledge base.",
                ),
            )

        # -------------------------------------------------
        # 3. Clarification
        # -------------------------------------------------

        if classification == "requires_clarification":
            return self._response(
                classification="requires_clarification",
                answer=(
                    "I need a little more information to identify "
                    "the correct OrbitDesk troubleshooting path."
                ),
                sources=[],
                confidence=route.get("confidence", 0.90),
                requires_human=False,
                reason=route.get(
                    "reason",
                    "The request does not contain enough information.",
                ),
                clarification_question=(
                    "What OrbitDesk feature is affected, and what "
                    "error message or status do you see?"
                ),
            )

        # -------------------------------------------------
        # 4. Explicit escalation
        # -------------------------------------------------

        if classification == "requires_escalation":
            return self._build_escalation_response(
                question,
                route,
                top_k,
            )

        # -------------------------------------------------
        # 5. Safe failure
        # -------------------------------------------------

        if classification == "safe_failure":
            return self._response(
                classification="safe_failure",
                answer=(
                    "I could not find enough evidence in the supplied "
                    "OrbitDesk documentation to answer this safely."
                ),
                sources=[],
                confidence=route.get("confidence", 0.85),
                requires_human=False,
                reason=route.get(
                    "reason",
                    "The request could not be grounded in the knowledge base.",
                ),
            )

        # -------------------------------------------------
        # 6. Answerable request
        # -------------------------------------------------

        results = self.retriever.search(
            question,
            top_k=top_k,
            min_score=0.05,
        )

        if not results:
            return self._response(
                classification="safe_failure",
                answer=(
                    "I could not find sufficient supporting evidence "
                    "in the supplied OrbitDesk documentation."
                ),
                sources=[],
                confidence=0.30,
                requires_human=False,
                reason=(
                    "No relevant knowledge-base evidence was retrieved."
                ),
            )

        # Prefer current KB documents over resolved cases.
        results = self._prioritize_sources(results)

        answer_data = self._generate_answer(
            question,
            results,
        )

        if answer_data is None:
            return self._response(
                classification="safe_failure",
                answer=(
                    "The available evidence is not sufficient to "
                    "provide a reliable answer."
                ),
                sources=self._source_list(results[:3]),
                confidence=0.35,
                requires_human=False,
                reason=(
                    "Retrieved evidence did not provide a sufficiently "
                    "grounded response."
                ),
            )

        return self._response(
            classification="answerable",
            answer=answer_data["answer"],
            sources=self._source_list(
                answer_data["sources"]
            ),
            confidence=answer_data["confidence"],
            requires_human=False,
            reason=answer_data["reason"],
            warnings=answer_data.get("warnings", []),
        )

    # =====================================================
    # Answer generation
    # =====================================================

    def _generate_answer(
        self,
        question: str,
        results: List[Dict[str, Any]],
    ):
        """
        Select a documented response based on the question.

        The logic intentionally uses explicit documented workflows
        rather than inventing product behaviour.
        """

        q = question.lower()

        # -------------------------------------------------
        # API credential creation
        # -------------------------------------------------

        if (
            "api credential" in q
            and any(
                word in q
                for word in [
                    "create",
                    "make",
                    "generate",
                ]
            )
        ):
            source = self._find_source(
                results,
                ["KB-005", "KB-002"],
            )

            if source:
                if "analyst" in q or "viewer" in q:
                    return {
                        "answer": (
                            "An Analyst or Viewer cannot create an "
                            "OrbitDesk API credential. Only an Owner "
                            "or Admin can create workspace API "
                            "credentials. An authorized Owner or Admin "
                            "can create one from Settings > Developer > "
                            "API credentials. The credential should use "
                            "the narrowest scopes required by the integration."
                        ),
                        "sources": [source],
                        "confidence": 0.96,
                        "reason": (
                            "The answer is directly supported by the "
                            "current API credential and permissions documentation."
                        ),
                    }

                return {
                    "answer": (
                        "Only an Owner or Admin can create a workspace "
                        "API credential. The authorized user can go to "
                        "Settings > Developer > API credentials, create "
                        "the credential, and choose the narrowest scopes "
                        "required by the integration."
                    ),
                    "sources": [source],
                    "confidence": 0.96,
                    "reason": (
                        "The answer is directly supported by the current "
                        "API credential documentation."
                    ),
                }

        # -------------------------------------------------
        # Lost API secret
        # -------------------------------------------------

        if (
            "api" in q
            and (
                "lost" in q
                or "forgot" in q
                or "cannot find" in q
                or "can't find" in q
            )
            and (
                "secret" in q
                or "credential" in q
            )
        ):
            source = self._find_source(
                results,
                ["KB-005"],
            )

            if source:
                return {
                    "answer": (
                        "The API credential secret is shown only once "
                        "when the credential is created and cannot be "
                        "revealed again. If the secret is lost, an Owner "
                        "or Admin should revoke the credential and create "
                        "a replacement. Do not paste the secret into chat, "
                        "logs, or source control."
                    ),
                    "sources": [source],
                    "confidence": 0.97,
                    "reason": (
                        "The response follows the current credential "
                        "recovery and security rules."
                    ),
                }

        # -------------------------------------------------
        # Timezone + missed scheduled export
        # -------------------------------------------------

        if (
            "timezone" in q
            and "export" in q
            and (
                "missed" in q
                or "not run" in q
                or "didn't run" in q
                or "did not run" in q
            )
        ):
            source = self._find_source(
                results,
                ["KB-003", "KB-004"],
            )

            if source:
                sources = self._find_sources(
                    results,
                    ["KB-003", "KB-004"],
                )

                return {
                    "answer": (
                        "If the workspace timezone was recently changed, "
                        "open the existing recurring schedule, review the "
                        "next-run time, and select Save schedule even if "
                        "nothing else changed. This removes the "
                        "`Timezone update pending` notice and applies the "
                        "new timezone to future runs. Resaving does not "
                        "automatically recreate an export that was already "
                        "missed. For the missed export, use Run now after "
                        "the schedule has been corrected."
                    ),
                    "sources": sources,
                    "confidence": 0.96,
                    "reason": (
                        "The response combines the documented timezone "
                        "workflow with scheduled-export recovery guidance."
                    ),
                }

        # -------------------------------------------------
        # destination_unverified
        # -------------------------------------------------

        if "destination_unverified" in q:
            source = self._find_source(
                results,
                ["KB-007"],
            )

            if source:
                return {
                    "answer": (
                        "The export is blocked because the destination "
                        "has not been verified. For a new external email "
                        "domain, an Owner or Admin must complete destination "
                        "verification. The verification link expires after "
                        "24 hours and can be resent from Settings > Export "
                        "destinations. After verification, use Run now to "
                        "test the export."
                    ),
                    "sources": [source],
                    "confidence": 0.97,
                    "reason": (
                        "The response directly follows the documented "
                        "`destination_unverified` workflow."
                    ),
                }

        # -------------------------------------------------
        # source_refresh_timeout
        # -------------------------------------------------

        if "source_refresh_timeout" in q:
            source = self._find_source(
                results,
                ["KB-004", "KB-006"],
            )

            if source:
                return {
                    "answer": (
                        "The export waited up to 15 minutes for the "
                        "required data-source refresh. If the refresh "
                        "takes longer, the export ends with "
                        "`source_refresh_timeout` and is not retried "
                        "automatically. Check the connection refresh "
                        "schedule and make sure it completes before the "
                        "export. After the refresh succeeds, use Run now "
                        "to run the export manually."
                    ),
                    "sources": self._find_sources(
                        results,
                        ["KB-004", "KB-006"],
                    ),
                    "confidence": 0.96,
                    "reason": (
                        "The response is grounded in the documented "
                        "refresh and export behaviour."
                    ),
                }

        # -------------------------------------------------
        # render_failed
        # -------------------------------------------------

        if "render_failed" in q:
            source = self._find_source(
                results,
                ["KB-004"],
            )

            if source:
                return {
                    "answer": (
                        "First complete the documented export checks: "
                        "confirm the schedule state and next-run time, "
                        "check Run history, confirm the dashboard exists "
                        "and the schedule owner still has access, verify "
                        "required connections, and confirm the destination "
                        "is verified and enabled. If the same dashboard "
                        "has two consecutive `render_failed` events after "
                        "those checks, escalate the issue with the schedule "
                        "ID, dashboard ID, run IDs, and timestamps. Do not "
                        "include exported customer data."
                    ),
                    "sources": [source],
                    "confidence": 0.97,
                    "reason": (
                        "The documented escalation condition for repeated "
                        "`render_failed` events applies."
                    ),
                }

        # -------------------------------------------------
        # Permission denied
        # -------------------------------------------------

        if "permission_denied" in q:
            source = self._find_source(
                results,
                ["KB-002"],
            )

            if source:
                return {
                    "answer": (
                        "First identify the user's workspace role and "
                        "the action they attempted. OrbitDesk permissions "
                        "depend on the workspace role. Do not automatically "
                        "recommend changing the user to Owner; only "
                        "recommend the role required for the specific action."
                    ),
                    "sources": [source],
                    "confidence": 0.95,
                    "reason": (
                        "The response follows the documented permission "
                        "failure guidance."
                    ),
                }

        # -------------------------------------------------
        # Audit timestamps
        # -------------------------------------------------

        if (
            "audit" in q
            and (
                "timestamp" in q
                or "time" in q
                or "timezone" in q
            )
        ):
            source = self._find_source(
                results,
                ["KB-009", "KB-003"],
            )

            if source:
                return {
                    "answer": (
                        "OrbitDesk stores audit events in UTC and displays "
                        "them using the viewer's selected locale. When "
                        "comparing an audit event with a scheduled run, "
                        "include the displayed timezone or convert both "
                        "timestamps to UTC. A timezone display difference "
                        "does not by itself mean that the event occurred "
                        "at the wrong time."
                    ),
                    "sources": self._find_sources(
                        results,
                        ["KB-009", "KB-003"],
                    ),
                    "confidence": 0.95,
                    "reason": (
                        "The response is supported by the current audit "
                        "log and timezone documentation."
                    ),
                }

        # -------------------------------------------------
        # Generic export troubleshooting
        # -------------------------------------------------

        if (
            "export" in q
            and (
                "failed" in q
                or "missed" in q
                or "not working" in q
                or "didn't run" in q
                or "did not run" in q
            )
        ):
            source = self._find_source(
                results,
                ["KB-004"],
            )

            if source:
                return {
                    "answer": (
                        "For a missed or failed export, first confirm "
                        "the schedule state and next-run time. Then check "
                        "Schedule > Run history for the latest status and "
                        "error code. Confirm that the dashboard exists, "
                        "the schedule owner still has access, required "
                        "connections are active, and the destination is "
                        "verified and enabled. After correcting the cause, "
                        "use Run now."
                    ),
                    "sources": [source],
                    "confidence": 0.91,
                    "reason": (
                        "The response follows the documented scheduled "
                        "export troubleshooting sequence."
                    ),
                }

        # -------------------------------------------------
        # Generic API credential question
        # -------------------------------------------------

        if "api credential" in q:
            source = self._find_source(
                results,
                ["KB-005", "KB-002"],
            )

            if source:
                return {
                    "answer": (
                        "OrbitDesk uses workspace API credentials for "
                        "server-to-server integrations. Only Owners and "
                        "Admins can create or revoke them. Credentials "
                        "should use the narrowest scopes required by the "
                        "integration, and the secret should never be "
                        "shared in chat or stored in source control."
                    ),
                    "sources": self._find_sources(
                        results,
                        ["KB-005", "KB-002"],
                    ),
                    "confidence": 0.92,
                    "reason": (
                        "The answer is grounded in the current API "
                        "credential documentation."
                    ),
                }

        # -------------------------------------------------
        # Generic connection question
        # -------------------------------------------------

        if (
            "connection" in q
            or "refresh" in q
            or "sync" in q
        ):
            source = self._find_source(
                results,
                ["KB-006"],
            )

            if source:
                return {
                    "answer": (
                        "OrbitDesk connections can be Active, Refreshing, "
                        "Reauthorization required, Disabled, or Error. "
                        "Only one refresh can run for a connection at a "
                        "time. If a refresh is already running, another "
                        "request returns `refresh_already_running`. "
                        "For a specific failure, check the connection "
                        "state and latest error code."
                    ),
                    "sources": [source],
                    "confidence": 0.88,
                    "reason": (
                        "The response is based on the current connection "
                        "and refresh documentation."
                    ),
                }

        # -------------------------------------------------
        # No safe deterministic answer
        # -------------------------------------------------

        return None

    # =====================================================
    # Escalation
    # =====================================================

    def _build_escalation_response(
        self,
        question: str,
        route: Dict[str, Any],
        top_k: int,
    ):
        results = self.retriever.search(
            question,
            top_k=top_k,
            min_score=0.03,
        )

        results = self._prioritize_sources(results)

        q = question.lower()

        # Secret exposure
        if any(
            word in q
            for word in [
                "exposed",
                "leaked",
                "leak",
                "compromised",
                "stolen",
                "shared",
                "posted",
            ]
        ):
            source = self._find_source(
                results,
                ["KB-005", "KB-008", "KB-010"],
            )

            sources = (
                self._find_sources(
                    results,
                    ["KB-005", "KB-008", "KB-010"],
                )
                if source
                else []
            )

            return self._response(
                classification="requires_escalation",
                answer=(
                    "Treat the credential or secret as compromised. "
                    "Do not share the secret in chat, logs, or a recording. "
                    "Revoke or rotate the affected credential and escalate "
                    "the suspected exposure according to the documented "
                    "security procedure. The escalation should include "
                    "relevant identifiers, error details and timestamps, "
                    "but must not include the secret itself."
                ),
                sources=self._source_list(sources),
                confidence=0.98,
                requires_human=True,
                reason=(
                    "The request indicates possible credential exposure, "
                    "which requires human escalation."
                ),
            )

        # Repeated render failures
        if "render_failed" in q or "twice" in q:
            source = self._find_source(
                results,
                ["KB-004", "KB-008"],
            )

            sources = (
                self._find_sources(
                    results,
                    ["KB-004", "KB-008"],
                )
                if source
                else []
            )

            return self._response(
                classification="requires_escalation",
                answer=(
                    "After completing the documented export checks, "
                    "two consecutive `render_failed` events for the "
                    "same dashboard require escalation. Include the "
                    "workspace ID, schedule ID, dashboard ID, run IDs "
                    "and timestamps, along with the troubleshooting "
                    "steps already attempted. Do not include exported "
                    "customer data."
                ),
                sources=self._source_list(sources),
                confidence=0.98,
                requires_human=True,
                reason=(
                    "The documented escalation threshold for repeated "
                    "`render_failed` events has been reached."
                ),
            )

        # Generic escalation
        return self._response(
            classification="requires_escalation",
            answer=(
                "This issue requires human review. Provide only the "
                "relevant workspace or object identifiers, error details, "
                "timestamps and troubleshooting steps already attempted. "
                "Do not provide passwords, API secrets, OAuth tokens, "
                "session cookies, payment-card numbers, or exported "
                "customer data."
            ),
            sources=self._source_list(results[:3]),
            confidence=route.get("confidence", 0.90),
            requires_human=True,
            reason=route.get(
                "reason",
                "The request meets a documented escalation condition.",
            ),
        )

    # =====================================================
    # Source helpers
    # =====================================================

    @staticmethod
    def _prioritize_sources(results):
        """
        Put current knowledge-base documents before resolved cases.
        Within each type, preserve retrieval relevance.
        """

        return sorted(
            results,
            key=lambda item: (
                0 if item.get("type") == "knowledge_base" else 1,
                -float(item.get("score", 0)),
            ),
        )

    @staticmethod
    def _find_source(results, source_ids):
        for source_id in source_ids:
            for result in results:
                if result.get("source_id") == source_id:
                    return result

        return None

    @staticmethod
    def _find_sources(results, source_ids):
        found = []

        for source_id in source_ids:
            for result in results:
                if result.get("source_id") == source_id:
                    found.append(result)
                    break

        return found

    @staticmethod
    def _source_list(results):
        sources = []

        for result in results:
            source_id = result.get("source_id")

            if not source_id:
                continue

            text = str(result.get("text", "")).strip()

            if not text:
                continue

            # Keep source passage short and useful.
            passage = text[:700]

            sources.append(
                {
                    "source_id": source_id,
                    "passage": passage,
                }
            )

        return sources

    @staticmethod
    def _response(
        classification,
        answer,
        sources,
        confidence,
        requires_human,
        reason,
        clarification_question=None,
        warnings=None,
    ):
        response = {
            "classification": classification,
            "answer": answer,
            "sources": sources,
            "confidence": max(
                0.0,
                min(1.0, float(confidence)),
            ),
            "requires_human": bool(requires_human),
            "reason": reason,
            "clarification_question": clarification_question,
            "warnings": warnings or [],
        }

        return response

def answer_question(question):
    """
    Convenience wrapper used by the assignment tests.
    """
    from src.retriever import KnowledgeRetriever
    from src.router import SupportRouter

    retriever = KnowledgeRetriever()
    router = SupportRouter()
    answerer = SupportAnswerer(retriever)

    route = router.route(question)

    return answerer.answer(
        question,
        route,
    )
if __name__ == "__main__":
    from src.retriever import KnowledgeRetriever
    from src.router import SupportRouter

    retriever = KnowledgeRetriever()
    router = SupportRouter()
    answerer = SupportAnswerer(retriever)

    tests = [
        "How can an Analyst create an API credential?",
        "My scheduled export was missed after changing timezone.",
        "What should I do if my export says destination_unverified?",
        "The export has render_failed twice.",
        "I lost my API credential secret.",
        "My API secret was exposed.",
    ]

    for question in tests:
        route = router.route(question)
        response = answerer.answer(
            question,
            route,
        )

        print("\n" + "=" * 70)
        print("QUESTION:", question)
        print("ROUTE:", route)
        print("RESPONSE:", response)