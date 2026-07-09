import os
import re
from datetime import datetime, timedelta
from typing import TypedDict, Annotated, Sequence, Optional, Dict, Any, List

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from backend.config import GROQ_API_KEY, GROQ_MODEL
from backend.tools import (
    search_hcp_tool,
    get_drug_info_tool,
    log_interaction_tool,
    edit_interaction_tool,
    schedule_followup_tool
)
from backend.database import SessionLocal
from backend.models import HCP


# ─── State ────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    hcp_id: Optional[int]
    extracted_data: Optional[Dict[str, Any]]
    tool_called: Optional[str]
    updated_form: Optional[bool]


# ─── Tools list ───────────────────────────────────────────────────────────────

tools_list = [
    search_hcp_tool,
    get_drug_info_tool,
    log_interaction_tool,
    edit_interaction_tool,
    schedule_followup_tool,
]

tool_node = ToolNode(tools_list)

# ─── System prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = (
    "You are a premium AI Assistant embedded in a Life Sciences CRM platform. "
    "Your role is to help pharmaceutical sales representatives manage interactions with Healthcare Professionals (HCPs).\n\n"
    "Available tools:\n"
    "1. search_hcp_tool       – Find an HCP's database ID, specialty, clinic, and contact info.\n"
    "2. get_drug_info_tool    – Retrieve prescribing guidelines for CardioShield, NeuroMax, GlycoBlock, or OncoVane.\n"
    "3. log_interaction_tool  – Log a new HCP interaction (meeting type, summary, products, follow-up).\n"
    "4. edit_interaction_tool – Correct or update an existing logged interaction.\n"
    "5. schedule_followup_tool – Create a standalone follow-up reminder for an HCP.\n\n"
    "Rules:\n"
    "- Today's date is 2026-07-09.\n"
    "- If the rep gives conversational field notes, extract: HCP ID, interaction type, summary, products discussed, "
    "and any follow-up date/notes – then call log_interaction_tool.\n"
    "- If you don't know an HCP's ID, call search_hcp_tool first.\n"
    "- After every successful tool call, confirm what was done in clear, professional language.\n"
)


# ─── Local fallback (no Groq key) ─────────────────────────────────────────────

def _extract_entities(text: str, hcp_id: Optional[int]) -> Dict[str, Any]:
    """Simple regex entity extractor used when Groq API is unavailable."""
    today = datetime(2026, 7, 9)
    data: Dict[str, Any] = {
        "hcp_id": hcp_id,
        "interaction_type": "In-person",
        "products_discussed": [],
        "summary": text,
        "follow_up_required": False,
        "follow_up_date": None,
        "follow_up_notes": None,
    }

    # Products
    for prod in ["CardioShield", "NeuroMax", "GlycoBlock", "OncoVane"]:
        if re.search(r'\b' + re.escape(prod) + r'\b', text, re.IGNORECASE):
            data["products_discussed"].append(prod)

    # Interaction type
    type_map = {
        "In-person":  r'\b(in-person|in person|visit|face.to.face)\b',
        "Video Call":  r'\b(video|zoom|teams|virtual meeting)\b',
        "Phone Call":  r'\b(phone|call|phoned|rang)\b',
        "Email":       r'\b(email|emailed|sent mail|e-mail)\b',
    }
    for t, pattern in type_map.items():
        if re.search(pattern, text, re.IGNORECASE):
            data["interaction_type"] = t
            break

    # Follow-up
    if re.search(r'\b(follow-up|followup|follow up|remind|schedule)\b', text, re.IGNORECASE):
        data["follow_up_required"] = True
        if re.search(r'\btomorrow\b', text, re.IGNORECASE):
            data["follow_up_date"] = (today + timedelta(days=1)).strftime("%Y-%m-%d")
        elif re.search(r'\bnext week\b', text, re.IGNORECASE):
            data["follow_up_date"] = (today + timedelta(days=7)).strftime("%Y-%m-%d")
        elif re.search(r'\bin (\d+) day', text, re.IGNORECASE):
            m = re.search(r'\bin (\d+) day', text, re.IGNORECASE)
            data["follow_up_date"] = (today + timedelta(days=int(m.group(1)))).strftime("%Y-%m-%d")
        else:
            m = re.search(r'(\d{4}-\d{2}-\d{2})', text)
            data["follow_up_date"] = m.group(1) if m else (today + timedelta(days=3)).strftime("%Y-%m-%d")

        m_notes = re.search(r'\bto\s+(.+?)(?:\.|$)', text, re.IGNORECASE)
        data["follow_up_notes"] = m_notes.group(1).strip() if m_notes else "Follow up with HCP"

    return data


def _run_fallback(state: AgentState) -> Dict[str, Any]:
    """Rule-based agent that invokes the real SQL tools without an LLM."""
    text = state["messages"][-1].content
    hcp_id = state.get("hcp_id")

    # --- search ---
    if re.search(r'\b(search|find|lookup)\b', text, re.IGNORECASE):
        query = re.sub(r'\b(search|find|lookup)\b\s*', '', text, flags=re.IGNORECASE).strip()
        result = search_hcp_tool.invoke({"name_query": query})
        return {
            "messages": [AIMessage(content=f"Search results:\n\n{result}")],
            "tool_called": "search_hcp_tool",
            "updated_form": False,
        }

    # --- drug info ---
    m = re.search(r'\b(info|details|prescribing|about)\b.*(CardioShield|NeuroMax|GlycoBlock|OncoVane)',
                  text, re.IGNORECASE)
    if m:
        result = get_drug_info_tool.invoke({"product_name": m.group(2)})
        return {
            "messages": [AIMessage(content=f"Drug Information:\n\n{result}")],
            "tool_called": "get_drug_info_tool",
            "updated_form": False,
        }

    # --- edit ---
    m = re.search(r'\b(edit|update|change)\b.*?interaction\s+(\d+)', text, re.IGNORECASE)
    if m:
        int_id = int(m.group(2))
        extracted = _extract_entities(text, hcp_id)
        result = edit_interaction_tool.invoke({
            "interaction_id": int_id,
            "summary": extracted["summary"],
            "products_discussed": extracted["products_discussed"],
            "follow_up_required": extracted["follow_up_required"],
            "follow_up_date": extracted["follow_up_date"],
            "follow_up_notes": extracted["follow_up_notes"],
        })
        return {
            "messages": [AIMessage(content=f"Interaction updated. {result}")],
            "tool_called": "edit_interaction_tool",
            "updated_form": True,
            "extracted_data": extracted,
        }

    # --- schedule standalone ---
    if re.search(r'\b(schedule|remind|task|reminder)\b', text, re.IGNORECASE) and not re.search(r'\b(met|meeting|discussed|had a|visit|call|interaction|summary|logged)\b', text, re.IGNORECASE):
        extracted = _extract_entities(text, hcp_id)
        if hcp_id and extracted["follow_up_date"] and extracted["follow_up_notes"]:
            result = schedule_followup_tool.invoke({
                "hcp_id": hcp_id,
                "task_description": extracted["follow_up_notes"],
                "due_date": extracted["follow_up_date"],
            })
            return {
                "messages": [AIMessage(content=f"Standalone follow-up scheduled. {result}")],
                "tool_called": "schedule_followup_tool",
                "updated_form": True,
                "extracted_data": extracted,
            }

    # --- resolve HCP name if not passed ---
    if not hcp_id:
        db = SessionLocal()
        try:
            m_name = re.search(r'\bdr\.?\s+([a-zA-Z]+)\b', text, re.IGNORECASE)
            if m_name:
                hcp = db.query(HCP).filter(HCP.name.ilike(f"%{m_name.group(1)}%")).first()
                if hcp:
                    hcp_id = hcp.id
        finally:
            db.close()

    if not hcp_id:
        return {
            "messages": [AIMessage(
                content="I couldn't identify which HCP this interaction is for. "
                        "Please select an HCP in the portal header, or type 'search <name>' to look one up."
            )],
            "tool_called": None,
            "updated_form": False,
        }

    extracted = _extract_entities(text, hcp_id)
    result = log_interaction_tool.invoke({
        "hcp_id": hcp_id,
        "interaction_type": extracted["interaction_type"],
        "summary": extracted["summary"],
        "products_discussed": extracted["products_discussed"],
        "follow_up_required": extracted["follow_up_required"],
        "follow_up_date": extracted["follow_up_date"],
        "follow_up_notes": extracted["follow_up_notes"],
    })

    return {
        "messages": [AIMessage(content=f"Interaction logged successfully. {result}")],
        "tool_called": "log_interaction_tool",
        "updated_form": True,
        "extracted_data": extracted,
    }


# ─── LLM node ─────────────────────────────────────────────────────────────────

def call_model(state: AgentState) -> Dict[str, Any]:
    """Invoke the Groq LLM with tools bound. Falls back to local parser if no key."""
    if not GROQ_API_KEY:
        return _run_fallback(state)

    try:
        llm = ChatGroq(groq_api_key=GROQ_API_KEY, model_name=GROQ_MODEL, temperature=0.1)
        llm_with_tools = llm.bind_tools(tools_list)

        messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(state["messages"])
        response = llm_with_tools.invoke(messages)

        tool_called_name: Optional[str] = None
        updated_form = False
        extracted: Optional[Dict[str, Any]] = None

        if hasattr(response, "tool_calls") and response.tool_calls:
            t_call = response.tool_calls[0]
            tool_called_name = t_call["name"]

            if tool_called_name in ("log_interaction_tool", "edit_interaction_tool"):
                args = t_call.get("args", {})
                updated_form = True
                prods = args.get("products_discussed", [])
                if isinstance(prods, str):
                    prods = [p.strip() for p in prods.split(",") if p.strip()]
                extracted = {
                    "hcp_id": args.get("hcp_id", state.get("hcp_id")),
                    "interaction_type": args.get("interaction_type", "In-person"),
                    "summary": args.get("summary", ""),
                    "products_discussed": prods,
                    "follow_up_required": args.get("follow_up_required", False),
                    "follow_up_date": args.get("follow_up_date"),
                    "follow_up_notes": args.get("follow_up_notes"),
                }

        return {
            "messages": [response],
            "tool_called": tool_called_name,
            "updated_form": updated_form,
            "extracted_data": extracted,
        }

    except Exception as exc:
        print(f"[Groq error] {exc} — falling back to local parser.")
        return _run_fallback(state)


# ─── Routing ──────────────────────────────────────────────────────────────────

def should_continue(state: AgentState) -> str:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return END


# ─── Graph ────────────────────────────────────────────────────────────────────

workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)
workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

agent_app = workflow.compile()


# ─── Public interface ─────────────────────────────────────────────────────────

def process_agent_chat(
    user_message: str,
    hcp_id: Optional[int],
    history: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Execute one turn of the agent and return the reply + extracted data."""
    langchain_history: List[BaseMessage] = []
    for msg in history:
        if msg["sender"] == "user":
            langchain_history.append(HumanMessage(content=msg["text"]))
        else:
            langchain_history.append(AIMessage(content=msg["text"]))

    langchain_history.append(HumanMessage(content=user_message))

    initial_state: AgentState = {
        "messages": langchain_history,
        "hcp_id": hcp_id,
        "extracted_data": None,
        "tool_called": None,
        "updated_form": False,
    }

    final_state = agent_app.invoke(initial_state)

    last_msg = final_state["messages"][-1]
    reply_text = last_msg.content if hasattr(last_msg, "content") else str(last_msg)

    return {
        "reply": reply_text,
        "extracted_data": final_state.get("extracted_data"),
        "tool_called": final_state.get("tool_called"),
        "updated_form": bool(final_state.get("updated_form", False)),
    }
