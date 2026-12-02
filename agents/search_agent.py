import requests

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
DEFAULT_HEADERS = {
    "User-Agent": "AI-Research-Assistant/1.0 (mailto:research-assistant@example.local)"
}


def search_agent(state):
    question = str(state.get("question", "")).strip()
    if not question:
        return {
            "search_results": [],
            "errors": ["Academic search skipped: research question was empty."]
        }

    params = {
        "search": question,
        "per-page": 5,
        "select": "id,doi,title,publication_year,authorships,cited_by_count"
    }

    try:
        response = requests.get(
            OPENALEX_WORKS_URL,
            params=params,
            headers=DEFAULT_HEADERS,
            timeout=20
        )
        response.raise_for_status()

        payload = response.json() or {}
        results = payload.get("results") or []

        search_results = []
        for paper in results:
            if not isinstance(paper, dict):
                continue

            authors = []
            for authorship in paper.get("authorships") or []:
                if isinstance(authorship, dict):
                    author_info = authorship.get("author") or {}
                    display_name = author_info.get("display_name")
                    if display_name:
                        authors.append(display_name)

            search_results.append({
                "title": paper.get("title") or "Unknown title",
                "year": paper.get("publication_year"),
                "doi": paper.get("doi"),
                "authors": authors,
                "citations": paper.get("cited_by_count") if paper.get("cited_by_count") is not None else 0
            })

        return {
            "search_results": search_results
        }

    except requests.RequestException as error:
        return {
            "search_results": [],
            "errors": [f"Academic search failed: {error}"]
        }
    except ValueError as error:
        return {
            "search_results": [],
            "errors": [f"Academic search response parsing failed: {error}"]
        }