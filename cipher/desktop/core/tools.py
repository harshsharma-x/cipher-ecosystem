"""Tool registry and base tool system for CIPHER."""

from typing import Dict, Any, Callable
from loguru import logger
from abc import ABC, abstractmethod
import json


class BaseTool(ABC):
    """Base class for all CIPHER tools."""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """Execute the tool with given parameters."""
        pass
    
    def __call__(self, **kwargs) -> Any:
        """Make tool callable."""
        return self.execute(**kwargs)


class ToolRegistry:
    """Registry for managing all available tools."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.tools: Dict[str, BaseTool] = {}
        self.audit_log_path = config.get("security", {}).get("audit_log_path", "./logs/audit.log")
    
    def register(self, tool: BaseTool) -> None:
        """Register a tool."""
        self.tools[tool.name] = tool
        logger.debug(f"Tool registered: {tool.name}")
    
    def unregister(self, tool_name: str) -> None:
        """Unregister a tool."""
        if tool_name in self.tools:
            del self.tools[tool_name]
            logger.debug(f"Tool unregistered: {tool_name}")
    
    def get_tools(self) -> Dict[str, BaseTool]:
        """Get all registered tools."""
        return self.tools.copy()
    
    def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> Any:
        """Execute a registered tool."""
        if tool_name not in self.tools:
            raise ValueError(f"Tool not found: {tool_name}")
        
        tool = self.tools[tool_name]
        
        try:
            result = tool.execute(**params)
            self._audit_log(tool_name, params, "SUCCESS", result)
            return result
        except Exception as e:
            self._audit_log(tool_name, params, "ERROR", str(e))
            raise
    
    def _audit_log(self, tool_name: str, params: Dict[str, Any], status: str, result: Any) -> None:
        """Log tool execution for audit."""
        import datetime
        
        log_entry = {
            "timestamp": datetime.datetime.now().isoformat(),
            "tool": tool_name,
            "params": params,
            "status": status,
            "result": str(result)[:500],  # Truncate long results
        }
        
        try:
            with open(self.audit_log_path, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            logger.error(f"Audit log write failed: {e}")
    
    def get_tool_info(self) -> List[Dict[str, str]]:
        """Get information about all registered tools."""
        info = []
        for name, tool in self.tools.items():
            info.append({
                "name": name,
                "description": tool.description,
            })
        return info
