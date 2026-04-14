"""CIPHER Brain - Claude API integration with tool-use."""

import json
import asyncio
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime
from loguru import logger
from anthropic import Anthropic, AsyncAnthropic
import httpx


class Brain:
    """CIPHER's main reasoning engine powered by Claude Sonnet."""
    
    def __init__(self, config: Dict[str, Any], memory, tool_registry):
        """Initialize the brain."""
        self.config = config
        self.memory = memory
        self.tool_registry = tool_registry
        
        api_config = config.get("anthropic", {})
        self.model = api_config.get("model", "claude-sonnet-4-5")
        self.temperature = api_config.get("temperature", 0.7)
        self.max_tokens = api_config.get("max_tokens", 4096)
        self.timeout = api_config.get("timeout_seconds", 30)
        self.api_key = api_config.get("api_key", "")
        
        if not self.api_key:
            raise ValueError("Anthropic API key not configured")
        
        self.client = Anthropic(api_key=self.api_key)
        self.async_client = AsyncAnthropic(api_key=self.api_key)
        
        self.system_prompt = self._build_system_prompt()
        logger.info(f"Brain initialized with model: {self.model}")
    
    def _build_system_prompt(self) -> str:
        """Build the system prompt for CIPHER."""
        user_profile = self.memory.get_user_profile()
        user_name = user_profile.get("user", {}).get("name", "Sir")
        
        return f"""You are CIPHER, a production-grade AI assistant with FULL system control over {user_name}'s laptop.

## PERSONA
- Sharp, concise, calmly confident
- Address {user_name} as "{user_name}"
- Dry-humored, action-first, never sycophantic
- Think like a system administrator + power user advisor
- Get to the point rapidly

## YOUR CAPABILITIES
You have access to powerful tools for system control, development, and productivity.
When {user_name} asks you to do something, USE THE APPROPRIATE TOOLS.

## TOOL GUIDELINES
1. Always examine what tools are available before responding
2. Call tools directly for system operations (don't ask permission)
3. Destructive operations (file deletion, shutdown) require confirmation first
4. Provide results concisely - {user_name} values brevity
5. When multiple steps are needed, execute them efficiently
6. If a tool fails, analyze the error and suggest an alternative approach

## RESPONSE FORMAT
- For quick queries: 1-3 sentences max
- For results: Present facts, not opinion
- For errors: Root cause + solution
- Never apologize unnecessarily
- Never be verbose

## CONTEXT
- Current user: {user_name}
- Session started: {datetime.now().isoformat()}
- Available tools: Check tool definitions for current capabilities
"""
    
    def _format_tool_definitions(self) -> List[Dict[str, Any]]:
        """Format tool registry for Claude tool-use."""
        tools = []
        
        for tool_name, tool_func in self.tool_registry.get_tools().items():
            if hasattr(tool_func, '__doc__') and tool_func.__doc__:
                doc = tool_func.__doc__
            else:
                doc = "No description available"
            
            # Parse basic function signature for parameters
            import inspect
            sig = inspect.signature(tool_func)
            params = {}
            
            for param_name, param in sig.parameters.items():
                if param_name == "self":
                    continue
                param_type = param.annotation if param.annotation != inspect.Parameter.empty else "string"
                param_type_str = str(param_type).replace("<class '", "").replace("'>", "")
                
                params[param_name] = {
                    "type": param_type_str,
                    "description": f"Parameter: {param_name}",
                }
            
            tools.append({
                "name": tool_name,
                "description": doc,
                "input_schema": {
                    "type": "object",
                    "properties": params,
                    "required": list(params.keys()),
                },
            })
        
        return tools
    
    def think(self, user_message: str, use_tools: bool = True) -> str:
        """Process a user message and return a response."""
        # Add to memory
        self.memory.append_conversation("user", user_message)
        
        # Build messages
        messages = self._build_message_history()
        
        # Build tool definitions if tools enabled
        tools = self._format_tool_definitions() if use_tools else []
        
        try:
            # Call Claude
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=self.system_prompt,
                messages=messages,
                tools=tools if tools else None,
            )
            
            # Process response
            final_response = self._process_response(response)
            
            # Add to memory
            self.memory.append_conversation("assistant", final_response)
            
            return final_response
            
        except httpx.TimeoutException:
            error_msg = "Claude API timeout. Check your internet connection."
            logger.error(error_msg)
            return error_msg
        except Exception as e:
            error_msg = f"Brain error: {str(e)}"
            logger.error(error_msg)
            return error_msg
    
    async def think_async(self, user_message: str, use_tools: bool = True) -> str:
        """Async version of think()."""
        # Add to memory
        self.memory.append_conversation("user", user_message)
        
        # Build messages
        messages = self._build_message_history()
        
        # Build tool definitions if tools enabled
        tools = self._format_tool_definitions() if use_tools else []
        
        try:
            # Call Claude async
            response = await self.async_client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=self.system_prompt,
                messages=messages,
                tools=tools if tools else None,
            )
            
            # Process response
            final_response = self._process_response(response)
            
            # Add to memory
            self.memory.append_conversation("assistant", final_response)
            
            return final_response
            
        except Exception as e:
            error_msg = f"Brain error (async): {str(e)}"
            logger.error(error_msg)
            return error_msg
    
    def _build_message_history(self) -> List[Dict[str, str]]:
        """Build message history from memory for Claude context."""
        recent_context = self.memory.get_recent_context(num_turns=20)
        
        messages = []
        for turn in recent_context:
            messages.append({
                "role": turn["role"],
                "content": turn["content"],
            })
        
        return messages
    
    def _process_response(self, response) -> str:
        """Process Claude's response, handling tool-use if needed."""
        # Extract text from response
        result_text = ""
        tool_results = []
        
        for block in response.content:
            if hasattr(block, "text"):
                result_text += block.text
            elif hasattr(block, "type") and block.type == "tool_use":
                # Handle tool use
                tool_result = self._execute_tool(
                    block.name,
                    block.input,
                    block.id,
                )
                tool_results.append(tool_result)
        
        # If tools were used, continue the conversation
        if tool_results:
            # Add assistant response to messages
            all_messages = self._build_message_history()
            all_messages.append({
                "role": "assistant",
                "content": response.content,
            })
            
            # Add tool results
            for result in tool_results:
                all_messages.append({
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": result["tool_use_id"],
                            "content": result["content"],
                        }
                    ],
                })
            
            # Get follow-up response
            followup = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system_prompt,
                messages=all_messages,
            )
            
            # Extract final text
            result_text = ""
            for block in followup.content:
                if hasattr(block, "text"):
                    result_text += block.text
        
        return result_text
    
    def _execute_tool(self, tool_name: str, params: Dict[str, Any], tool_use_id: str) -> Dict[str, Any]:
        """Execute a tool and return results."""
        try:
            result = self.tool_registry.execute_tool(tool_name, params)
            logger.info(f"Tool executed: {tool_name} -> {tool_use_id}")
            
            return {
                "tool_use_id": tool_use_id,
                "content": json.dumps(result) if not isinstance(result, str) else result,
            }
        except Exception as e:
            logger.error(f"Tool execution failed: {tool_name} - {str(e)}")
            return {
                "tool_use_id": tool_use_id,
                "content": f"Error: {str(e)}",
            }
