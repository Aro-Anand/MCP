# Host Agent (LangGraph)
"""
Host Agent with LangGraph + Gemini + A2A SDK Client
Main orchestration agent using LangGraph framework and official a2a-sdk
"""

import os
import logging
from typing import Literal
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
import asyncio

from host_agent.state import AgentState
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcp_client.client import MCPClient

# Import official a2a-sdk client
from a2a.client import A2AClient
from a2a.types import Message, TextPart

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MultiAgentSystem:
    """
    Multi-agent system with LangGraph, Gemini, A2A SDK, and MCP
    """
    
    def __init__(
        self,
        gemini_api_key: str,
        mcp_server_url: str = "http://localhost:8001",
        remote_agent_url: str = "http://localhost:8002"
    ):
        """
        Initialize the multi-agent system
        
        Args:
            gemini_api_key: Google Gemini API key
            mcp_server_url: MCP server URL
            remote_agent_url: Remote A2A agent URL
        """
        # Initialize Gemini model
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=gemini_api_key,
            temperature=1.0
        )
        
        # Initialize MCP client
        self.mcp_client = MCPClient(mcp_server_url)
        
        # Initialize official A2A SDK client
        self.a2a_client = A2AClient()
        self.remote_agent_url = remote_agent_url
        self.agent_card = None
        
        # Fetch agent card
        self._fetch_agent_card()
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _fetch_agent_card(self):
        """Fetch the remote agent's card using official SDK"""
        try:
            # Run async fetch in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self.agent_card = loop.run_until_complete(
                self.a2a_client.fetch_agent_card(self.remote_agent_url)
            )
            loop.close()
            
            if self.agent_card:
                logger.info(f"Fetched agent card: {self.agent_card.name}")
            else:
                logger.warning("Failed to fetch agent card")
        except Exception as e:
            logger.error(f"Error fetching agent card: {e}")
            self.agent_card = None
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph StateGraph
        """
        # Define the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("analyze_query", self._analyze_query)
        workflow.add_node("use_mcp_tools", self._use_mcp_tools)
        workflow.add_node("use_remote_agent", self._use_remote_agent)
        workflow.add_node("synthesize_response", self._synthesize_response)
        
        # Set entry point
        workflow.set_entry_point("analyze_query")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "analyze_query",
            self._route_query,
            {
                "mcp_tools": "use_mcp_tools",
                "remote_agent": "use_remote_agent",
                "direct_response": "synthesize_response"
            }
        )
        
        # Add edges to synthesis
        workflow.add_edge("use_mcp_tools", "synthesize_response")
        workflow.add_edge("use_remote_agent", "synthesize_response")
        workflow.add_edge("synthesize_response", END)
        
        return workflow.compile()
    
    def _analyze_query(self, state: AgentState) -> AgentState:
        """
        Analyze user query and determine what resources are needed
        """
        logger.info("Analyzing query...")
        
        user_query = state["user_query"]
        
        # Create analysis prompt
        analysis_prompt = f"""
        You are an intelligent query analyzer. Analyze the following user query and determine:
        1. Does it require currency conversion tools (MCP)?
        2. Does it require the remote USD-to-INR converter agent (A2A)?
        3. Can you answer it directly?
        
        User Query: {user_query}
        
        Available MCP Tools:
        - get_exchange_rate: Get current exchange rates
        - convert_currency: Convert amounts between currencies
        
        Available A2A Agent:
        - USD to INR Converter: Converts USD amounts to Indian Rupees
        
        Respond with ONLY ONE of: MCP_TOOLS, REMOTE_AGENT, or DIRECT
        """
        
        messages = [SystemMessage(content=analysis_prompt)]
        response = self.llm.invoke(messages)
        
        decision = response.content.strip().upper()
        
        state["messages"] = [HumanMessage(content=user_query)]
        state["current_step"] = "analyzed"
        
        logger.info(f"Analysis decision: {decision}")
        
        return state
    
    def _route_query(self, state: AgentState) -> Literal["mcp_tools", "remote_agent", "direct_response"]:
        """
        Route the query based on analysis
        """
        user_query = state["user_query"].lower()
        
        # Simple routing logic
        if "remote agent" in user_query or "a2a agent" in user_query:
            return "remote_agent"
        elif "exchange rate" in user_query or "rate" in user_query:
            return "mcp_tools"
        elif "convert" in user_query and "usd" in user_query:
            return "mcp_tools"
        else:
            return "direct_response"
    
    def _use_mcp_tools(self, state: AgentState) -> AgentState:
        """
        Use MCP tools to answer the query
        """
        logger.info("Using MCP tools...")
        
        user_query = state["user_query"].lower()
        
        try:
            if "convert" in user_query:
                # Extract amount
                import re
                numbers = re.findall(r'\d+\.?\d*', user_query)
                amount = float(numbers[0]) if numbers else 100.0
                
                result = self.mcp_client.convert_currency(amount)
            else:
                # Get exchange rate
                result = self.mcp_client.get_exchange_rate()
            
            if result.get("success"):
                tool_result = result.get("result", {})
                state["messages"].append(
                    AIMessage(content=f"MCP Tool Result: {tool_result}")
                )
            else:
                state["messages"].append(
                    AIMessage(content=f"MCP Tool Error: {result.get('error')}")
                )
        
        except Exception as e:
            logger.error(f"Error using MCP tools: {e}")
            state["messages"].append(
                AIMessage(content=f"Error: {str(e)}")
            )
        
        state["current_step"] = "mcp_complete"
        return state
    
    def _use_remote_agent(self, state: AgentState) -> AgentState:
        """
        Use remote A2A agent using official SDK
        """
        logger.info("Using remote A2A agent with official SDK...")
        
        user_query = state["user_query"]
        
        try:
            # Create A2A message using official SDK types
            message = Message(
                role="user",
                parts=[TextPart(text=user_query)]
            )
            
            # Send message using official SDK client
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            task = loop.run_until_complete(
                self.a2a_client.send_message(
                    agent_url=self.remote_agent_url,
                    message=message
                )
            )
            
            loop.close()
            
            logger.info(f"Task status: {task.status}")
            
            # Extract result from task
            if task.status == "submitted" and task.artifact:
                # Extract text from artifact
                result_text = self._extract_text_from_artifact(task.artifact)
                
                state["messages"].append(
                    AIMessage(content=f"Remote Agent Response:\n{result_text}")
                )
            elif task.status == "failed":
                error_msg = task.error.get("message", "Unknown error") if task.error else "Task failed"
                state["messages"].append(
                    AIMessage(content=f"Remote Agent Error: {error_msg}")
                )
            else:
                state["messages"].append(
                    AIMessage(content=f"Remote Agent Status: {task.status}")
                )
        
        except Exception as e:
            logger.error(f"Error using remote agent: {e}", exc_info=True)
            state["messages"].append(
                AIMessage(content=f"Error: {str(e)}")
            )
        
        state["current_step"] = "remote_agent_complete"
        return state
    
    def _extract_text_from_artifact(self, artifact) -> str:
        """
        Extract text from A2A artifact
        
        Args:
            artifact: Artifact object from SDK
        
        Returns:
            Extracted text
        """
        if not artifact or not artifact.parts:
            return "No content"
        
        text_parts = []
        for part in artifact.parts:
            if hasattr(part, 'text'):
                text_parts.append(part.text)
        
        return "\n".join(text_parts)
    
    def _synthesize_response(self, state: AgentState) -> AgentState:
        """
        Synthesize final response using Gemini
        """
        logger.info("Synthesizing response...")
        
        # Prepare context for Gemini
        synthesis_prompt = f"""
        Based on the following information, provide a clear and helpful response to the user.
        
        User Query: {state['user_query']}
        
        Available Information:
        {chr(10).join([m.content for m in state['messages']])}
        
        Provide a natural, conversational response that directly answers the user's question.
        """
        
        messages = [SystemMessage(content=synthesis_prompt)]
        response = self.llm.invoke(messages)
        
        state["final_response"] = response.content
        state["current_step"] = "complete"
        
        return state
    
    def run(self, user_query: str) -> str:
        """
        Run the multi-agent system with a user query
        
        Args:
            user_query: User's question or request
        
        Returns:
            Final response
        """
        logger.info(f"Processing query: {user_query}")
        
        # Initialize state
        initial_state = {
            "user_query": user_query,
            "messages": [],
            "mcp_tools_available": [],
            "remote_agents_available": [],
            "current_step": "init",
            "iteration_count": 0,
            "final_response": ""
        }
        
        # Run the graph
        final_state = self.graph.invoke(initial_state)
        
        return final_state["final_response"]


# Example usage
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key:
        print("Error: GOOGLE_API_KEY not found in environment")
        exit(1)
    
    # Create multi-agent system
    system = MultiAgentSystem(api_key)
    
    # Test queries
    queries = [
        "What is the current USD to INR exchange rate?",
        "Convert 100 USD to INR",
        "Use the remote agent to convert 50 dollars to rupees"
    ]
    
    for query in queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print(f"{'='*60}")
        
        response = system.run(query)
        print(f"\nResponse: {response}")