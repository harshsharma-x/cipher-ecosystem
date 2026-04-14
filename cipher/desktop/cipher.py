#!/usr/bin/env python3
"""
CIPHER - Production-grade AI assistant with full system control.
Main entrypoint for the desktop daemon.

Phase 2: Voice I/O with wake word, STT, TTS
"""

import os
import sys
import asyncio
import threading
from pathlib import Path

# Add desktop directory to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config import Config
from core.logging_config import setup_logging, get_logger
from core.memory import Memory, ShortTermMemory
from core.brain import Brain
from core.tools import ToolRegistry
from tools.system import (
    EchoTool,
    SystemInfoTool,
    ProcessListTool,
    TimeTool,
    EnvironmentTool,
    NetworkInfoTool,
)
from tools.audio import AudioDeviceListTool, AudioVolumeControlTool

# Voice I/O (Phase 2)
try:
    from io.audio_input import AudioInputPipeline
    from io.tts import TTSEngine
    from ui.tray import TrayManager, CipherState
    VOICE_AVAILABLE = True
except ImportError as e:
    logger_temp = get_logger("CIPHER") if 'get_logger' in dir() else None
    if logger_temp:
        logger_temp.warning(f"Voice I/O not available: {e}")
    VOICE_AVAILABLE = False


logger = None


class CIPHER:
    """Main CIPHER application."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize CIPHER."""
        global logger
        
        # Setup configuration
        self.config = Config(config_path)
        
        # Setup logging
        setup_logging(config_path)
        logger = get_logger("CIPHER")
        
        logger.info("CIPHER initializing...")
        
        # Initialize memory systems
        memory_config = self.config.get_memory_config()
        self.long_term_memory = Memory(memory_config)
        self.short_term_memory = ShortTermMemory(max_turns=20)
        
        # Initialize tool registry
        self.tool_registry = ToolRegistry(self.config._config)
        self._register_tools()
        
        # Initialize brain
        api_config = self.config.get_api_config()
        self.brain = Brain(api_config, self.long_term_memory, self.tool_registry)
        
        logger.info("CIPHER ready for commands")
    
    def _register_tools(self) -> None:
        """Register all available tools."""
        tools = [
            EchoTool(),
            SystemInfoTool(),
            ProcessListTool(),
            TimeTool(),
            EnvironmentTool(),
            NetworkInfoTool(),
            # Phase 2: Audio tools
            AudioDeviceListTool(),
            AudioVolumeControlTool(),
        ]
        
        for tool in tools:
            self.tool_registry.register(tool)
        
        logger.info(f"Registered {len(tools)} tools")
    
    def process_command(self, user_input: str) -> str:
        """Process a user command and return response."""
        try:
            logger.debug(f"User input: {user_input}")
            
            # Add to short-term memory
            self.short_term_memory.add("user", user_input)
            
            # Process through brain
            response = self.brain.think(user_input)
            
            # Add to short-term memory
            self.short_term_memory.add("assistant", response)
            
            logger.debug(f"Response: {response}")
            return response
            
        except Exception as e:
            logger.error(f"Command processing failed: {e}")
            return f"Error: {str(e)}"
    
    async def process_command_async(self, user_input: str) -> str:
        """Async version of process_command."""
        try:
            logger.debug(f"User input (async): {user_input}")
            
            # Add to short-term memory
            self.short_term_memory.add("user", user_input)
            
            # Process through brain
            response = await self.brain.think_async(user_input)
            
            # Add to short-term memory
            self.short_term_memory.add("assistant", response)
            
            logger.debug(f"Response (async): {response}")
            return response
            
        except Exception as e:
            logger.error(f"Async command processing failed: {e}")
            return f"Error: {str(e)}"
    
    def interactive_repl(self) -> None:
        """Run interactive REPL."""
        logger.info("Entering interactive mode")
        print("\n" + "="*60)
        print("CIPHER - Interactive Mode (Phase 1)")
        print("="*60)
        print("Commands: 'help', 'status', 'exit'")
        print("="*60 + "\n")
        
        while True:
            try:
                user_input = input("You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() == "exit":
                    logger.info("User exited")
                    print("Goodbye, Sir.")
                    break
                
                if user_input.lower() == "help":
                    self._show_help()
                    continue
                
                if user_input.lower() == "status":
                    self._show_status()
                    continue
                
                # Process command
                response = self.process_command(user_input)
                print(f"\nCIPHER: {response}\n")
                
            except KeyboardInterrupt:
                print("\n\nInterrupt received. Type 'exit' to quit.")
            except Exception as e:
                logger.error(f"REPL error: {e}")
                print(f"Error: {e}\n")
    
    def _show_help(self) -> None:
        """Show help information."""
        print("\n" + "-"*60)
        print("AVAILABLE COMMANDS")
        print("-"*60)
        
        tools_info = self.tool_registry.get_tool_info()
        
        for tool in tools_info:
            print(f"  • {tool['name']}: {tool['description']}")
        
        print("\nCIPHER COMMANDS:")
        print("  • exit: Quit CIPHER")
        print("  • status: Show system status")
        print("  • help: Show this help")
        print("-"*60 + "\n")
    
    def _show_status(self) -> None:
        """Show current status."""
        print("\n" + "-"*60)
        print("CIPHER STATUS")
        print("-"*60)
        
        profile = self.long_term_memory.get_user_profile()
        user_name = profile.get("user", {}).get("name", "Unknown")
        
        print(f"User: {user_name}")
        print(f"Model: {self.brain.model}")
        print(f"Tools available: {len(self.tool_registry.get_tools())}")
        print(f"Config file: config.yaml")
        
        # Get system info
        system_info_tool = self.tool_registry.tools.get("system_info")
        if system_info_tool:
            info = system_info_tool.execute()
            print(f"OS: {info.get('os')} {info.get('os_version')}")
            print(f"Memory: {info.get('memory_used_gb', 0):.1f}GB / {info.get('memory_total_gb', 0):.1f}GB")
        
        print("-"*60 + "\n")
    
    def voice_mode(self) -> None:
        """Run CIPHER in voice mode (Phase 2)."""
        if not VOICE_AVAILABLE:
            logger.error("Voice mode not available - missing dependencies")
            print("Voice I/O not available. Try: pip install -r requirements.txt")
            return
        
        voice_config = self.config.get("voice", {})
        if not voice_config.get("enabled", False):
            print("Voice mode is disabled in config.yaml")
            return
        
        logger.info("Entering voice mode")
        print("\n" + "="*60)
        print("CIPHER - Voice Mode (Phase 2)")
        print("="*60)
        print("Listening for wake word: 'Hey Cipher'")
        print("Say 'exit' or 'bye cipher' to quit")
        print("="*60 + "\n")
        
        try:
            # Initialize TTS
            tts_engine = TTSEngine(voice_config.get("tts", {}))
            
            # Initialize audio pipeline
            audio_pipeline = AudioInputPipeline(
                self.config._config,
                on_transcription=self._on_voice_command,
            )
            
            # Initialize tray
            tray = TrayManager()
            tray.initialize(
                on_quit=self._voice_mode_quit,
                on_toggle_listening=lambda: logger.info("Toggle pressed"),
            )
            
            # Start listening
            if not audio_pipeline.start_listening():
                logger.error("Failed to start audio listening")
                return
            
            tray.set_state(CipherState.LISTENING)
            
            # Keep running
            try:
                while getattr(self, "_voice_mode_running", True):
                    import time
                    time.sleep(0.1)
            except KeyboardInterrupt:
                logger.info("Voice mode interrupted")
            
        except Exception as e:
            logger.error(f"Voice mode error: {e}")
        finally:
            if 'audio_pipeline' in locals():
                audio_pipeline.cleanup()
            if 'tray' in locals():
                tray.stop()
            logger.info("Voice mode stopped")
    
    def _on_voice_command(self, text: str) -> None:
        """Handle voice command transcription."""
        if not text:
            return
        
        logger.info(f"Voice command: {text}")
        print(f"\nYou (voice): {text}")
        
        # Check for exit commands
        if text.lower() in ["exit", "bye cipher", "quit"]:
            self._voice_mode_quit()
            return
        
        # Update tray state
        tray = TrayManager()
        tray.set_state(CipherState.THINKING)
        
        # Process command
        response = self.process_command(text)
        print(f"CIPHER (voice): {response}\n")
        
        # Speak response
        try:
            tts_engine = TTSEngine(self.config.get("voice", {}).get("tts", {}))
            tray.set_state(CipherState.SPEAKING)
            tts_engine.speak(response)
        except Exception as e:
            logger.warning(f"TTS error: {e}")
        
        tray.set_state(CipherState.LISTENING)
    
    def _voice_mode_quit(self) -> None:
        """Quit voice mode gracefully."""
        self._voice_mode_running = False
        print("\nGoodbye, Sir. Voice mode ended.")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="CIPHER - AI Assistant")
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to configuration file"
    )
    parser.add_argument(
        "--command",
        help="Run a single command and exit"
    )
    parser.add_argument(
        "--voice",
        action="store_true",
        help="Start in voice mode (Phase 2)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode"
    )
    
    args = parser.parse_args()
    
    try:
        cipher = CIPHER(args.config)
        
        if args.command:
            # Run single command
            response = cipher.process_command(args.command)
            print(response)
        elif args.voice:
            # Voice mode
            cipher._voice_mode_running = True
            cipher.voice_mode()
        else:
            # Interactive mode
            cipher.interactive_repl()
    
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
