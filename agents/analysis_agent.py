from utils.llm_config import generate_response


def analysis_agent(state):
    question = str(state.get("question", "")).strip()
    retrieved_chunks = state.get("retrieved_chunks") or []

    non_empty_chunks = [
        chunk for chunk in retrieved_chunks
        if isinstance(chunk, dict) and str(chunk.get("text", "")).strip()
    ]

    if not non_empty_chunks:
        return {
            "paper_analysis": (
                "NO_VERIFIABLE_EVIDENCE\n"
                "No supporting passages were retrieved. "
                "Research findings cannot be established."
            )
        }

    evidence_blocks = []
    for index, chunk in enumerate(non_empty_chunks, start=1):
        evidence_blocks.append(
            f"EVIDENCE ID: E{index}\n"
            f"SOURCE: {chunk.get('source', 'Unknown source')}\n"
            f"PAGE: {chunk.get('page_number', 'Unknown page')}\n"
            f"TEXT:\n{str(chunk.get('text', '')).strip()}"
        )

    evidence = "\n\n".join(evidence_blocks)

    system_message = """You are a strict academic research analyst.
Use ONLY the supplied evidence passages.

CRITICAL RULES:
1. Never use outside knowledge to fill gaps.
2. Never invent authors, datasets, experiments, numerical results, or limitations.
3. Distinguish the uploaded paper's own findings from cited studies (use PRIOR_WORK for cited studies, ORIGINAL_RESULT for the paper's own results, BACKGROUND for general context).
4. Every finding MUST copy an exact quote from its referenced EVIDENCE_ID passage without changing words.
5. The opening delimiter MUST be literally [[FINDING]] (never [[1. ...]]).
6. The closing delimiter MUST be literally [[END_FINDING]].

Use this exact structure for each finding:

[[FINDING]]
CLAIM: Short factual statement grounded in the quote.
TYPE: ORIGINAL_RESULT
EVIDENCE_ID: E1
QUOTE: Exact substring copied from EVIDENCE_ID passage.
[[END_FINDING]]

After all finding blocks, include these exact section headers:

RESEARCH_METHODS:
Only methods explicitly stated in the evidence, or "Not established by retrieved evidence".

DEEP_LEARNING_TECHNIQUES:
Only techniques explicitly stated in the evidence, or "Not established by retrieved evidence".

REPORTED_PERFORMANCE:
Only numerical metrics and context explicitly stated in the evidence, or "Not established by retrieved evidence".

LIMITATIONS:
Only limitations explicitly stated in the evidence, or "Not established by retrieved evidence".

EVIDENCE_GAPS:
Briefly state what the supplied passages do not establish."""

    prompt = (
        f"RESEARCH QUESTION:\n{question}\n\n"
        f"RETRIEVED EVIDENCE PASSAGES:\n{evidence}\n\n"
        "Extract grounded findings using [[FINDING]] and [[END_FINDING]] tags exactly as specified."
    )

    try:
        paper_analysis = generate_response(prompt, system_message, temperature=0.1)
        if not paper_analysis or not paper_analysis.strip():
            paper_analysis = (
                "NO_VERIFIABLE_EVIDENCE\n"
                "The analysis model returned an empty response."
            )
    except Exception as error:
        paper_analysis = (
            "NO_VERIFIABLE_EVIDENCE\n"
            f"Analysis generation failed: {error}"
        )

    return {
        "paper_analysis": paper_analysis
    }