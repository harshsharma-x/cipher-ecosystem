package com.cipher.app.data.database

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "messages")
data class MessageEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val messageId: String, // UUIDs from server for sync
    val content: String,
    val role: String, // "user" or "assistant"
    val deviceId: String,
    val isVoice: Boolean = false,
    val timestamp: Long, // System.currentTimeMillis()
    val isSynced: Boolean = false // False if only local, true if persisted on server
)
