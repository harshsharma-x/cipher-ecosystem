"""Text-to-Speech (TTS) for CIPHER using ElevenLabs + fallback."""

import io
import threading
import time
from typing import Optional, Callable, Dict, Any
from loguru import logger

try:
    from elevenlabs.client import ElevenLabs
    ELEVENLABS_AVAILABLE = True
except ImportError:
    ELEVENLABS_AVAILABLE = False

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False


class TTSEngine:
    """Text-to-Speech with ElevenLabs primary + pyttsx3 fallback."""
    
    def __init__(self, config: dict):
        """
        Initialize TTS engine.
        
        Args:
            config: TTS config with:
                - provider: "elevenlabs" or "pyttsx3"
                - fallback_provider: Fallback method
                - elevenlabs: {api_key, voice_id, stability, similarity_boost}
                - pyttsx3: {rate, volume}
        """
        self.config = config
        self.primary_provider = config.get("provider", "elevenlabs")
        self.fallback_provider = config.get("fallback_provider", "pyttsx3")
        self.client = None
        self.pyttsx3_engine = None
        self.is_speaking = False
        self.stop_flag = False
        self._init_providers()
    
    def _init_providers(self) -> None:
        """Initialize available TTS providers."""
        # ElevenLabs
        if self.primary_provider == "elevenlabs" or self.fallback_provider == "elevenlabs":
            if not ELEVENLABS_AVAILABLE:
                logger.warning("ElevenLabs not available")
            else:
                try:
                    el_config = self.config.get("elevenlabs", {})
                    api_key = el_config.get("api_key", "")
                    
                    if api_key:
                        self.client = ElevenLabs(api_key=api_key)
                        logger.info("ElevenLabs TTS initialized")
                    else:
                        logger.warning("ElevenLabs API key not configured")
                except Exception as e:
                    logger.warning(f"ElevenLabs init failed: {e}")
        
        # pyttsx3 (offline fallback)
        if self.fallback_provider == "pyttsx3" or self.primary_provider == "pyttsx3":
            if not PYTTSX3_AVAILABLE:
                logger.warning("pyttsx3 not available")
            else:
                try:
                    self.pyttsx3_engine = pyttsx3.init()
                    
                    pyttsx3_config = self.config.get("pyttsx3", {})
                    rate = pyttsx3_config.get("rate", 140)
                    volume = pyttsx3_config.get("volume", 0.9)
                    
                    self.pyttsx3_engine.setProperty("rate", rate)
                    self.pyttsx3_engine.setProperty("volume", volume)
                    
                    logger.info(f"pyttsx3 TTS initialized (rate: {rate}, volume: {volume})")
                except Exception as e:
                    logger.warning(f"pyttsx3 init failed: {e}")
    
    def speak(self, text: str, on_complete: Optional[Callable] = None) -> bool:
        """
        Speak text using available provider.
        
        Args:
            text: Text to speak
            on_complete: Callback when speech finishes
        
        Returns:
            True if speech started, False otherwise
        """
        if self.is_speaking:
            logger.warning("Already speaking")
            return False
        
        self.is_speaking = True
        self.stop_flag = False
        
        # Try primary provider first
        if self.primary_provider == "elevenlabs" and self.client:
            if self._speak_elevenlabs(text):
                if on_complete:
                    on_complete()
                self.is_speaking = False
                return True
        
        # Fall back to pyttsx3
        if self.fallback_provider == "pyttsx3" and self.pyttsx3_engine:
            if self._speak_pyttsx3(text):
                if on_complete:
                    on_complete()
                self.is_speaking = False
                return True
        
        logger.error("No TTS provider available")
        self.is_speaking = False
        return False
    
    def speak_async(self, text: str, on_complete: Optional[Callable] = None) -> threading.Thread:
        """
        Speak asynchronously in background thread.
        
        Args:
            text: Text to speak
            on_complete: Callback when speech finishes
        
        Returns:
            Thread object (can call .join() to wait)
        """
        def _speak_thread():
            self.speak(text, on_complete)
        
        thread = threading.Thread(target=_speak_thread, daemon=True)
        thread.start()
        return thread
    
    def stop(self) -> None:
        """Stop current speech."""
        self.stop_flag = True
        
        if self.pyttsx3_engine:
            try:
                self.pyttsx3_engine.stop()
            except Exception as e:
                logger.warning(f"pyttsx3 stop failed: {e}")
        
        self.is_speaking = False
        logger.info("Speech stopped")
    
    def _speak_elevenlabs(self, text: str) -> bool:
        """Speak using ElevenLabs."""
        try:
            if not self.client:
                return False
            
            el_config = self.config.get("elevenlabs", {})
            voice_id = el_config.get("voice_id", "21m00Tcm4TlvDq8ikWAM")
            stability = el_config.get("stability", 0.5)
            similarity_boost = el_config.get("similarity_boost", 0.75)
            model = el_config.get("model", "eleven_turbo_v2")
            
            logger.debug(f"ElevenLabs: Speaking '{text[:50]}...'")
            
            # Generate audio
            audio = self.client.generate(
                text=text,
                voice=voice_id,
                model=model,
                voice_settings={
                    "stability": stability,
                    "similarity_boost": similarity_boost,
                },
            )
            
            # Play audio
            self._play_audio(audio)
            
            logger.debug("ElevenLabs speech completed")
            return True
        
        except Exception as e:
            logger.warning(f"ElevenLabs speech failed: {e}")
            return False
    
    def _speak_pyttsx3(self, text: str) -> bool:
        """Speak using pyttsx3 (offline fallback)."""
        try:
            if not self.pyttsx3_engine:
                return False
            
            logger.debug(f"pyttsx3: Speaking '{text[:50]}...'")
            
            self.pyttsx3_engine.say(text)
            self.pyttsx3_engine.runAndWait()
            
            logger.debug("pyttsx3 speech completed")
            return True
        
        except Exception as e:
            logger.warning(f"pyttsx3 speech failed: {e}")
            return False
    
    def _play_audio(self, audio_data) -> None:
        """Play audio data (from ElevenLabs)."""
        try:
            import pyaudio
            
            p = pyaudio.PyAudio()
            
            # ElevenLabs returns bytes, need to convert to array
            if isinstance(audio_data, bytes):
                audio_array = audio_data
            else:
                # If it's an iterator, collect all data
                audio_array = b"".join(audio_data)
            
            # Play audio (MP3 or WAV - need to decode first)
            # For now, log that audio would be played
            logger.debug(f"Playing audio ({len(audio_array)} bytes)")
            
            # TODO: Proper audio playback with format detection
            # For MVP, we'll use pyttsx3 which handles playback directly
            
        except Exception as e:
            logger.warning(f"Audio playback failed: {e}")
    
    def is_available(self) -> bool:
        """Check if TTS is available."""
        return self.client is not None or self.pyttsx3_engine is not None
