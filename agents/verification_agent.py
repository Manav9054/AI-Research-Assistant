import re
import unicodedata

VALID_FINDING_TYPES = {"ORIGINAL_RESULT", "PRIOR_WORK", "BACKGROUND"}

TYPE_ALIASES = {
    "ORIGINAL": "ORIGINAL_RESULT",
    "RESULT": "ORIGINAL_RESULT",
    "RESULTS": "ORIGINAL_RESULT",
    "ORIGINAL_RESULTS": "ORIGINAL_RESULT",
    "PROPOSED": "ORIGINAL_RESULT",
    "ACCURACY": "ORIGINAL_RESULT",
    "METRIC": "ORIGINAL_RESULT",
    "METRICS": "ORIGINAL_RESULT",
    "PERFORMANCE": "ORIGINAL_RESULT",
    "PRIOR": "PRIOR_WORK",
    "PRIOR_WORKS": "PRIOR_WORK",
    "CITATION": "PRIOR_WORK",
    "CITED": "PRIOR_WORK",
    "CITED_WORK": "PRIOR_WORK",
    "RELATED": "PRIOR_WORK",
    "RELATED_WORK": "PRIOR_WORK",
    "INTRO": "BACKGROUND",
    "INTRODUCTION": "BACKGROUND",
    "OVERVIEW": "BACKGROUND",
    "GENERAL": "BACKGROUND",
}


def normalise_text(text):
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = text.lower()

    # Standardise common quotation marks and dashes/hyphens across line breaks
    text = text.translate(str.maketrans({
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "–": "-",
        "—": "-",
        "\u00ad": ""
    }))

    # Collapse hyphenated line breaks where appropriate and standardise whitespace
    text = re.sub(r"-\s+", "-", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_field(finding, field_name):
    known_labels = r"(?:CLAIM|TYPE|EVIDENCE_ID|QUOTE)"
    pattern = (
        rf"^\s*{re.escape(field_name)}\s*:\s*"
        rf"(.*?)"
        rf"(?=^\s*{known_labels}\s*:|\Z)"
    )

    match = re.search(
        pattern,
        finding,
        flags=re.MULTILINE | re.DOTALL | re.IGNORECASE
    )

    if not match:
        return ""

    return match.group(1).strip().strip('"').strip("“”")


def _extract_unlabeled_claim(finding):
    for raw_line in (finding or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^(?:CLAIM|TYPE|EVIDENCE_ID|QUOTE)\s*:", line, flags=re.IGNORECASE):
            continue
        return line.strip('"').strip("“”")
    return ""


def _normalize_finding_type(raw_type):
    cleaned = re.sub(r"[^A-Z0-9_]+", "_", (raw_type or "").strip().upper()).strip("_")
    if not cleaned:
        return ""
    if cleaned in VALID_FINDING_TYPES:
        return cleaned
    return TYPE_ALIASES.get(cleaned, "")


def verification_agent(state):
    analysis = state.get("paper_analysis", "")
    retrieved_chunks = state.get("retrieved_chunks") or []

    evidence_lookup = {}
    evidence_excerpts = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        evidence_id = f"E{index}"
        evidence_lookup[evidence_id] = chunk
        evidence_excerpts.append({
            "evidence_id": evidence_id,
            "source": chunk.get("source", "Unknown source"),
            "page": chunk.get("page_number", "Unknown page"),
            "text": chunk.get("text", "")
        })

    # Match [[FINDING]] ... [[END_FINDING]], also tolerating numbered opening tags like [[1. ...]]
    findings = re.findall(
        r"\[\[(?:FINDING(?:\s+\d+)?|\d+\.[^\]]*)\]\](.*?)\[\[END_FINDING\]\]",
        analysis or "",
        flags=re.DOTALL | re.IGNORECASE
    )

    verified = []
    rejected = []

    for number, finding in enumerate(findings, start=1):
        claim = extract_field(finding, "CLAIM") or _extract_unlabeled_claim(finding)
        raw_finding_type = extract_field(finding, "TYPE")
        finding_type = _normalize_finding_type(raw_finding_type)
        evidence_id = extract_field(finding, "EVIDENCE_ID").upper()
        quote = extract_field(finding, "QUOTE")

        if not all([claim, raw_finding_type, evidence_id, quote]):
            rejected.append(
                f"Finding {number}: Required fields were missing or malformed."
            )
            continue

        if not finding_type:
            rejected.append(
                f"Finding {number}: Invalid finding type '{raw_finding_type.strip().upper()}'."
            )
            continue

        chunk = evidence_lookup.get(evidence_id)
        if chunk is None:
            rejected.append(
                f"Finding {number}: Evidence ID {evidence_id} does not exist."
            )
            continue

        original_text = chunk.get("text", "")
        normalised_quote = normalise_text(quote)
        normalised_original = normalise_text(original_text)

        if len(normalised_quote) < 20:
            rejected.append(
                f"Finding {number}: Quotation is too short."
            )
            continue

        if normalised_quote not in normalised_original:
            rejected.append(
                f"Finding {number}: Quotation does not match its original passage."
            )
            continue

        verified.append({
            "claim": claim,
            "type": finding_type,
            "source": chunk.get("source", "Unknown source"),
            "page": chunk.get("page_number", "Unknown page"),
            "evidence_id": evidence_id,
            "quote": quote
        })

    lines = [
        "EVIDENCE VERIFICATION REPORT",
        "",
        "IMPORTANT VERIFICATION LIMITATION:",
        "A finding is quotation-matched only when its supplied quotation "
        "occurs in the corresponding original retrieved passage.",
        "This mechanical check does not independently establish whether "
        "the claim correctly interprets the quotation.",
        "",
        "1. QUOTATION-MATCHED FINDINGS"
    ]

    if verified:
        for index, item in enumerate(verified, start=1):
            lines.append(
                f"\nFinding {index}\n"
                f"Status: QUOTATION MATCHED\n"
                f"Claim: {item['claim']}\n"
                f"Type: {item['type']}\n"
                f"Evidence ID: {item['evidence_id']}\n"
                f"Source: {item['source']}\n"
                f"Page: {item['page']}\n"
                f"Original quotation: \"{item['quote']}\""
            )
    else:
        lines.append("No findings passed the quotation-matching checks.")

    lines.extend([
        "",
        "2. REJECTED FINDINGS"
    ])

    if rejected:
        lines.extend(f"- {item}" for item in rejected)
    else:
        lines.append("- No findings were rejected.")

    lines.extend([
        "",
        "3. VERIFICATION SUMMARY",
        f"Quotation-matched findings: {len(verified)}",
        f"Rejected findings: {len(rejected)}",
        "",
        "4. EVIDENCE LIMITATIONS",
        "- Retrieved passages are not automatically verified findings.",
        "- Quotation matching does not establish semantic correctness.",
        "- Retrieved passages may not represent the entire paper.",
        "- Findings about cited prior studies must not be attributed "
        "to the uploaded paper's own experiments.",
        "- OpenAlex metadata was not used as evidence of research findings.",
        "- Human review is still required for high-stakes academic claims."
    ])

    return {
        "verification": "\n".join(lines),
        "verified_findings": verified,
        "rejected_findings": rejected,
        "evidence_excerpts": evidence_excerpts
    }