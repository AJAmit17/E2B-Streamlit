"""
Chat Handler Module
Manages chat interactions with OpenAI
"""

import json
import logging
from typing import Dict, List, Any, Optional, Callable
from openai import OpenAI

from .config import SYSTEM_PROMPT, TOOLS
from .sandbox import SandboxExecutor, ExecutionResult

logger = logging.getLogger(__name__)


class ChatHandler:
    """Handles chat interactions with OpenAI"""
    
    def __init__(self, openai_client: OpenAI, executor: SandboxExecutor):
        """
        Initialize the chat handler
        
        Args:
            openai_client: OpenAI client instance
            executor: SandboxExecutor instance
        """
        self.client = openai_client
        self.executor = executor
    
    def get_response(
        self,
        messages: List[Dict[str, Any]],
        model: str = "gpt-4o",
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Get a response from OpenAI
        
        Args:
            messages: List of chat messages
            model: Model to use
            temperature: Temperature setting
            
        Returns:
            Response message dict
        """
        # Prepare messages with system prompt
        api_messages = self._prepare_messages(messages)
        
        logger.info(f"Sending request to OpenAI (model: {model})")
        
        response = self.client.chat.completions.create(
            model=model,
            messages=api_messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=temperature
        )
        
        logger.info("Received response from OpenAI")
        return response.choices[0].message
    
    def get_final_response(
        self,
        messages: List[Dict[str, Any]],
        model: str = "gpt-4o",
        temperature: float = 0.7
    ) -> str:
        """
        Get final response after tool execution (no tools)
        
        Args:
            messages: List of chat messages
            model: Model to use
            temperature: Temperature setting
            
        Returns:
            Response content string
        """
        api_messages = self._prepare_messages(messages)
        
        logger.info("Requesting final response from OpenAI")
        
        response = self.client.chat.completions.create(
            model=model,
            messages=api_messages,
            temperature=temperature
        )
        
        logger.info("Received final response from OpenAI")
        return response.choices[0].message.content
    
    def _prepare_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Prepare messages for OpenAI API"""
        system_prompt = {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
        
        api_messages = [system_prompt]
        
        for msg in messages:
            if msg["role"] == "user":
                api_messages.append({"role": "user", "content": msg["content"]})
            elif msg["role"] == "assistant":
                if "tool_calls" in msg:
                    api_messages.append(msg)
                else:
                    api_messages.append({"role": "assistant", "content": msg["content"]})
            elif msg["role"] == "tool":
                api_messages.append({
                    "role": "tool",
                    "tool_call_id": msg["tool_call_id"],
                    "content": msg["content"]
                })
        
        return api_messages
    
    def process_tool_calls(
        self,
        tool_calls: List,
        messages: List[Dict[str, Any]],
        on_code_setup: Optional[Callable] = None,
        on_result: Optional[Callable] = None
    ) -> List[Dict[str, Any]]:
        """
        Process tool calls from OpenAI
        
        Args:
            tool_calls: List of tool calls from OpenAI
            messages: Current message list
            on_code_setup: Callback for displaying code setup
            on_result: Callback for displaying results
            
        Returns:
            Updated messages list
        """
        logger.info(f"Processing {len(tool_calls)} tool calls")
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            logger.info(f"Tool call: {function_name}")
            
            if function_name == "execute_code":
                # Callback for UI display
                if on_code_setup:
                    on_code_setup(function_args)
                
                # Execute code
                logger.info(f"Executing {function_args['language']} code")
                result = self.executor.execute(
                    language=function_args["language"],
                    code=function_args["code"],
                    dependencies=function_args.get("dependencies", []),
                    setup_commands=function_args.get("setup_commands", []),
                    file_path=function_args.get("file_path")
                )
                
                result_dict = result.to_dict()
                logger.info(f"Execution result: {'Success' if result.success else 'Failed'}")
                
                # Callback for UI display
                if on_result:
                    on_result(result_dict)
                
                # Add tool result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": function_name,
                    "content": json.dumps(result_dict)
                })
        
        return messages
    
    @staticmethod
    def format_assistant_message(response_message) -> Dict[str, Any]:
        """Format assistant message with tool calls for storage"""
        return {
            "role": "assistant",
            "content": response_message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                }
                for tc in response_message.tool_calls
            ] if response_message.tool_calls else []
        }
