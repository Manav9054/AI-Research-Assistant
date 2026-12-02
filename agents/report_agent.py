def report_agent(state):
    question = str(state.get("question") or "Not provided").strip() or "Not provided"
    research_plan = str(state.get("research_plan") or "").strip()
    comparison = str(state.get("comparison") or "").strip()

    verified_findings = [
        item for item in (state.get("verified_findings") or [])
        if isinstance(item, dict)
    ]
    rejected_findings = list(state.get("rejected_findings") or [])
    evidence_excerpts = [
        item for item in (state.get("evidence_excerpts") or [])
        if isinstance(item, dict)
    ]
    retrieved_chunks = [
        chunk for chunk in (state.get("retrieved_chunks") or [])
        if isinstance(chunk, dict)
    ]

    uploaded_sources = sorted({
        chunk.get("source", "Unknown source")
        for chunk in retrieved_chunks
    })

    verified_sources = sorted({
        item.get("source", "Unknown source")
        for item in verified_findings
    })

    report_parts = [
        "# AI Research Assistant - Research Report",
        "",
        "## 1. Research Question",
        question,
        "",
        "## 2. Research Objectives",
        research_plan or "No research plan was available.",
        "",
        "## 3. Available Research Sources"
    ]

    if uploaded_sources:
        report_parts.extend(f"- {source}" for source in uploaded_sources)
    else:
        report_parts.append("No uploaded-paper evidence was retrieved.")

    report_parts.extend([
        "",
        "## 4. Evidence-Based Research Findings",
        ""
    ])

    if verified_findings:
        report_parts.append(
            "The following findings passed exact quotation-matching "
            "checks against their corresponding retrieved passages."
        )
        for index, item in enumerate(verified_findings, start=1):
            report_parts.extend([
                "",
                f"### Finding {index}",
                f"**Claim:** {item.get('claim', 'Not provided')}",
                f"**Finding type:** {item.get('type', 'Not provided')}",
                f"**Evidence ID:** {item.get('evidence_id', 'Unknown')}",
                f"**Source:** {item.get('source', 'Unknown source')}",
                f"**Page:** {item.get('page', 'Unknown page')}",
                f"**Original quotation:** \"{item.get('quote', '')}\""
            ])
    else:
        report_parts.append(
            "No model-generated findings passed quotation matching. "
            "The original retrieved passages are provided separately "
            "in Section 5 and must not be treated as verified claims."
        )

    report_parts.extend([
        "",
        "## 5. Original Retrieved Evidence Excerpts",
        "",
        "These passages were retrieved directly from uploaded papers. "
        "They are provided for review and have not automatically been "
        "classified as verified research findings."
    ])

    if evidence_excerpts:
        for item in evidence_excerpts:
            report_parts.extend([
                "",
                f"### {item.get('evidence_id', 'Evidence')}",
                f"**Source:** {item.get('source', 'Unknown source')}",
                f"**Page:** {item.get('page', 'Unknown page')}",
                "",
                str(item.get("text", ""))
            ])
    else:
        report_parts.append("No original evidence excerpts were available.")

    report_parts.extend([
        "",
        "## 6. Comparison of Available Research",
        "",
        comparison or "No comparison information was available."
    ])

    report_parts.extend([
        "",
        "## 7. Evidence Verification",
        "",
        f"Quotation-matched findings: {len(verified_findings)}",
        f"Rejected findings: {len(rejected_findings)}",
        "",
        "Quotation matching establishes that a quotation occurs in "
        "the corresponding retrieved passage. It does not independently "
        "prove that the associated claim is scientifically correct."
    ])

    if rejected_findings:
        report_parts.extend(["", "**Rejected findings:**"])
        report_parts.extend(f"- {item}" for item in rejected_findings)
    else:
        report_parts.extend(["", "No findings were rejected by the verification checks."])

    report_parts.extend([
        "",
        "## 8. Limitations and Research Gaps",
        "",
        "- Only retrieved passages from uploaded documents were used "
        "as primary research evidence.",
        "- Retrieved passages may not cover every section of the "
        "uploaded papers.",
        "- Academic search metadata does not establish research findings.",
        "- Exact quotation matching does not independently establish "
        "semantic or scientific correctness.",
        "- Additional full-text papers are required for a comprehensive "
        "multi-paper findings comparison.",
        "- Human review of the original publications remains necessary."
    ])

    report_parts.extend([
        "",
        "## 9. Conclusion",
        ""
    ])

    if verified_findings:
        report_parts.append(
            f"{len(verified_findings)} finding(s) passed quotation "
            "matching. Their interpretation should still be checked "
            "against the original publications."
        )
    else:
        report_parts.append(
            "No model-generated findings passed quotation matching. "
            "The retrieved evidence excerpts provide material for "
            "further research review, but no definitive findings are "
            "claimed by this report."
        )

    report_parts.extend([
        "",
        "## 10. References",
        "",
        "**Sources supporting quotation-matched findings:**"
    ])

    if verified_sources:
        report_parts.extend(f"- {source}" for source in verified_sources)
    else:
        report_parts.append("No sources supported quotation-matched findings.")

    report_parts.extend([
        "",
        "**Other consulted uploaded sources:**"
    ])

    other_sources = [
        source for source in uploaded_sources
        if source not in verified_sources
    ]

    if other_sources:
        report_parts.extend(f"- {source}" for source in other_sources)
    else:
        report_parts.append("No additional uploaded sources.")

    report_parts.extend([
        "",
        "---",
        "Report generated using the local AI Research Assistant.",
        "This report supports research review and should not be "
        "treated as a substitute for checking the original papers."
    ])

    return {
        "final_report": "\n".join(report_parts)
    }