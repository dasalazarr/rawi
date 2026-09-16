import os
from typing import TypedDict, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END

from agent.prompts import ANALYST_SYSTEM_PROMPT, ARCHITECT_SYSTEM_PROMPT

# Define the state of the agent
class AgentState(TypedDict):
    transcript: str
    analysis: Optional[str]
    improved_prompt: Optional[str]
    error: Optional[str]

# Define the LLM
def get_llm():
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY not found in environment variables")
    return ChatOpenAI(
        model="deepseek-flash",
        temperature=0.7,
        api_key=api_key,
        base_url="https://api.deepseek.com",
    )

# Node 1: Analyze Intent
def analyze_intent_node(state: AgentState):
    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=ANALYST_SYSTEM_PROMPT),
            HumanMessage(content=f"Transcript:\n{state['transcript']}")
        ]
        response = llm.invoke(messages)
        return {"analysis": response.content}
    except Exception as e:
        return {"error": f"Analysis failed: {str(e)}"}

# Node 2: Architect Prompt
def architect_prompt_node(state: AgentState):
    try:
        if state.get("error"):
            return None
            
        llm = get_llm()
        messages = [
            SystemMessage(content=ARCHITECT_SYSTEM_PROMPT),
            HumanMessage(content=f"Transcript:\n{state['transcript']}\n\nAnalysis:\n{state['analysis']}")
        ]
        response = llm.invoke(messages)
        return {"improved_prompt": response.content}
    except Exception as e:
        return {"error": f"Architecture failed: {str(e)}"}

# Build the graph
def build_agent():
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("analyze_intent", analyze_intent_node)
    workflow.add_node("architect_prompt", architect_prompt_node)
    
    # Add edges
    workflow.set_entry_point("analyze_intent")
    workflow.add_edge("analyze_intent", "architect_prompt")
    workflow.add_edge("architect_prompt", END)
    
    # Compile
    return workflow.compile()

# Singleton instance
agent_app = build_agent()
