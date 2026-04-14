"""Audio device control tools for CIPHER."""

from typing import Dict, List, Any
from loguru import logger
from core.tools import BaseTool

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False


class AudioDeviceListTool(BaseTool):
    """List available audio input/output devices."""
    
    def __init__(self):
        super().__init__(
            name="list_audio_devices",
            description="List all available audio input and output devices"
        )
    
    def execute(self) -> Dict[str, Any]:
        """List audio devices."""
        if not PYAUDIO_AVAILABLE:
            return {"error": "PyAudio not available"}
        
        try:
            p = pyaudio.PyAudio()
            devices = {
                "inputs": [],
                "outputs": [],
                "default_input": p.get_default_input_device_info()["index"],
                "default_output": p.get_default_output_device_info()["index"],
            }
            
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                device_info = {
                    "index": i,
                    "name": info["name"],
                    "channels": info["maxInputChannels"],
                    "sample_rate": int(info["defaultSampleRate"]),
                }
                
                if info["maxInputChannels"] > 0:
                    devices["inputs"].append(device_info)
                if info["maxOutputChannels"] > 0:
                    devices["outputs"].append(device_info)
            
            p.terminate()
            return devices
        except Exception as e:
            return {"error": str(e)}


class AudioVolumeControlTool(BaseTool):
    """Get/set system audio volume (platform-specific)."""
    
    def __init__(self):
        super().__init__(
            name="audio_volume",
            description="Get system volume or set to specific level (0-100)"
        )
    
    def execute(self, level: int = None) -> Dict[str, Any]:
        """
        Get or set volume.
        
        Args:
            level: Volume level 0-100 (None = get only)
        """
        import platform
        import subprocess
        
        system = platform.system()
        
        try:
            if system == "Linux":
                return self._control_linux_volume(level)
            elif system == "Darwin":
                return self._control_macos_volume(level)
            elif system == "Windows":
                return self._control_windows_volume(level)
            else:
                return {"error": f"Unsupported platform: {system}"}
        except Exception as e:
            return {"error": str(e)}
    
    def _control_linux_volume(self, level: int = None) -> Dict[str, Any]:
        """Control volume on Linux via amixer/pactl."""
        import subprocess
        
        try:
            if level is not None:
                subprocess.run(
                    ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{level}%"],
                    check=True,
                    capture_output=True,
                )
                return {"status": "ok", "volume": level}
            else:
                result = subprocess.run(
                    ["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
                    capture_output=True,
                    text=True,
                )
                volume_str = result.stdout.split("/")[-1].strip()
                volume = int(volume_str.rstrip("%"))
                return {"status": "ok", "volume": volume}
        except Exception as e:
            return {"error": str(e)}
    
    def _control_macos_volume(self, level: int = None) -> Dict[str, Any]:
        """Control volume on macOS via osascript."""
        import subprocess
        
        try:
            if level is not None:
                output_volume = max(0, min(7, int(level / 14)))  # 0-7 scale
                subprocess.run(
                    ["osascript", "-e", f"set volume output volume {output_volume}"],
                    check=True,
                )
                return {"status": "ok", "volume": level}
            else:
                result = subprocess.run(
                    ["osascript", "-e", "get volume output volume"],
                    capture_output=True,
                    text=True,
                )
                volume = int(result.stdout.strip()) * 14  # Convert 0-7 to 0-100
                return {"status": "ok", "volume": volume}
        except Exception as e:
            return {"error": str(e)}
    
    def _control_windows_volume(self, level: int = None) -> Dict[str, Any]:
        """Control volume on Windows via pycaw or WMI."""
        try:
            from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume
            
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(
                ISimpleAudioVolume._iid_, 0, None
            )
            volume = interface.QueryInterface(ISimpleAudioVolume)
            
            if level is not None:
                volume.SetMasterVolume(level / 100.0, None)
                return {"status": "ok", "volume": level}
            else:
                current = int(volume.GetMasterVolume() * 100)
                return {"status": "ok", "volume": current}
        except ImportError:
            return {"error": "pycaw not installed (for Windows volume control)"}
        except Exception as e:
            return {"error": str(e)}
