"""Audio input pipeline for CIPHER (microphone, VAD, wake word, STT)."""

import threading
import queue
from typing import Optional, Callable
from loguru import logger

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False

from io.vad import VAD
from io.wake_word import WakeWordDetector
from io.stt import STTEngine


class AudioInputPipeline:
    """Complete audio input pipeline: microphone → VAD → wake word → STT."""
    
    def __init__(
        self,
        config: dict,
        on_wake: Optional[Callable] = None,
        on_transcription: Optional[Callable[[str], None]] = None,
    ):
        """
        Initialize audio pipeline.
        
        Args:
            config: Config dict with voice, audio settings
            on_wake: Callback when wake word detected
            on_transcription: Callback with transcribed text
        """
        self.config = config
        self.on_wake = on_wake
        self.on_transcription = on_transcription
        
        self.audio_config = config.get("voice", {}).get("audio", {})
        self.sample_rate = self.audio_config.get("sample_rate", 16000)
        self.chunk_size = self.audio_config.get("chunk_size", 1024)
        self.format = self.audio_config.get("format", "int16")
        
        # Initialize components
        self.vad = VAD(config.get("voice", {}).get("vad", {}))
        self.wake_word = WakeWordDetector(
            config.get("voice", {}).get("porcupine", {}),
            on_wake=self._on_wake_detected,
        )
        self.stt_engine = STTEngine(config.get("voice", {}).get("stt", {}))
        
        # Audio capture
        self.is_listening = False
        self.is_recording_speech = False
        self.audio_buffer = bytearray()
        self.audio_queue = queue.Queue()
        
        self.stream = None
        self.p = None
        
        logger.info("Audio pipeline initialized")
    
    def start_listening(self) -> bool:
        """
        Start listening for audio (wake word + microphone).
        
        Returns:
            True if started successfully
        """
        if self.is_listening:
            logger.warning("Already listening")
            return False
        
        if not PYAUDIO_AVAILABLE:
            logger.error("PyAudio not available")
            return False
        
        try:
            self.p = pyaudio.PyAudio()
            
            input_device = self.audio_config.get("input_device")
            if input_device is None:
                input_device = self.p.get_default_input_device_info()["index"]
            
            self.stream = self.p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.sample_rate,
                input=True,
                input_device_index=input_device,
                frames_per_buffer=self.chunk_size,
                stream_callback=None,  # Non-blocking
            )
            
            self.is_listening = True
            self.is_recording_speech = False
            self.audio_buffer = bytearray()
            
            # Start background thread for audio processing
            listener_thread = threading.Thread(
                target=self._audio_processing_loop,
                daemon=True,
            )
            listener_thread.start()
            
            logger.info("Audio listening started")
            return True
        
        except Exception as e:
            logger.error(f"Listening start failed: {e}")
            return False
    
    def stop_listening(self) -> None:
        """Stop listening."""
        self.is_listening = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        
        if self.p:
            self.p.terminate()
            self.p = None
        
        logger.info("Audio listening stopped")
    
    def start_recording_speech(self) -> None:
        """Start recording speech for transcription."""
        self.is_recording_speech = True
        self.audio_buffer = bytearray()
        logger.info("Speech recording started")
    
    def stop_recording_speech(self) -> None:
        """Stop recording and transcribe."""
        self.is_recording_speech = False
        
        if len(self.audio_buffer) > 0:
            logger.info(f"Transcribing {len(self.audio_buffer)} bytes")
            self._transcribe_audio()
    
    def _audio_processing_loop(self) -> None:
        """Background loop for audio processing."""
        while self.is_listening:
            try:
                if self.stream:
                    data = self.stream.read(self.chunk_size, exception_on_overflow=False)
                    
                    # Check for speech
                    if self.vad.is_speech(data):
                        # Forward to wake word detector
                        if self.wake_word.is_available():
                            self.wake_word.process_audio(data)
                        
                        # Record if in recording mode
                        if self.is_recording_speech:
                            self.audio_buffer.extend(data)
                    
            except Exception as e:
                logger.error(f"Audio processing error: {e}")
                break
    
    def _on_wake_detected(self) -> None:
        """Handle wake word detection."""
        logger.info("Wake word detected!")
        
        if self.on_wake:
            self.on_wake()
        
        # Start recording speech for next command
        self.start_recording_speech()
    
    def _transcribe_audio(self) -> None:
        """Transcribe captured audio."""
        if not self.stt_engine.is_available():
            logger.warning("STT engine not available")
            return
        
        try:
            result = self.stt_engine.transcribe(bytes(self.audio_buffer))
            
            if result["success"]:
                text = result["text"].strip()
                logger.info(f"Transcription: '{text}'")
                
                if self.on_transcription:
                    self.on_transcription(text)
            else:
                logger.warning(f"Transcription failed: {result['error']}")
        
        except Exception as e:
            logger.error(f"Transcription error: {e}")
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        self.stop_listening()
        
        if self.wake_word:
            self.wake_word.cleanup()
        
        logger.info("Audio pipeline cleaned up")
