"""CRDT-based sync engine for CIPHER Phase 3."""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from pathlib import Path
import sqlite3
import logging
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class ChangeType(Enum):
    """Types of changes in CRDT."""
    ADD = "add"
    UPDATE = "update"
    DELETE = "delete"


@dataclass
class VectorClockValue:
    """Vector clock for causality tracking."""
    device_id: str
    timestamp: int  # Unix timestamp in ms
    counter: int  # Logical counter per device
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VectorClockValue":
        return cls(**data)


@dataclass
class CRDTEntity:
    """Single entity in CRDT store."""
    id: str
    type: str  # "message", "memory", "task", etc.
    data: Dict[str, Any]
    vector_clock: Dict[str, VectorClockValue]  # device_id -> VectorClockValue
    created_at: datetime
    updated_at: datetime
    created_by: str  # device_id
    tombstone: bool = False  # True if deleted
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "data": self.data,
            "vector_clock": {k: v.to_dict() for k, v in self.vector_clock.items()},
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "created_by": self.created_by,
            "tombstone": self.tombstone,
        }


class CRDTSyncEngine:
    """JSON-based CRDT sync engine for Phase 3."""
    
    def __init__(self, db_path: str = "data/cipher_sync.db", device_id: str = "server"):
        """Initialize sync engine with SQLite store."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.device_id = device_id
        self.vector_clock: Dict[str, int] = {}
        
        self._init_database()
        logger.info(f"CRDT Sync Engine initialized (device: {device_id})")
    
    def _init_database(self):
        """Initialize SQLite database schema."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        # Create entities table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crdt_entities (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                data TEXT NOT NULL,
                vector_clock TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                created_by TEXT NOT NULL,
                tombstone INTEGER DEFAULT 0,
                hash TEXT UNIQUE
            )
        """)
        
        # Create sync log table (for debugging)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_log (
                id INTEGER PRIMARY KEY,
                device_id TEXT NOT NULL,
                operation TEXT NOT NULL,
                entity_id TEXT,
                timestamp TEXT NOT NULL,
                details TEXT
            )
        """)
        
        # Create device registry
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS device_registry (
                device_id TEXT PRIMARY KEY,
                device_name TEXT NOT NULL,
                device_type TEXT NOT NULL,
                os TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                vector_clock_value INTEGER DEFAULT 0
            )
        """)
        
        conn.commit()
        conn.close()
        logger.debug("Database schema initialized")
    
    def _increment_vector_clock(self) -> int:
        """Increment this device's vector clock."""
        if self.device_id not in self.vector_clock:
            self.vector_clock[self.device_id] = 0
        self.vector_clock[self.device_id] += 1
        return self.vector_clock[self.device_id]
    
    def _create_vector_clock(self) -> Dict[str, VectorClockValue]:
        """Create vector clock entry for this device."""
        return {
            self.device_id: VectorClockValue(
                device_id=self.device_id,
                timestamp=int(datetime.now().timestamp() * 1000),
                counter=self._increment_vector_clock()
            )
        }
    
    def add_entity(self, entity_id: str, entity_type: str, data: Dict[str, Any], 
                   created_by: str) -> CRDTEntity:
        """Add new entity to CRDT store."""
        now = datetime.now()
        vector_clock = self._create_vector_clock()
        
        entity = CRDTEntity(
            id=entity_id,
            type=entity_type,
            data=data,
            vector_clock=vector_clock,
            created_at=now,
            updated_at=now,
            created_by=created_by,
            tombstone=False
        )
        
        self._store_entity(entity)
        self._log_operation("add", entity_id, f"Added {entity_type}")
        logger.debug(f"Added entity: {entity_id}")
        
        return entity
    
    def update_entity(self, entity_id: str, data: Dict[str, Any], 
                      updated_by: str) -> Optional[CRDTEntity]:
        """Update existing entity (merge with vector clock)."""
        entity = self.get_entity(entity_id)
        if not entity:
            logger.warning(f"Entity not found for update: {entity_id}")
            return None
        
        # Merge data
        entity.data.update(data)
        entity.updated_at = datetime.now()
        
        # Update vector clock
        if updated_by not in entity.vector_clock:
            entity.vector_clock[updated_by] = VectorClockValue(
                device_id=updated_by,
                timestamp=int(datetime.now().timestamp() * 1000),
                counter=0
            )
        entity.vector_clock[updated_by].counter += 1
        
        self._store_entity(entity)
        self._log_operation("update", entity_id, "Updated")
        logger.debug(f"Updated entity: {entity_id}")
        
        return entity
    
    def delete_entity(self, entity_id: str, deleted_by: str) -> bool:
        """Mark entity as deleted (soft delete via tombstone)."""
        entity = self.get_entity(entity_id)
        if not entity:
            logger.warning(f"Entity not found for deletion: {entity_id}")
            return False
        
        entity.tombstone = True
        entity.updated_at = datetime.now()
        
        if deleted_by not in entity.vector_clock:
            entity.vector_clock[deleted_by] = VectorClockValue(
                device_id=deleted_by,
                timestamp=int(datetime.now().timestamp() * 1000),
                counter=0
            )
        
        self._store_entity(entity)
        self._log_operation("delete", entity_id, "Marked as deleted")
        logger.debug(f"Deleted entity: {entity_id}")
        
        return True
    
    def get_entity(self, entity_id: str) -> Optional[CRDTEntity]:
        """Get entity by ID."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("SELECT data, vector_clock, created_at, updated_at, created_by, tombstone "
                      "FROM crdt_entities WHERE id = ?", (entity_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        data, vc_json, created_at, updated_at, created_by, tombstone = row
        
        vector_clock = {
            k: VectorClockValue.from_dict(v)
            for k, v in json.loads(vc_json).items()
        }
        
        return CRDTEntity(
            id=entity_id,
            type="message",  # Would be stored in DB in full implementation
            data=json.loads(data),
            vector_clock=vector_clock,
            created_at=datetime.fromisoformat(created_at),
            updated_at=datetime.fromisoformat(updated_at),
            created_by=created_by,
            tombstone=bool(tombstone)
        )
    
    def list_entities(self, entity_type: Optional[str] = None, 
                     include_deleted: bool = False) -> List[CRDTEntity]:
        """List all entities, optionally filtered by type."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        query = "SELECT id FROM crdt_entities WHERE 1=1"
        params = []
        
        if not include_deleted:
            query += " AND tombstone = 0"
        
        if entity_type:
            query += " AND type = ?"
            params.append(entity_type)
        
        query += " ORDER BY updated_at DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        entities = []
        for (entity_id,) in rows:
            entity = self.get_entity(entity_id)
            if entity:
                entities.append(entity)
        
        return entities
    
    def merge_delta(self, delta_entities: List[Dict[str, Any]], 
                   deleted_ids: List[str], device_id: str) -> Dict[str, Any]:
        """Merge delta from another device (conflict resolution via vector clock)."""
        merged = {"added": 0, "updated": 0, "deleted": 0, "conflicts": 0}
        
        # Process additions/updates
        for delta_entity in delta_entities:
            entity_id = delta_entity["id"]
            existing = self.get_entity(entity_id)
            
            if not existing:
                # New entity
                self.add_entity(
                    entity_id=entity_id,
                    entity_type=delta_entity.get("type", "message"),
                    data=delta_entity.get("data", {}),
                    created_by=device_id
                )
                merged["added"] += 1
            else:
                # Conflict resolution: compare vector clocks
                if self._should_accept_update(existing, delta_entity):
                    self.update_entity(entity_id, delta_entity.get("data", {}), device_id)
                    merged["updated"] += 1
                else:
                    merged["conflicts"] += 1
                    logger.info(f"Conflict detected for entity {entity_id}, keeping local version")
        
        # Process deletions
        for deleted_id in deleted_ids:
            if self.delete_entity(deleted_id, device_id):
                merged["deleted"] += 1
        
        logger.info(f"Merge complete: {merged}")
        return merged
    
    def _should_accept_update(self, existing: CRDTEntity, new_data: Dict[str, Any]) -> bool:
        """Determine if new update should be accepted (vector clock comparison)."""
        # In Phase 3, use simple timestamp comparison
        # In Phase 3.5+, implement full CRDT conflict resolution (Last-Write-Wins or custom)
        
        new_updated = datetime.fromisoformat(new_data.get("updated_at", datetime.now().isoformat()))
        return new_updated > existing.updated_at
    
    def _store_entity(self, entity: CRDTEntity):
        """Store entity in SQLite."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        entity_hash = f"{entity.id}:{entity.updated_at.isoformat()}"
        
        cursor.execute("""
            INSERT OR REPLACE INTO crdt_entities 
            (id, type, data, vector_clock, created_at, updated_at, created_by, tombstone, hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            entity.id,
            entity.type,
            json.dumps(entity.data),
            json.dumps({k: v.to_dict() for k, v in entity.vector_clock.items()}),
            entity.created_at.isoformat(),
            entity.updated_at.isoformat(),
            entity.created_by,
            int(entity.tombstone),
            entity_hash
        ))
        
        conn.commit()
        conn.close()
    
    def _log_operation(self, operation: str, entity_id: str, details: str):
        """Log sync operation."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO sync_log (device_id, operation, entity_id, timestamp, details)
            VALUES (?, ?, ?, ?, ?)
        """, (self.device_id, operation, entity_id, datetime.now().isoformat(), details))
        
        conn.commit()
        conn.close()
    
    def get_changes_since(self, timestamp: datetime, device_id: Optional[str] = None) -> List[CRDTEntity]:
        """Get all changes since timestamp (for syncing)."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        timestamp_str = timestamp.isoformat()
        
        if device_id:
            cursor.execute(
                "SELECT id FROM crdt_entities WHERE updated_at > ? AND created_by = ? ORDER BY updated_at",
                (timestamp_str, device_id)
            )
        else:
            cursor.execute(
                "SELECT id FROM crdt_entities WHERE updated_at > ? ORDER BY updated_at",
                (timestamp_str,)
            )
        
        rows = cursor.fetchall()
        conn.close()
        
        entities = []
        for (entity_id,) in rows:
            entity = self.get_entity(entity_id)
            if entity:
                entities.append(entity)
        
        return entities
