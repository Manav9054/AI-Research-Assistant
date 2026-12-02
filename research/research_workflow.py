
from langgraph.graph import StateGraph, START, END

from research.state import ResearchState

from agents.coordinator_agent import coordinator_agent
from agents.search_agent import search_agent
from agents.analysis_agent import analysis_agent
from agents.comparison_agent import comparison_agent
from agents.verification_agent import verification_agent
from agents.report_agent import report_agent


def build_research_workflow():

    workflow = StateGraph(ResearchState)

    # Register all six research agents
    workflow.add_node("coordinator", coordinator_agent)
    workflow.add_node("search", search_agent)
    workflow.add_node("analysis", analysis_agent)
    workflow.add_node("comparison", comparison_agent)
    workflow.add_node("verification", verification_agent)
    workflow.add_node("report", report_agent)

    # Connect agents in sequence
    workflow.add_edge(START, "coordinator")
    workflow.add_edge("coordinator", "search")
    workflow.add_edge("search", "analysis")
    workflow.add_edge("analysis", "comparison")
    workflow.add_edge("comparison", "verification")
    workflow.add_edge("verification", "report")
    workflow.add_edge("report", END)

    # Compile the complete workflow
    return workflow.compile()


research_app = build_research_workflow()
