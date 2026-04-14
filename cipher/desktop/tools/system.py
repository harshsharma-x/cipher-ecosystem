"""Basic system tools for CIPHER."""

import os
import platform
import subprocess
import psutil
from datetime import datetime
from typing import Dict, Any, List
from loguru import logger
from core.tools import BaseTool


class EchoTool(BaseTool):
    """Simple echo tool for testing."""
    
    def __init__(self):
        super().__init__(
            name="echo",
            description="Echo back a message (for testing)"
        )
    
    def execute(self, message: str = "") -> str:
        """Echo a message."""
        return f"Echo: {message}"


class SystemInfoTool(BaseTool):
    """Get system information."""
    
    def __init__(self):
        super().__init__(
            name="system_info",
            description="Get system information (OS, CPU, RAM, disk)"
        )
    
    def execute(self) -> Dict[str, Any]:
        """Get detailed system information."""
        try:
            vm = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            
            return {
                "os": platform.system(),
                "os_version": platform.release(),
                "architecture": platform.machine(),
                "hostname": os.uname().nodename if hasattr(os, 'uname') else platform.node(),
                "cpu_count": psutil.cpu_count(logical=False),
                "cpu_count_logical": psutil.cpu_count(logical=True),
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_total_gb": vm.total / (1024**3),
                "memory_used_gb": vm.used / (1024**3),
                "memory_percent": vm.percent,
                "disk_total_gb": disk.total / (1024**3),
                "disk_used_gb": disk.used / (1024**3),
                "disk_percent": disk.percent,
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"System info retrieval failed: {e}")
            return {"error": str(e)}


class ProcessListTool(BaseTool):
    """List running processes."""
    
    def __init__(self):
        super().__init__(
            name="process_list",
            description="List running processes with CPU/memory usage"
        )
    
    def execute(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """Get top N processes by memory usage."""
        try:
            processes = []
            for proc in psutil.process_iter(
                ["pid", "name", "cpu_percent", "memory_percent"],
                attrs=["ppid", "status"]
            ):
                try:
                    processes.append({
                        "pid": proc.info["pid"],
                        "name": proc.info["name"],
                        "cpu_percent": proc.info["cpu_percent"],
                        "memory_percent": proc.info["memory_percent"],
                        "status": proc.status(),
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort by memory usage and return top N
            processes.sort(key=lambda p: p["memory_percent"], reverse=True)
            return processes[:top_n]
        except Exception as e:
            logger.error(f"Process list failed: {e}")
            return []


class TimeTool(BaseTool):
    """Get current time and date."""
    
    def __init__(self):
        super().__init__(
            name="get_time",
            description="Get current date and time"
        )
    
    def execute(self) -> Dict[str, str]:
        """Get current time."""
        now = datetime.now()
        return {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "iso": now.isoformat(),
            "day_of_week": now.strftime("%A"),
        }


class EnvironmentTool(BaseTool):
    """Get environment information."""
    
    def __init__(self):
        super().__init__(
            name="get_env",
            description="Get environment variables (non-sensitive)"
        )
    
    def execute(self) -> Dict[str, str]:
        """Get non-sensitive environment variables."""
        safe_vars = ["PATH", "HOME", "USER", "LANG", "SHELL", "OS", "TERM"]
        env = {}
        
        for var in safe_vars:
            if var in os.environ:
                env[var] = os.environ[var]
        
        return env


class NetworkInfoTool(BaseTool):
    """Get network information."""
    
    def __init__(self):
        super().__init__(
            name="network_info",
            description="Get network interfaces and basic connectivity info"
        )
    
    def execute(self) -> Dict[str, Any]:
        """Get network information."""
        try:
            net_interfaces = psutil.net_if_addrs()
            net_stats = psutil.net_if_stats()
            
            interfaces = {}
            for iface_name, iface_addrs in net_interfaces.items():
                interfaces[iface_name] = {
                    "addresses": [
                        {
                            "family": str(addr.family),
                            "address": addr.address,
                            "netmask": addr.netmask,
                            "broadcast": addr.broadcast,
                        }
                        for addr in iface_addrs
                    ],
                    "status": "up" if net_stats[iface_name].isup else "down",
                    "speed": net_stats[iface_name].speed,
                }
            
            return {
                "interfaces": interfaces,
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"Network info retrieval failed: {e}")
            return {"error": str(e)}
