package com.cipher.app.di

import android.content.Context
import com.cipher.app.data.database.CipherDatabase
import com.cipher.app.data.database.MessageDao
import com.cipher.app.data.network.CipherApiService
import com.cipher.app.data.network.HttpClientBuilder
import com.cipher.app.data.network.MoshiBuilder
import com.cipher.app.data.network.SecureTokenStorage
import com.cipher.app.features.pairing.PairingRepository
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import timber.log.Timber
import javax.inject.Singleton

/**
 * Hilt dependency injection module for the application.
 */
@Module
@InstallIn(SingletonComponent::class)
object AppModule {
    
    @Provides
    @Singleton
    fun provideSecureTokenStorage(
        @ApplicationContext context: Context
    ): SecureTokenStorage {
        Timber.d("AppModule: Providing SecureTokenStorage")
        return SecureTokenStorage(context)
    }
    
    @Provides
    @Singleton
    fun provideMoshi() = MoshiBuilder.build()
    
    @Provides
    @Singleton
    fun provideHttpClient(
        tokenStorage: SecureTokenStorage
    ) = HttpClientBuilder.build(tokenStorage, debugMode = true)
    
    @Provides
    @Singleton
    fun provideCipherApiService(
        moshi: com.squareup.moshi.Moshi,
        httpClient: okhttp3.OkHttpClient
    ): CipherApiService {
        Timber.d("AppModule: Providing CipherApiService")
        return com.cipher.app.data.network.ApiServiceFactory.create(
            baseUrl = "http://localhost:8000", // default, can be overridden
            moshi = moshi,
            httpClient = httpClient
        )
    }
    
    @Provides
    @Singleton
    fun providePairingRepository(
        apiService: CipherApiService,
        tokenStorage: SecureTokenStorage
    ): PairingRepository {
        Timber.d("AppModule: Providing PairingRepository")
        return PairingRepository(apiService, tokenStorage)
    }
    
    @Provides
    @Singleton
    fun provideWebSocketClient(
        @ApplicationContext context: Context,
        tokenStorage: SecureTokenStorage,
        moshi: com.squareup.moshi.Moshi
    ): com.cipher.app.data.network.CipherWebSocketClient {
        Timber.d("AppModule: Providing CipherWebSocketClient")
        return com.cipher.app.data.network.CipherWebSocketClient(
            context = context,
            tokenStorage = tokenStorage,
            moshi = moshi
        )
    }
    
    @Provides
    @Singleton
    fun provideCipherDatabase(
        @ApplicationContext context: Context
    ): CipherDatabase {
        Timber.d("AppModule: Providing CipherDatabase")
        return CipherDatabase.getInstance(context)
    }
    
    @Provides
    @Singleton
    fun provideMessageDao(
        database: CipherDatabase
    ): MessageDao {
        Timber.d("AppModule: Providing MessageDao")
        return database.messageDao()
    }
}
