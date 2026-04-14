"""JWT authentication for CIPHER sync server."""

import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from functools import lru_cache
import logging

from core.config import Config

logger = logging.getLogger(__name__)
config = Config()


class JWTManager:
    """Manage JWT token generation and validation."""
    
    def __init__(self):
        self.secret_key = config.get("server.jwt_secret", "your-secret-key-here")
        self.algorithm = config.get("server.jwt_algorithm", "HS256")
        self.expiration_hours = config.get("server.jwt_expiration_hours", 24)
    
    def generate_token(self, device_id: str, device_name: str, extra_claims: Optional[Dict[str, Any]] = None) -> str:
        """Generate JWT token for device."""
        try:
            payload = {
                "sub": device_id,
                "device_name": device_name,
                "iat": datetime.utcnow(),
                "exp": datetime.utcnow() + timedelta(hours=self.expiration_hours),
                "type": "device"
            }
            
            if extra_claims:
                payload.update(extra_claims)
            
            token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
            logger.debug(f"Generated token for device: {device_id}")
            return token
        
        except Exception as e:
            logger.error(f"Token generation failed: {e}")
            raise
    
    def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate JWT token and return payload."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            logger.debug(f"Token validated for device: {payload.get('sub')}")
            return payload
        
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None
        
        except Exception as e:
            logger.error(f"Token validation error: {e}")
            return None
    
    def refresh_token(self, token: str) -> Optional[str]:
        """Refresh an existing token."""
        payload = self.validate_token(token)
        if not payload:
            return None
        
        try:
            device_id = payload.get("sub")
            device_name = payload.get("device_name", "Unknown")
            
            # Remove expiry and type from old payload
            extra_claims = {k: v for k, v in payload.items() 
                           if k not in ["exp", "iat", "sub", "device_name", "type"]}
            
            return self.generate_token(device_id, device_name, extra_claims)
        
        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
            return None
    
    def get_device_id_from_token(self, token: str) -> Optional[str]:
        """Extract device ID from token."""
        payload = self.validate_token(token)
        return payload.get("sub") if payload else None


@lru_cache(maxsize=128)
def get_jwt_manager() -> JWTManager:
    """Get singleton JWT manager instance."""
    return JWTManager()


# Dependency for FastAPI
def get_current_device_id(token: str) -> str:
    """FastAPI dependency to extract device ID from Authorization header."""
    if not token:
        raise ValueError("Missing token")
    
    manager = get_jwt_manager()
    device_id = manager.get_device_id_from_token(token)
    
    if not device_id:
        raise ValueError("Invalid or expired token")
    
    return device_id
