# Remote A2A server
"""
Remote A2A Agent Server (using official a2a-sdk)
USD to INR Converter Agent
"""

import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCard,
    AgentSkill,
    AgentCapabilities,
    AgentAuthentication,
)
import uvicorn

from remote_agent.agent_executor import USDToINRAgentExecutor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_agent_card() -> AgentCard:
    """
    Create the Agent Card for USD to INR Converter
    
    Returns:
        AgentCard with agent metadata
    """
    # Define the conversion skill
    skill = AgentSkill(
        name="convert_usd_to_inr",
        description="Converts USD amounts to Indian Rupees (INR) using current exchange rates",
        tags=["currency", "conversion", "USD", "INR", "exchange-rate"],
        examples=[
            "Convert 100 USD to INR",
            "How much is 50 dollars in rupees?",
            "What is 25 USD in Indian currency?",
        ]
    )
    
    # Create Agent Card
    agent_card = AgentCard(
        name="USD to INR Converter",
        description="A specialized agent that converts USD amounts to Indian Rupees using real-time exchange rates",
        url="http://localhost:8002/",
        version="1.0.0",
        defaultInputModes=["text"],
        defaultOutputModes=["text"],
        capabilities=AgentCapabilities(
            streaming=False,
            pushNotifications=False
        ),
        skills=[skill],
        authentication=AgentAuthentication(
            schemes=["public"]  # No authentication required
        )
    )
    
    return agent_card


def create_app() -> A2AStarletteApplication:
    """
    Create and configure the A2A Starlette application
    
    Returns:
        Configured A2AStarletteApplication
    """
    logger.info("Creating A2A Starlette application...")
    
    # Create agent card
    agent_card = create_agent_card()
    logger.info(f"Agent Card created: {agent_card.name}")
    
    # Create agent executor
    agent_executor = USDToINRAgentExecutor()
    
    # Create task store
    task_store = InMemoryTaskStore()
    
    # Create request handler
    request_handler = DefaultRequestHandler(
        agent_executor=agent_executor,
        task_store=task_store
    )
    
    # Create A2A application
    app = A2AStarletteApplication(
        agent_card=agent_card,
        request_handler=request_handler
    )
    
    logger.info("A2A application created successfully")
    
    return app


def start_server(host: str = "localhost", port: int = 8002):
    """
    Start the A2A agent server
    
    Args:
        host: Host to bind to
        port: Port to listen on
    """
    logger.info("=" * 60)
    logger.info("Remote A2A Agent Server (USD to INR Converter)")
    logger.info("=" * 60)
    logger.info(f"Starting on {host}:{port}")
    logger.info("Using official a2a-sdk")
    logger.info(f"Agent Card: http://{host}:{port}/.well-known/agent.json")
    logger.info("=" * 60)
    
    # Create app
    app = create_app()
    
    # Start server
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )


if __name__ == "__main__":
    start_server()