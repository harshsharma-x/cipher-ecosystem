package com.cipher.app.data.sync

import android.content.Context
import androidx.room.*
import com.cipher.app.data.models.SyncEntity
import com.squareup.moshi.Moshi
import timber.log.Timber
import java.time.Instant

/**
 * Room database entity for local CRDT storage.
 */
@Entity(tableName = "crdt_entities")
data class CRDTEntityLocal(
    @PrimaryKey
    val id: String,
    val type: String,
    val data: String, // JSON string
    @ColumnInfo(name = "vector_clock")
    val vectorClock: String, // JSON string
    @ColumnInfo(name = "created_at")
    val createdAt: String,
    @ColumnInfo(name = "updated_at")
    val updatedAt: String,
    @ColumnInfo(name = "created_by")
    val createdBy: String,
    val tombstone: Boolean = false,
    val synced: Boolean = false
)

/**
 * Sync log entry for debugging.
 */
@Entity(tableName = "sync_log")
data class SyncLogEntry(
    @PrimaryKey(autoGenerate = true)
    val id: Int = 0,
    @ColumnInfo(name = "device_id")
    val deviceId: String,
    val operation: String,
    @ColumnInfo(name = "entity_id")
    val entityId: String?,
    val timestamp: String,
    val details: String?
)

/**
 * Data Access Object for CRDT entities.
 */
@Dao
interface CRDTEntityDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertEntity(entity: CRDTEntityLocal)
    
    @Query("SELECT * FROM crdt_entities WHERE id = :id")
    suspend fun getEntity(id: String): CRDTEntityLocal?
    
    @Query("SELECT * FROM crdt_entities WHERE tombstone = 0 ORDER BY updated_at DESC")
    suspend fun getAllEntities(): List<CRDTEntityLocal>
    
    @Query("SELECT * FROM crdt_entities WHERE type = :type AND tombstone = 0 ORDER BY updated_at DESC")
    suspend fun getEntitiesByType(type: String): List<CRDTEntityLocal>
    
    @Query("SELECT * FROM crdt_entities WHERE updated_at > :timestamp ORDER BY updated_at DESC")
    suspend fun getChangesSince(timestamp: String): List<CRDTEntityLocal>
    
    @Query("UPDATE crdt_entities SET tombstone = 1, updated_at = :timestamp WHERE id = :id")
    suspend fun deleteEntity(id: String, timestamp: String)
    
    @Query("DELETE FROM crdt_entities WHERE tombstone = 1 AND updated_at < :cutoffTime")
    suspend fun cleanupDeletedEntities(cutoffTime: String)
}

/**
 * Sync log DAO.
 */
@Dao
interface SyncLogDao {
    @Insert
    suspend fun insertLog(log: SyncLogEntry)
    
    @Query("SELECT * FROM sync_log ORDER BY id DESC LIMIT :limit")
    suspend fun getRecentLogs(limit: Int = 100): List<SyncLogEntry>
    
    @Query("DELETE FROM sync_log WHERE id < :keepId")
    suspend fun pruneOldLogs(keepId: Int)
}

/**
 * Room database for CRDT local store.
 */
@Database(
    entities = [CRDTEntityLocal::class, SyncLogEntry::class],
    version = 1,
    exportSchema = false
)
abstract class CipherDatabase : RoomDatabase() {
    abstract fun crdtEntityDao(): CRDTEntityDao
    abstract fun syncLogDao(): SyncLogDao
    
    companion object {
        @Volatile
        private var INSTANCE: CipherDatabase? = null
        
        fun getInstance(context: Context): CipherDatabase {
            return INSTANCE ?: synchronized(this) {
                Room.databaseBuilder(
                    context.applicationContext,
                    CipherDatabase::class.java,
                    "cipher_local.db"
                )
                    .fallbackToDestructiveMigration()
                    .build()
                    .also { INSTANCE = it }
            }
        }
    }
}

/**
 * Local CRDT sync engine for Android.
 */
class LocalCRDTSyncEngine(
    private val dao: CRDTEntityDao,
    private val logDao: SyncLogDao,
    private val moshi: Moshi,
    private val deviceId: String
) {
    
    suspend fun addEntity(entity: SyncEntity): Boolean {
        return try {
            val local = CRDTEntityLocal(
                id = entity.id,
                type = entity.type,
                data = moshi.adapter(Map::class.java).toJson(entity.data),
                vectorClock = moshi.adapter(Map::class.java).toJson(mapOf(deviceId to 1)),
                createdAt = entity.timestamp,
                updatedAt = entity.timestamp,
                createdBy = entity.deviceId,
                synced = false
            )
            dao.insertEntity(local)
            logDao.insertLog(SyncLogEntry(
                deviceId = deviceId,
                operation = "add",
                entityId = entity.id,
                timestamp = Instant.now().toString(),
                details = "Added ${entity.type}"
            ))
            Timber.d("Local CRDT: Added entity ${entity.id}")
            true
        } catch (e: Exception) {
            Timber.e(e, "Local CRDT: Failed to add entity")
            false
        }
    }
    
    suspend fun updateEntity(entityId: String, data: Map<String, Any>): Boolean {
        return try {
            val existing = dao.getEntity(entityId) ?: return false
            
            val updatedData = moshi.adapter(Map::class.java)
                .fromJson(existing.data)?.toMutableMap() ?: mutableMapOf()
            updatedData.putAll(data)
            
            val updated = existing.copy(
                data = moshi.adapter(Map::class.java).toJson(updatedData),
                updatedAt = Instant.now().toString(),
                synced = false
            )
            dao.insertEntity(updated)
            logDao.insertLog(SyncLogEntry(
                deviceId = deviceId,
                operation = "update",
                entityId = entityId,
                timestamp = Instant.now().toString(),
                details = "Updated"
            ))
            Timber.d("Local CRDT: Updated entity $entityId")
            true
        } catch (e: Exception) {
            Timber.e(e, "Local CRDT: Failed to update entity")
            false
        }
    }
    
    suspend fun deleteEntity(entityId: String): Boolean {
        return try {
            dao.deleteEntity(entityId, Instant.now().toString())
            logDao.insertLog(SyncLogEntry(
                deviceId = deviceId,
                operation = "delete",
                entityId = entityId,
                timestamp = Instant.now().toString(),
                details = "Deleted"
            ))
            Timber.d("Local CRDT: Deleted entity $entityId")
            true
        } catch (e: Exception) {
            Timber.e(e, "Local CRDT: Failed to delete entity")
            false
        }
    }
    
    suspend fun getAllEntities(): List<SyncEntity> {
        return try {
            dao.getAllEntities().map { local ->
                val data = moshi.adapter(Map::class.java).fromJson(local.data) ?: emptyMap()
                SyncEntity(
                    id = local.id,
                    type = local.type,
                    data = data,
                    timestamp = local.updatedAt,
                    deviceId = local.createdBy
                )
            }
        } catch (e: Exception) {
            Timber.e(e, "Local CRDT: Failed to query entities")
            emptyList()
        }
    }
    
    suspend fun getUnsyncedEntities(): List<SyncEntity> {
        return try {
            dao.getAllEntities()
                .filter { !it.synced }
                .map { local ->
                    val data = moshi.adapter(Map::class.java).fromJson(local.data) ?: emptyMap()
                    SyncEntity(
                        id = local.id,
                        type = local.type,
                        data = data,
                        timestamp = local.updatedAt,
                        deviceId = deviceId
                    )
                }
        } catch (e: Exception) {
            Timber.e(e, "Local CRDT: Failed to query unsynced entities")
            emptyList()
        }
    }
}
