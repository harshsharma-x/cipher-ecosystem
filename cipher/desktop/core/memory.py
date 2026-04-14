"""Hybrid memory system for CIPHER using ChromaDB + YAML."""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import yaml
from loguru import logger
import chromadb
from chromadb.config import Settings


class Memory:
    """Hybrid long-term memory (ChromaDB for vector search + YAML for structured data)."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize memory system."""
        self.config = config.get("hybrid", {})
        self.chroma_config = config.get("chromadb", {})
        self.yaml_config = config.get("yaml", {})
        
        # Initialize ChromaDB
        chroma_dir = Path(self.chroma_config.get("persist_dir", "./data/chroma"))
        chroma_dir.mkdir(parents=True, exist_ok=True)
        
        self.chroma_client = chromadb.Client(
            Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=str(chroma_dir),
                anonymized_telemetry=False,
            )
        )
        
        collection_name = self.chroma_config.get("collection_name", "cipher_memories")
        self.collection = self.chroma_client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Initialize YAML storage
        yaml_dir = Path(self.yaml_config.get("profile_path", "./data")).parent
        yaml_dir.mkdir(parents=True, exist_ok=True)
        
        self.profile_path = Path(self.yaml_config.get("profile_path", "./data/user_profile.yaml"))
        self.history_path = Path(self.yaml_config.get("history_path", "./data/conversation_history.yaml"))
        
        # Ensure files exist
        if not self.profile_path.exists():
            self._init_profile()
        if not self.history_path.exists():
            self._init_history()
        
        logger.info("Memory system initialized")
    
    def _init_profile(self) -> None:
        """Initialize user profile YAML."""
        profile = {
            "user": {
                "name": "Sir",
                "timezone": "UTC",
                "created_at": datetime.now().isoformat(),
            },
            "preferences": {
                "voice_enabled": False,
                "auto_execute_simple": False,
            },
            "context": {
                "current_project": None,
                "recent_files": [],
            },
            "patterns": {
                "trading_hours": {"start": "09:30", "end": "16:00"},
                "work_hours": {"start": "09:00", "end": "17:00"},
            },
        }
        self._save_yaml(self.profile_path, profile)
    
    def _init_history(self) -> None:
        """Initialize conversation history YAML."""
        history = {
            "conversations": [],
            "last_updated": datetime.now().isoformat(),
        }
        self._save_yaml(self.history_path, history)
    
    @staticmethod
    def _save_yaml(path: Path, data: Dict[str, Any]) -> None:
        """Save data to YAML file."""
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def _load_yaml(path: Path) -> Dict[str, Any]:
        """Load data from YAML file."""
        if not path.exists():
            return {}
        with open(path, "r") as f:
            return yaml.safe_load(f) or {}
    
    def add_memory(self, content: str, metadata: Dict[str, Any]) -> None:
        """Add a memory to ChromaDB."""
        doc_id = metadata.get("id", f"mem_{datetime.now().timestamp()}")
        self.collection.add(
            ids=[doc_id],
            documents=[content],
            metadatas=[metadata],
        )
        logger.debug(f"Memory added: {doc_id}")
    
    def search_memories(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search memories using semantic similarity."""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
            )
            
            memories = []
            if results["documents"]:
                for i, doc in enumerate(results["documents"][0]):
                    memories.append({
                        "content": doc,
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "distance": results["distances"][0][i] if results["distances"] else 0,
                    })
            return memories
        except Exception as e:
            logger.error(f"Memory search failed: {e}")
            return []
    
    def get_user_profile(self) -> Dict[str, Any]:
        """Load user profile."""
        return self._load_yaml(self.profile_path)
    
    def update_user_profile(self, updates: Dict[str, Any]) -> None:
        """Update user profile."""
        profile = self.get_user_profile()
        self._deep_merge(profile, updates)
        self._save_yaml(self.profile_path, profile)
    
    def get_conversation_history(self) -> List[Dict[str, Any]]:
        """Get conversation history."""
        data = self._load_yaml(self.history_path)
        return data.get("conversations", [])
    
    def append_conversation(self, role: str, content: str) -> None:
        """Append a turn to conversation history."""
        data = self._load_yaml(self.history_path)
        data["conversations"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
        data["last_updated"] = datetime.now().isoformat()
        
        # Keep only last 100 turns in YAML (for readability)
        if len(data["conversations"]) > 100:
            data["conversations"] = data["conversations"][-100:]
        
        self._save_yaml(self.history_path, data)
    
    @staticmethod
    def _deep_merge(target: dict, source: dict) -> None:
        """Deep merge source dict into target dict."""
        for key, value in source.items():
            if isinstance(value, dict) and key in target and isinstance(target[key], dict):
                Memory._deep_merge(target[key], value)
            else:
                target[key] = value
    
    def get_recent_context(self, num_turns: int = 20) -> List[Dict[str, Any]]:
        """Get recent conversation turns for context."""
        history = self.get_conversation_history()
        return history[-num_turns:] if history else []


class ShortTermMemory:
    """Short-term memory buffer for current conversation."""
    
    def __init__(self, max_turns: int = 20):
        self.max_turns = max_turns
        self.buffer: List[Dict[str, str]] = []
    
    def add(self, role: str, content: str) -> None:
        """Add a turn to the buffer."""
        self.buffer.append({"role": role, "content": content})
        
        # Maintain max size
        if len(self.buffer) > self.max_turns:
            self.buffer.pop(0)
    
    def get_buffer(self) -> List[Dict[str, str]]:
        """Get full buffer."""
        return self.buffer.copy()
    
    def clear(self) -> None:
        """Clear the buffer."""
        self.buffer.clear()
