package com.cipher.app.data.database

import androidx.room.Dao
import androidx.room.Delete
import androidx.room.Insert
import androidx.room.Query
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

@Dao
interface MessageDao {
    
    /**
     * Insert a new message
     */
    @Insert
    suspend fun insertMessage(message: MessageEntity): Long
    
    /**
     * Insert multiple messages (batch operation)
     */
    @Insert
    suspend fun insertMessages(messages: List<MessageEntity>)
    
    /**
     * Update an existing message (e.g., mark as synced)
     */
    @Update
    suspend fun updateMessage(message: MessageEntity)
    
    /**
     * Delete a message
     */
    @Delete
    suspend fun deleteMessage(message: MessageEntity)
    
    /**
     * Get all messages ordered by timestamp (ascending)
     */
    @Query("SELECT * FROM messages ORDER BY timestamp ASC")
    fun getAllMessages(): Flow<List<MessageEntity>>
    
    /**
     * Get messages paginated by limit and offset
     */
    @Query("SELECT * FROM messages ORDER BY timestamp DESC LIMIT :limit OFFSET :offset")
    suspend fun getMessagesPaginated(limit: Int, offset: Int): List<MessageEntity>
    
    /**
     * Get recent messages (last N messages)
     */
    @Query("SELECT * FROM messages ORDER BY timestamp DESC LIMIT :count")
    suspend fun getRecentMessages(count: Int): List<MessageEntity>
    
    /**
     * Get all unsynced messages (for when connection restored)
     */
    @Query("SELECT * FROM messages WHERE isSynced = 0 ORDER BY timestamp ASC")
    suspend fun getUnsyncedMessages(): List<MessageEntity>
    
    /**
     * Mark all messages as synced
     */
    @Query("UPDATE messages SET isSynced = 1")
    suspend fun markAllAsSynced()
    
    /**
     * Mark specific messages as synced by IDs
     */
    @Query("UPDATE messages SET isSynced = 1 WHERE messageId IN (:messageIds)")
    suspend fun markAsSynced(messageIds: List<String>)
    
    /**
     * Get message count
     */
    @Query("SELECT COUNT(*) FROM messages")
    suspend fun getMessageCount(): Int
    
    /**
     * Get messages by timestamp range
     */
    @Query("SELECT * FROM messages WHERE timestamp BETWEEN :startTime AND :endTime ORDER BY timestamp ASC")
    suspend fun getMessagesByTimeRange(startTime: Long, endTime: Long): List<MessageEntity>
    
    /**
     * Clear all messages (e.g., on logout)
     */
    @Query("DELETE FROM messages")
    suspend fun clearAllMessages()
    
    /**
     * Get messages by role (user or assistant)
     */
    @Query("SELECT * FROM messages WHERE role = :role ORDER BY timestamp ASC")
    suspend fun getMessagesByRole(role: String): List<MessageEntity>
    
    /**
     * Get voice messages only
     */
    @Query("SELECT * FROM messages WHERE isVoice = 1 ORDER BY timestamp DESC LIMIT :count")
    suspend fun getVoiceMessages(count: Int = 10): List<MessageEntity>
}
