def coordinator_agent(state):
    question = str(state.get("question", "")).strip()

    if not question:
        return {
            "research_plan": "No research plan could be created because the research question is empty."
        }

    research_plan = f"""
RESEARCH PLAN

Research question:
{question}

Objectives:
1. Identify relevant information in the uploaded academic papers.
2. Extract research methods, modeling/analytical techniques and reported findings.
3. Identify numerical results and the context in which they were reported.
4. Distinguish the uploaded paper's own findings from studies cited within it.
5. Identify limitations and gaps explicitly mentioned in the available evidence.
6. Check whether the extracted findings can be traced to the original passages.
7. Produce a research report that clearly identifies evidence and limitations.

Agent responsibilities:
- Research Search Agent: retrieve academic publication metadata.
- Paper Analysis Agent: analyse evidence from uploaded papers.
- Comparison Agent: identify what can and cannot be compared using available information.
- Verification Agent: check findings against original retrieved passages.
- Report Writing Agent: prepare the final evidence-based report.

Research constraints:
- Uploaded paper passages are the primary evidence.
- Academic search metadata is not proof of research findings.
- Do not invent methods, datasets, experiments, results or limitations.
- Clearly identify insufficient or unavailable evidence.
- Do not claim comprehensive literature coverage.
"""

    return {
        "research_plan": research_plan.strip()
    }