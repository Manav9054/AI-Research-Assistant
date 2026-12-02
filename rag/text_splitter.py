import re


def _split_oversized_text(text, max_len):
    if len(text) <= max_len:
        return [text]

    parts = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_len, n)
        if end < n:
            split_at = text.rfind(" ", start, end)
            if split_at > start + (max_len // 2):
                end = split_at
        piece = text[start:end].strip()
        if piece:
            parts.append(piece)
        start = end
    return parts


def _split_into_sentences(text):
    # Protect common abbreviations and decimal numbers so periods inside them do not split
    protected = re.sub(r"(?<=\d)\.(?=\d)", "<DOT>", text)
    protected = re.sub(
        r"\b(?:e\.g|i\.e|et al|fig|figs|eq|eqs|dr|prof|mr|mrs|ms|vs|approx|no)\.",
        lambda m: m.group(0).replace(".", "<DOT>"),
        protected,
        flags=re.IGNORECASE,
    )
    raw_sentences = re.split(r"(?<=[.!?])\s+", protected)
    return [s.replace("<DOT>", ".").strip() for s in raw_sentences if s.strip()]


def split_text(pages, chunk_size=1000, overlap=200):
    if not pages:
        return []

    chunk_size = max(100, int(chunk_size))
    overlap = max(0, min(int(overlap), chunk_size // 2))

    sentences = []
    for page in pages:
        if not isinstance(page, dict):
            continue
        text = str(page.get("text", "")).strip()
        if not text:
            continue

        normalized = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
        for sent in _split_into_sentences(normalized):
            for piece in _split_oversized_text(sent, chunk_size):
                sentences.append({
                    "text": piece,
                    "page_number": page.get("page_number", "Unknown page"),
                    "source": page.get("source", "Unknown source"),
                })

    if not sentences:
        return []

    chunks = []
    current_chunk = []
    current_length = 0

    for item in sentences:
        sent_text = item["text"]
        added_len = len(sent_text) + (1 if current_chunk else 0)

        if current_chunk and (current_length + added_len > chunk_size):
            chunks.append({
                "text": " ".join(x["text"] for x in current_chunk),
                "source": current_chunk[0]["source"],
                "page_number": current_chunk[0]["page_number"],
            })

            overlap_sentences = []
            overlap_length = 0
            for prev in reversed(current_chunk):
                prev_len = len(prev["text"]) + (1 if overlap_sentences else 0)
                if overlap_sentences and (overlap_length + prev_len > overlap):
                    break
                if not overlap_sentences and len(prev["text"]) > overlap:
                    break
                overlap_sentences.insert(0, prev)
                overlap_length += prev_len

            current_chunk = overlap_sentences
            current_length = overlap_length
            added_len = len(sent_text) + (1 if current_chunk else 0)

        current_chunk.append(item)
        current_length += added_len

    if current_chunk:
        chunks.append({
            "text": " ".join(x["text"] for x in current_chunk),
            "source": current_chunk[0]["source"],
            "page_number": current_chunk[0]["page_number"],
        })

    return chunks