"""Wake word detection for CIPHER using Porcupine."""

from typing import Optional, Callable
from loguru import logger
import struct

try:
    import pvporcupine
    PORCUPINE_AVAILABLE = True
except ImportError:
    PORCARPINE_AVAILABLE = False


class WakeWordDetector:
    """Wake word detection using Picovoice Porcupine."""
    
    def __init__(self, config: dict, on_wake: Optional[Callable] = None):
        """
        Initialize wake word detector.
        
        Args:
            config: Wake word config with:
                - access_key: Picovoice access key
                - wake_word: Keyword (e.g., "hey cipher")
                - sensitivity: 0.0-1.0
            on_wake: Callback function when wake word detected
        """
        self.config = config
        self.on_wake = on_wake
        self.access_key = config.get("access_key", "")
        self.wake_word = config.get("wake_word", "hey cipher")
        self.sensitivity = config.get("sensitivity", 0.5)
        self.is_listening = False
        self.porcupine = None
        
        if not self.access_key:
            logger.error("Porcupine access key not configured")
            return
        
        try:
            self.porcupine = pvporcupine.create(
                access_key=self.access_key,
                keywords=[self.wake_word],
                sensitivities=[self.sensitivity],
            )
            
            self.frame_length = self.porcupine.frame_length
            self.sample_rate = self.porcupine.sample_rate
            
            logger.info(
                f"Porcupine initialized | "
                f"Wake word: '{self.wake_word}' | "
                f"Sensitivity: {self.sensitivity} | "
                f"Frame length: {self.frame_length}"
            )
        except Exception as e:
            logger.error(f"Porcupine initialization failed: {e}")
            self.porcupine = None
    
    def is_available(self) -> bool:
        """Check if wake word detector is available."""
        return self.porcupine is not None
    
    def process_audio(self, audio_chunk: bytes) -> bool:
        """
        Process audio chunk for wake word detection.
        
        Args:
            audio_chunk: 16-bit PCM audio bytes
        
        Returns:
            True if wake word detected, False otherwise
        """
        if not self.porcupine:
            return False
        
        try:
            # Convert bytes to int16 array
            audio_data = struct.unpack_from(
                "<%dh" % (len(audio_chunk) // 2), audio_chunk
            )
            
            # Process with Porcupine
            keyword_index = self.porcupine.process(audio_data)
            
            if keyword_index >= 0:
                logger.info(f"Wake word detected: '{self.wake_word}'")
                if self.on_wake:
                    self.on_wake()
                return True
            
            return False
        except Exception as e:
            logger.error(f"Wake word processing failed: {e}")
            return False
    
    def start_listening(self) -> None:
        """Start listening for wake word."""
        self.is_listening = True
        logger.info("Wake word listener started")
    
    def stop_listening(self) -> None:
        """Stop listening for wake word."""
        self.is_listening = False
        logger.info("Wake word listener stopped")
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        if self.porcupine:
            self.porcupine.delete()
            self.porcupine = None
            logger.info("Porcupine cleaned up")
    
    def __del__(self):
        """Destructor."""
        self.cleanup()
