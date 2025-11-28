# Remote agent executor
"""
Remote A2A Agent Executor (using official a2a-sdk)
Implements AgentExecutor for USD to INR conversion
"""

import logging
import re
import requests
from typing import AsyncIterator
from a2a.server.agent_execution import AgentExecutor
from a2a.server.context import RequestContext
from a2a.server.events import EventQueue
from a2a.types import TaskStatus, Message, TextPart, Artifact

logger = logging.getLogger(__name__)


class USDToINRAgentExecutor(AgentExecutor):
    """
    Agent Executor for converting USD to INR
    Implements the official a2a-sdk AgentExecutor interface
    """
    
    def __init__(self):
        """Initialize the executor"""
        super().__init__()
        logger.info("Initialized USDToINRAgentExecutor")
    
    async def execute(
        self, 
        context: RequestContext, 
        event_queue: EventQueue
    ) -> AsyncIterator[None]:
        """
        Execute the USD to INR conversion task
        
        Args:
            context: Request context containing the task
            event_queue: Queue for sending status updates
        
        Yields:
            None (events are sent via event_queue)
        """
        try:
            # Get the task from context
            task = context.task
            logger.info(f"Executing task: {task.task_id}")
            
            # Send working status
            await event_queue.send_status(TaskStatus.WORKING)
            
            # Extract user message
            message = task.message
            user_text = self._extract_text_from_message(message)
            logger.info(f"Processing message: {user_text}")
            
            # Perform conversion
            result = await self._convert_usd_to_inr(user_text)
            
            if result["success"]:
                # Create result artifact
                result_text = result["result_text"]
                
                artifact = Artifact(
                    parts=[TextPart(text=result_text)]
                )
                
                # Send completed status with artifact
                await event_queue.send_status(
                    status=TaskStatus.SUBMITTED,
                    artifact=artifact
                )
                
                logger.info("Task completed successfully")
            else:
                # Send error status
                error_message = result.get("error", "Unknown error")
                await event_queue.send_status(
                    status=TaskStatus.FAILED,
                    error={"message": error_message}
                )
                logger.error(f"Task failed: {error_message}")
        
        except Exception as e:
            logger.error(f"Error executing task: {e}", exc_info=True)
            await event_queue.send_status(
                status=TaskStatus.FAILED,
                error={"message": str(e)}
            )
        
        # Required by AsyncIterator protocol
        yield
    
    async def cancel(
        self, 
        context: RequestContext, 
        event_queue: EventQueue
    ) -> AsyncIterator[None]:
        """
        Cancel an ongoing task
        
        Args:
            context: Request context
            event_queue: Event queue for updates
        
        Yields:
            None
        """
        logger.info(f"Cancelling task: {context.task.task_id}")
        
        await event_queue.send_status(
            status=TaskStatus.FAILED,
            error={"message": "Task cancelled by user"}
        )
        
        yield
    
    def _extract_text_from_message(self, message: Message) -> str:
        """
        Extract text content from A2A message
        
        Args:
            message: A2A Message object
        
        Returns:
            Extracted text string
        """
        if not message or not message.parts:
            return ""
        
        text_parts = []
        for part in message.parts:
            if hasattr(part, 'text'):
                text_parts.append(part.text)
        
        return " ".join(text_parts)
    
    async def _convert_usd_to_inr(self, user_text: str) -> dict:
        """
        Convert USD to INR based on user message
        
        Args:
            user_text: User's message text
        
        Returns:
            Dictionary with conversion result
        """
        try:
            # Extract USD amount from message
            numbers = re.findall(r'\d+\.?\d*', user_text)
            
            if not numbers:
                return {
                    "success": False,
                    "error": "No amount found in message. Please specify a USD amount."
                }
            
            usd_amount = float(numbers[0])
            
            # Get current exchange rate
            logger.info("Fetching exchange rate...")
            response = requests.get(
                "https://api.exchangerate-api.com/v4/latest/USD",
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            rate = data["rates"]["INR"]
            inr_amount = usd_amount * rate
            
            # Create formatted result
            result_text = (
                f"💱 **USD to INR Conversion**\n\n"
                f"**Amount:** ${usd_amount:.2f} USD\n"
                f"**Exchange Rate:** 1 USD = ₹{rate:.4f} INR\n"
                f"**Converted Amount:** ₹{inr_amount:.2f} INR\n"
                f"**Last Updated:** {data.get('date', 'N/A')}\n\n"
                f"_Note: Exchange rates are updated daily._"
            )
            
            logger.info(f"Conversion successful: {usd_amount} USD = {inr_amount:.2f} INR")
            
            return {
                "success": True,
                "usd_amount": usd_amount,
                "inr_amount": round(inr_amount, 2),
                "exchange_rate": rate,
                "result_text": result_text
            }
        
        except requests.RequestException as e:
            logger.error(f"Error fetching exchange rate: {e}")
            return {
                "success": False,
                "error": f"Failed to fetch exchange rate: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Error in conversion: {e}")
            return {
                "success": False,
                "error": f"Conversion error: {str(e)}"
            }