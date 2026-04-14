"""System tray UI for CIPHER."""

from typing import Optional, Callable
from loguru import logger
from enum import Enum

try:
    import pystray
    from PIL import Image, ImageDraw
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False


class CipherState(Enum):
    """CIPHER operational states."""
    IDLE = "Idle"
    LISTENING = "Listening..."
    THINKING = "Thinking..."
    SPEAKING = "Speaking..."


class CipherTrayIcon:
    """System tray icon for CIPHER."""
    
    def __init__(
        self,
        on_quit: Optional[Callable] = None,
        on_toggle_listening: Optional[Callable] = None,
    ):
        """
        Initialize tray icon.
        
        Args:
            on_quit: Callback when quit selected
            on_toggle_listening: Callback to toggle listening
        """
        self.on_quit = on_quit
        self.on_toggle_listening = on_toggle_listening
        self.icon = None
        self.state = CipherState.IDLE
        self.is_running = False
        
        if not PYSTRAY_AVAILABLE:
            logger.warning("pystray not available - system tray disabled")
    
    def create_image(self, state: CipherState = None) -> Image.Image:
        """Create tray icon image based on state."""
        state = state or self.state
        
        # Create a simple 64x64 icon
        img = Image.new("RGB", (64, 64), color="white")
        draw = ImageDraw.Draw(img)
        
        # Color based on state
        colors = {
            CipherState.IDLE: "#666666",
            CipherState.LISTENING: "#0066FF",
            CipherState.THINKING: "#FF9900",
            CipherState.SPEAKING: "#00CC00",
        }
        
        color = colors.get(state, "#666666")
        
        # Draw circle
        margin = 5
        draw.ellipse(
            [(margin, margin), (64 - margin, 64 - margin)],
            fill=color,
            outline="black",
            width=2,
        )
        
        # Draw text indicator (C for CIPHER)
        draw.text((22, 18), "C", fill="white")
        
        return img
    
    def start(self) -> None:
        """Start the system tray icon."""
        if not PYSTRAY_AVAILABLE or self.is_running:
            return
        
        try:
            menu = (
                pystray.MenuItem(
                    f"CIPHER - {self.state.value}",
                    lambda icon, item: None,
                    enabled=False,
                ),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(
                    "Toggle Listening",
                    self._on_toggle_listening,
                ),
                pystray.MenuItem("Show Status", self._on_show_status),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit", self._on_quit),
            )
            
            self.icon = pystray.Icon(
                "CIPHER",
                self.create_image(),
                menu=menu,
                title="CIPHER AI Assistant",
            )
            
            self.is_running = True
            logger.info("Tray icon started")
            
            # Run icon (blocking)
            self.icon.run()
        
        except Exception as e:
            logger.error(f"Tray icon start failed: {e}")
    
    def stop(self) -> None:
        """Stop the system tray icon."""
        if self.icon and self.is_running:
            self.icon.stop()
            self.is_running = False
            logger.info("Tray icon stopped")
    
    def set_state(self, state: CipherState) -> None:
        """Update tray icon state."""
        self.state = state
        
        if self.icon:
            try:
                self.icon.icon = self.create_image(state)
                self.icon.tooltip = f"CIPHER - {state.value}"
            except Exception as e:
                logger.warning(f"Failed to update tray icon: {e}")
    
    def _on_toggle_listening(self, icon, item) -> None:
        """Handle toggle listening."""
        if self.on_toggle_listening:
            self.on_toggle_listening()
    
    def _on_show_status(self, icon, item) -> None:
        """Handle show status."""
        logger.info(f"Current state: {self.state.value}")
    
    def _on_quit(self, icon, item) -> None:
        """Handle quit."""
        if self.on_quit:
            self.on_quit()
        self.stop()


class TrayManager:
    """Manager for system tray operations."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.tray = None
    
    def initialize(
        self,
        on_quit: Optional[Callable] = None,
        on_toggle_listening: Optional[Callable] = None,
    ) -> None:
        """Initialize tray manager."""
        self.tray = CipherTrayIcon(
            on_quit=on_quit,
            on_toggle_listening=on_toggle_listening,
        )
    
    def start(self) -> None:
        """Start tray icon (blocking)."""
        if self.tray:
            self.tray.start()
    
    def set_state(self, state: CipherState) -> None:
        """Update tray state."""
        if self.tray:
            self.tray.set_state(state)
    
    def stop(self) -> None:
        """Stop tray icon."""
        if self.tray:
            self.tray.stop()
