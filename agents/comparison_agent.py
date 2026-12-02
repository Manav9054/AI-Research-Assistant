def comparison_agent(state):
    search_results = state.get("search_results") or []
    retrieved_chunks = state.get("retrieved_chunks") or []

    uploaded_sources = sorted({
        chunk.get("source", "Unknown source")
        for chunk in retrieved_chunks
        if isinstance(chunk, dict)
    })

    lines = [
        "RESEARCH COMPARISON",
        "",
        "1. AVAILABLE UPLOADED RESEARCH"
    ]

    if uploaded_sources:
        for source in uploaded_sources:
            lines.append(f"- {source}")
    else:
        lines.append("- No uploaded-paper evidence was retrieved.")

    lines.extend([
        "",
        "2. ACADEMIC SEARCH RESULTS",
        "The following information is publication metadata from OpenAlex. "
        "It does not establish the methods or findings of these papers."
    ])

    valid_papers = [paper for paper in search_results if isinstance(paper, dict)]
    if valid_papers:
        for index, paper in enumerate(valid_papers, start=1):
            title = paper.get("title") or "Unknown title"
            authors = paper.get("authors") or []
            year = paper.get("year") or "Unknown year"
            doi = paper.get("doi") or "Not available"
            citations = paper.get("citations", 0)

            lines.append(
                f"\nPaper {index}: {title}\n"
                f"Authors: {', '.join(authors) if authors else 'Not available'}\n"
                f"Year: {year}\n"
                f"Citation count: {citations}\n"
                f"DOI: {doi}"
            )
    else:
        lines.append("- No academic search metadata was retrieved.")

    lines.extend([
        "",
        "3. SIMILARITIES IN RESEARCH FINDINGS",
        "Not established. Search metadata alone cannot establish similarities.",
        "",
        "4. DIFFERENCES IN RESEARCH FINDINGS",
        "Not established. Full-text evidence for the searched papers "
        "was not supplied to this comparison agent.",
        "",
        "5. COMPARISON LIMITATIONS",
        "- Publication titles and citation counts are metadata, not findings.",
        "- The contents of papers not uploaded cannot be assumed.",
        "- A genuine comparison requires evidence from the full text "
        "of each paper.",
        "",
        "6. RESEARCH GAPS",
        "Upload additional full-text papers to enable an evidence-based "
        "comparison of methods, datasets and reported findings."
    ])

    return {
        "comparison": "\n".join(lines)
    }