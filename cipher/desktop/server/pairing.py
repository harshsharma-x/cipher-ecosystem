"""QR code pairing for CIPHER sync server."""

import qrcode
import json
import logging
from pathlib import Path
from typing import Tuple, Optional
from datetime import datetime, timedelta
import uuid

logger = logging.getLogger(__name__)


class PairingQRGenerator:
    """Generate and manage QR codes for device pairing."""
    
    def __init__(self, qr_output_dir: str = "data/qrcodes", pin_expiry_minutes: int = 5):
        """Initialize QR generator."""
        self.qr_dir = Path(qr_output_dir)
        self.qr_dir.mkdir(parents=True, exist_ok=True)
        self.pin_expiry_minutes = pin_expiry_minutes
        self.active_pins = {}  # pin -> expiry_time
        
        logger.info(f"QR Generator initialized (output: {qr_output_dir})")
    
    def generate_pairing_pin(self) -> str:
        """Generate 6-digit numeric PIN."""
        pin = str(uuid.uuid4().int % 1000000).zfill(6)
        
        # Track expiry
        expiry = datetime.now() + timedelta(minutes=self.pin_expiry_minutes)
        self.active_pins[pin] = expiry
        
        logger.debug(f"Generated PIN: {pin[:3]}*** (expires: {expiry})")
        return pin
    
    def is_pin_valid(self, pin: str) -> bool:
        """Check if PIN is valid and not expired."""
        if pin not in self.active_pins:
            return False
        
        if datetime.now() > self.active_pins[pin]:
            del self.active_pins[pin]
            logger.warning(f"PIN expired: {pin}")
            return False
        
        return True
    
    def generate_qrcode(self, device_id: str, device_name: str, server_url: str,
                       pin: Optional[str] = None) -> Tuple[str, str, str]:
        """
        Generate QR code for pairing.
        
        Args:
            device_id: Unique server device ID
            device_name: Human-readable device name (e.g. "Desktop-Ubuntu")
            server_url: Server URL (e.g. "https://cipher.local:8000")
            pin: 6-digit PIN (generated if not provided)
        
        Returns:
            (qr_image_path, pin, qr_data_json)
        """
        try:
            # Generate PIN if not provided
            if not pin:
                pin = self.generate_pairing_pin()
            
            # Verify PIN is valid
            if not self.is_pin_valid(pin):
                raise ValueError(f"Invalid or expired PIN: {pin}")
            
            # Create QR data payload
            qr_data = {
                "type": "cipher_pairing",
                "version": "0.3.0",
                "device_id": device_id,
                "device_name": device_name,
                "server_url": server_url,
                "pin": pin,
                "generated_at": datetime.now().isoformat(),
                "expires_at": (datetime.now() + timedelta(minutes=self.pin_expiry_minutes)).isoformat()
            }
            
            qr_data_json = json.dumps(qr_data)
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,  # Auto-detect size
                error_correction=qrcode.constants.ERROR_CORRECT_H,  # High redundancy
                box_size=10,
                border=2,
            )
            qr.add_data(qr_data_json)
            qr.make(fit=True)
            
            # Create image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Save to file
            qr_filename = f"cipher_pairing_{device_id}_{pin}.png"
            qr_path = self.qr_dir / qr_filename
            img.save(str(qr_path))
            
            logger.info(f"Generated QR code: {qr_filename}")
            logger.debug(f"  Device: {device_name}")
            logger.debug(f"  PIN: {pin}")
            logger.debug(f"  URL: {server_url}")
            
            return str(qr_path), pin, qr_data_json
        
        except Exception as e:
            logger.error(f"QR generation failed: {e}")
            raise
    
    def get_qrcode_base64(self, device_id: str, device_name: str, server_url: str,
                         pin: Optional[str] = None) -> Tuple[str, str]:
        """
        Generate QR code and return as base64-encoded PNG.
        
        Returns:
            (base64_data, pin)
        """
        import base64
        from io import BytesIO
        
        try:
            # Generate PIN if not provided
            if not pin:
                pin = self.generate_pairing_pin()
            
            # Verify PIN is valid
            if not self.is_pin_valid(pin):
                raise ValueError(f"Invalid or expired PIN: {pin}")
            
            # Create QR data payload
            qr_data = {
                "type": "cipher_pairing",
                "version": "0.3.0",
                "device_id": device_id,
                "device_name": device_name,
                "server_url": server_url,
                "pin": pin,
                "generated_at": datetime.now().isoformat(),
                "expires_at": (datetime.now() + timedelta(minutes=self.pin_expiry_minutes)).isoformat()
            }
            
            qr_data_json = json.dumps(qr_data)
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=10,
                border=2,
            )
            qr.add_data(qr_data_json)
            qr.make(fit=True)
            
            # Create image in memory
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            img_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            
            logger.info(f"Generated base64 QR code for device: {device_name}")
            
            return f"data:image/png;base64,{img_base64}", pin
        
        except Exception as e:
            logger.error(f"Base64 QR generation failed: {e}")
            raise
    
    def cleanup_expired_pins(self):
        """Remove expired PINs from memory."""
        now = datetime.now()
        expired = [pin for pin, expiry in self.active_pins.items() if now > expiry]
        
        for pin in expired:
            del self.active_pins[pin]
            logger.debug(f"Cleaned up expired PIN: {pin[:3]}***")
        
        if expired:
            logger.info(f"Cleaned up {len(expired)} expired PINs")
    
    def cleanup_old_qrcodes(self, keep_hours: int = 1):
        """Remove QR code files older than specified hours."""
        try:
            cutoff_time = datetime.now() - timedelta(hours=keep_hours)
            deleted = 0
            
            for qr_file in self.qr_dir.glob("cipher_pairing_*.png"):
                file_time = datetime.fromtimestamp(qr_file.stat().st_mtime)
                if file_time < cutoff_time:
                    qr_file.unlink()
                    deleted += 1
            
            if deleted > 0:
                logger.info(f"Cleaned up {deleted} old QR code files")
        
        except Exception as e:
            logger.error(f"QR cleanup failed: {e}")


# Singleton instance
_qr_generator: Optional[PairingQRGenerator] = None


def get_qr_generator(qr_output_dir: str = "data/qrcodes") -> PairingQRGenerator:
    """Get singleton QR generator instance."""
    global _qr_generator
    if _qr_generator is None:
        _qr_generator = PairingQRGenerator(qr_output_dir=qr_output_dir)
    return _qr_generator
