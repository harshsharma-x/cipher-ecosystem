"""FastAPI application for CIPHER sync server."""

import logging
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
from pathlib import Path
from datetime import datetime, timedelta
import json

from core.config import Config
from core.logging_config import setup_logging
from server.models import (
    PairingRequest, PairingResponse, ChatMessage, ChatResponse,
    SyncDelta, UserProfile, WebSocketMessage, StatusUpdate
)

# Setup logging
config = Config()
setup_logging(str(Path(__file__).parent.parent / "config.yaml"))
logger = logging.getLogger(__name__)


# Application state
class AppState:
    """Shared application state."""
    def __init__(self):
        self.connected_devices = {}  # device_id -> WebSocket connection
        self.device_registry = {}  # device_id -> DeviceInfo
        self.sync_queue = []  # Pending syncs
        self.pairing_codes = {}  # pin -> pairing_data
        self.active_tokens = {}  # token -> device_info


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    # Startup
    logger.info("CIPHER Sync Server starting up...")
    logger.info(f"  Host: {config.get('server.host')}")
    logger.info(f"  Port: {config.get('server.port')}")
    logger.info(f"  Workers: {config.get('server.workers')}")
    
    # Initialize sync database (placeholder)
    # In full implementation: initialize SQLite, load device registry
    
    yield
    
    # Shutdown
    logger.info("CIPHER Sync Server shutting down...")
    # Close all WebSocket connections
    for device_id, ws in list(app_state.connected_devices.items()):
        try:
            await ws.close()
            logger.info(f"  Closed connection for device: {device_id}")
        except Exception as e:
            logger.error(f"  Error closing device {device_id}: {e}")


# Create FastAPI app
app = FastAPI(
    title="CIPHER Sync API",
    description="Secure sync server for CIPHER desktop and mobile",
    version="0.3.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
origins = config.get("server.cors_origins", ["http://localhost:3000", "http://localhost:8000"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests and responses."""
    # Skip logging for health checks
    if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    
    logger.debug(f"{request.method} {request.url.path}")
    response = await call_next(request)
    logger.debug(f"  -> {response.status_code}")
    return response


# === ROUTES ===

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "0.3.0",
        "connected_devices": len(app_state.connected_devices)
    }


@app.get("/status", tags=["Status"])
async def server_status():
    """Server status with device info."""
    return {
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "version": "0.3.0",
        "connected_devices": len(app_state.connected_devices),
        "registered_devices": len(app_state.device_registry),
        "pending_syncs": len(app_state.sync_queue),
    }


# === PAIRING ENDPOINTS ===

@app.post("/api/pairing/request", response_model=PairingResponse, tags=["Pairing"])
async def request_pairing_code(request: PairingRequest):
    """Request pairing code (generate when QR scanned)."""
    logger.info(f"Pairing request from: {request.device_info.device_name}")
    
    try:
        # Validate PIN (would be generated on desktop and displayed in QR)
        if len(request.pin) != 6 or not request.pin.isdigit():
            raise ValueError("Invalid PIN format")
        
        # Store pairing data
        pairing_key = f"{request.device_info.device_id}:{request.pin}"
        app_state.pairing_codes[pairing_key] = {
            "device_info": request.device_info,
            "public_key": request.public_key,
            "request_time": datetime.now(),
        }
        
        # Generate JWT token (placeholder - full implementation uses PyJWT)
        token = f"jwt.{request.device_info.device_id}.{datetime.now().timestamp()}"
        app_state.active_tokens[token] = request.device_info
        
        logger.info(f"  ✓ Pairing approved for device: {request.device_info.device_id}")
        
        return PairingResponse(
            success=True,
            message="Pairing successful",
            token=token,
            device_id=request.device_info.device_id,
            expires_in=86400  # 24 hours
        )
    except Exception as e:
        logger.error(f"  ✗ Pairing failed: {e}")
        return PairingResponse(
            success=False,
            message=f"Pairing failed: {str(e)}"
        )


@app.get("/api/pairing/qrcode", tags=["Pairing"])
async def get_pairing_qrcode():
    """Generate and return QR code for pairing."""
    # Placeholder - full implementation generates actual QR with device ID + PIN
    return {
        "qrcode": "data:image/png;base64,...",  # Base64 PNG
        "device_id": "tempid",
        "pin": "123456",
        "expires_in": 300  # 5 minutes
    }


# === CHAT ENDPOINTS ===

@app.post("/api/chat", response_model=ChatResponse, tags=["Chat"])
async def send_chat(message: ChatMessage):
    """Send chat message to CIPHER brain."""
    logger.info(f"Chat from {message.device_id}: {message.text[:50]}...")
    
    try:
        # TODO: Route to main CIPHER brain
        # from core.brain import Brain
        # brain = Brain()
        # response = await brain.think_async(message.text)
        
        return ChatResponse(
            user_message=message.text,
            assistant_response="[CIPHER response placeholder]",
            confidence=0.95,
        )
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === WebSocket ENDPOINTS ===

class ConnectionManager:
    """Manage WebSocket connections."""
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, device_id: str, websocket: WebSocket):
        """Register new connection."""
        await websocket.accept()
        self.active_connections[device_id] = websocket
        logger.info(f"Device connected: {device_id}")
    
    async def disconnect(self, device_id: str):
        """Unregister connection."""
        if device_id in self.active_connections:
            del self.active_connections[device_id]
            logger.info(f"Device disconnected: {device_id}")
    
    async def broadcast(self, message: dict, exclude_device: str = None):
        """Broadcast message to all connected devices."""
        for device_id, connection in list(self.active_connections.items()):
            if device_id != exclude_device:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Broadcast error to {device_id}: {e}")


manager = ConnectionManager()


@app.websocket("/ws/{device_id}")
async def websocket_endpoint(websocket: WebSocket, device_id: str):
    """WebSocket endpoint for real-time sync and commands."""
    logger.info(f"WebSocket connection attempt: {device_id}")
    
    await manager.connect(device_id, websocket)
    app_state.connected_devices[device_id] = websocket
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            logger.debug(f"WS message from {device_id}: {message.get('type')}")
            
            # Route message type
            message_type = message.get("type")
            
            if message_type == "ping":
                await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
            
            elif message_type == "sync":
                # Handle sync delta
                logger.info(f"Sync delta from {device_id}: {len(message.get('payload', {}).get('entities', []))} entities")
                # TODO: Route to sync engine
            
            elif message_type == "chat":
                # Handle chat message
                logger.info(f"Chat via WS from {device_id}")
                # TODO: Route to brain, broadcast response
            
            elif message_type == "status":
                # Handle status update
                logger.debug(f"Status update from {device_id}")
                app_state.connected_devices[device_id] = websocket
            
            else:
                logger.warning(f"Unknown message type: {message_type}")
    
    except WebSocketDisconnect:
        await manager.disconnect(device_id)
        if device_id in app_state.connected_devices:
            del app_state.connected_devices[device_id]
    except Exception as e:
        logger.error(f"WebSocket error for {device_id}: {e}")
        await manager.disconnect(device_id)


# === SYNC ENDPOINTS ===

@app.post("/api/sync", tags=["Sync"])
async def sync_data(delta: SyncDelta):
    """Sync data delta from device."""
    logger.info(f"Sync from {delta.entities[0].device_id if delta.entities else 'unknown'}: "
                f"{len(delta.entities)} entities, {len(delta.deleted_ids)} deletions")
    
    try:
        # TODO: Merge into CRDT store
        # TODO: Return merged state
        
        return {
            "success": True,
            "message": "Sync processed",
            "merged_count": len(delta.entities),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Sync error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sync/{device_id}", tags=["Sync"])
async def get_sync_state(device_id: str):
    """Get full sync state for device."""
    logger.info(f"Sync state request from {device_id}")
    
    try:
        # TODO: Retrieve full sync state from database
        return {
            "device_id": device_id,
            "entities": [],
            "last_sync": datetime.now().isoformat(),
            "version": 1
        }
    except Exception as e:
        logger.error(f"Sync state error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === DEVICE MANAGEMENT ===

@app.get("/api/devices", tags=["Devices"])
async def list_devices():
    """List all registered devices."""
    devices = []
    for device_id, device_info in app_state.device_registry.items():
        online = device_id in app_state.connected_devices
        devices.append({
            "device_id": device_id,
            "name": device_info.get("device_name"),
            "type": device_info.get("device_type"),
            "os": device_info.get("os"),
            "online": online
        })
    return {"devices": devices}


@app.delete("/api/devices/{device_id}", tags=["Devices"])
async def unpair_device(device_id: str):
    """Unpair and disconnect device."""
    logger.info(f"Unpairing device: {device_id}")
    
    try:
        # Close WebSocket if connected
        if device_id in app_state.connected_devices:
            ws = app_state.connected_devices[device_id]
            await ws.close()
            del app_state.connected_devices[device_id]
        
        # Remove from registry
        if device_id in app_state.device_registry:
            del app_state.device_registry[device_id]
        
        logger.info(f"  ✓ Device unregistered: {device_id}")
        
        return {"success": True, "message": f"Device {device_id} unregistered"}
    except Exception as e:
        logger.error(f"Unpair error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === ERROR HANDLERS ===

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions."""
    logger.error(f"HTTP {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "timestamp": datetime.now().isoformat()}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "timestamp": datetime.now().isoformat()}
    )


if __name__ == "__main__":
    import uvicorn
    
    host = config.get("server.host", "0.0.0.0")
    port = config.get("server.port", 8000)
    workers = config.get("server.workers", 1)
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        workers=workers,
        access_log=True,
        log_level="info"
    )
