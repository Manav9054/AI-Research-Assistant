from datetime import datetime
from pathlib import Path
import gradio as gr

from rag.document_loader import load_pdf
from rag.text_splitter import split_text
from rag.embeddings import generate_embeddings
from rag.vector_store import store_embeddings
from rag.retriever import retrieve_relevant_chunks

from research.research_workflow import research_app

PROJECT_ROOT = Path(__file__).resolve().parent
REPORTS_DIR = PROJECT_ROOT / "reports"


def _save_report_markdown(final_report, question):
    if not final_report or not final_report.strip():
        return None

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in question[:35]).strip("_") or "report"
    report_path = REPORTS_DIR / f"{timestamp}_{slug}.md"
    report_path.write_text(final_report, encoding="utf-8")
    return report_path


def research_assistant(question, pdf_files):
    try:
        if not question or not str(question).strip():
            return "Please enter a research question."

        clean_question = str(question).strip()

        if not pdf_files:
            return "Please upload at least one research paper."

        file_list = pdf_files if isinstance(pdf_files, (list, tuple)) else [pdf_files]
        all_chunks = []

        # Step 1: Extract and split uploaded PDFs
        for file_path in file_list:
            extracted_pages = load_pdf(file_path)
            if extracted_pages:
                chunks = split_text(extracted_pages)
                all_chunks.extend(chunks)

        if not all_chunks:
            return "No readable text was extracted from the uploaded PDFs."

        # Step 2: Generate embeddings
        chunk_texts = [chunk.get("text", "") for chunk in all_chunks]
        embeddings = generate_embeddings(chunk_texts)

        # Step 3: Store embeddings in ChromaDB
        store_message = store_embeddings(all_chunks, embeddings)

        # Step 4: Retrieve relevant research evidence
        # Search only the papers uploaded for this question, not earlier uploads
        current_sources = [chunk.get("source") for chunk in all_chunks]
        retrieved_chunks = retrieve_relevant_chunks(
            clean_question,
            sources=current_sources
        )

        # Step 5: Prepare shared agent state
        initial_state = {
            "question": clean_question,
            "retrieved_chunks": retrieved_chunks
        }

        # Step 6: Execute all six research agents
        result = research_app.invoke(initial_state) or {}

        # Step 7: Collect final research report
        final_report = result.get(
            "final_report",
            "The research workflow did not produce a report."
        )

        saved_report_path = _save_report_markdown(final_report, clean_question)

        print("\n========== AGENT DIAGNOSTICS ==========")

        print("\nORIGINAL RETRIEVED EVIDENCE:")
        for index, chunk in enumerate(result.get("retrieved_chunks") or [], start=1):
            print(f"\nEvidence {index}:")
            print("Source:", chunk.get("source", "Unknown source"))
            print("Page:", chunk.get("page_number", "Unknown page"))
            print("Text:", chunk.get("text", ""))

        print("\nRESEARCH PLAN:")
        print(result.get("research_plan", ""))

        print("\nACADEMIC SEARCH RESULTS:")
        print(result.get("search_results", []))

        print("\nPAPER ANALYSIS:")
        print(result.get("paper_analysis", ""))

        print("\nCOMPARISON:")
        print(result.get("comparison", ""))

        print("\nVERIFICATION:")
        print(result.get("verification", ""))

        if result.get("errors"):
            print("\nWORKFLOW ERRORS:")
            for err in result["errors"]:
                print("-", err)

        print("\nFINAL REPORT:")
        print(final_report)

        print("\n========== END DIAGNOSTICS ==========")

        embedding_count = len(embeddings) if hasattr(embeddings, "__len__") else 0

        summary = [
            "## Research Summary",
            "",
            f"- **Uploaded papers:** {len(file_list)}",
            f"- **Text chunks created:** {len(all_chunks)}",
            f"- **Embeddings generated:** {embedding_count}",
            f"- **Evidence passages retrieved:** {len(retrieved_chunks)}",
            f"- **Database:** {store_message}"
        ]
        if saved_report_path is not None:
            summary.append(f"- **Saved report:** `{saved_report_path.name}`")

        return "\n".join(summary) + "\n\n---\n\n" + final_report

    except Exception as error:
        return (
            "An error occurred during the research process.\n\n"
            f"Error details: {str(error)}"
        )


# Gradio application interface
with gr.Blocks(title="AI Research Assistant") as app:
    gr.Markdown("# 🔬 AI Research Assistant")
    gr.Markdown("### RAG-Enhanced Multi-Agent Research System")
    gr.Markdown(
        "Upload academic research papers and enter a research "
        "question to generate an evidence-based research report."
    )

    question_input = gr.Textbox(
        label="Research Question",
        placeholder="How does deep learning help detect brain tumours?",
        lines=3
    )

    pdf_upload = gr.File(
        label="Upload Research Papers (PDF)",
        file_count="multiple",
        file_types=[".pdf"],
        type="filepath"
    )

    submit_button = gr.Button(
        "Start Research",
        variant="primary"
    )

    gr.Markdown("### AI Research Report")
    output = gr.Markdown(
        "Your report will appear here.",
        line_breaks=True
    )

    submit_button.click(
        fn=research_assistant,
        inputs=[question_input, pdf_upload],
        outputs=output
    )


if __name__ == "__main__":
    app.launch()
