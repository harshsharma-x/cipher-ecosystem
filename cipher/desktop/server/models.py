"""Data models for CIPHER sync protocol."""

from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field


class DeviceInfo(BaseModel):
    """Device information for pairing."""
    device_id: str  # Unique device ID
    device_name: str  # e.g., "iPhone 15", "Desktop-Ubuntu"
    device_type: str  # "phone", "desktop", "tablet"
    os: str  # "iOS", "Android", "Linux", "Windows", "macOS"
    app_version: str  # CIPHER version
    timestamp: datetime = Field(default_factory=datetime.now)


class PairingRequest(BaseModel):
    """Device pairing request."""
    device_info: DeviceInfo
    pin: str  # 6-digit PIN from QR code
    public_key: str  # Device's public key (for encryption)


class PairingResponse(BaseModel):
    """Pairing response with JWT token."""
    success: bool
    message: str
    token: Optional[str] = None  # JWT for authenticated requests
    device_id: Optional[str] = None
    expires_in: Optional[int] = None  # seconds


class ConversationTurn(BaseModel):
    """Single conversation turn."""
    id: str = Field(default_factory=lambda: str(len([]) + 1))
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    device_id: Optional[str] = None  # Which device sent it
    confidence: Optional[float] = None  # For STT


class Message(BaseModel):
    """Chat message for sync."""
    id: str
    user_input: str
    cipher_response: str
    timestamp: datetime = Field(default_factory=datetime.now)
    turns: List[ConversationTurn] = []


class SyncEntity(BaseModel):
    """Base entity for syncing."""
    id: str
    type: str  # "message", "memory", "task", "reminder"
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    device_id: str  # Which device created this
    version: int = 1  # For conflict resolution


class SyncDelta(BaseModel):
    """Changes to sync (CRDT-like)."""
    entities: List[SyncEntity]
    deleted_ids: List[str] = []  # IDs deleted
    timestamp: datetime = Field(default_factory=datetime.now)


class WebSocketMessage(BaseModel):
    """Message over WebSocket."""
    type: str  # "sync", "chat", "ping", "alert", "status"
    payload: Dict[str, Any]
    device_id: str
    timestamp: datetime = Field(default_factory=datetime.now)


class ChatMessage(BaseModel):
    """Chat message request."""
    text: str
    device_id: str
    is_voice: bool = False


class ChatResponse(BaseModel):
    """Chat response."""
    user_message: str
    assistant_response: str
    confidence: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class UserProfile(BaseModel):
    """User profile for sync."""
    name: str
    timezone: str
    preferences: Dict[str, Any]
    patterns: Dict[str, Any]
    context: Dict[str, Any]
    last_updated: datetime = Field(default_factory=datetime.now)


class MemoryEntry(BaseModel):
    """Memory entry for sync."""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None  # For vector search
    timestamp: datetime = Field(default_factory=datetime.now)
    device_id: str


class Task(BaseModel):
    """Task/reminder for sync."""
    id: str
    title: str
    description: str
    priority: int = 0  # 0-5
    due_date: Optional[datetime] = None
    completed: bool = False
    created_by: str  # device_id
    created_at: datetime = Field(default_factory=datetime.now)


class Alert(BaseModel):
    """Alert/notification."""
    type: str  # "market_price", "device_online", "task_due"
    title: str
    message: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    read: bool = False


class StatusUpdate(BaseModel):
    """Device status update."""
    device_id: str
    online: bool
    battery_percent: Optional[int] = None
    last_seen: datetime = Field(default_factory=datetime.now)
    location: Optional[str] = None
