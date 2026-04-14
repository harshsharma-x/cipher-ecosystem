package com.cipher.app.data.network

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.squareup.moshi.Moshi
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import timber.log.Timber
import java.util.concurrent.TimeUnit

/**
 * Secure token storage using EncryptedSharedPreferences.
 */
class SecureTokenStorage(context: Context) {
    private val masterKey = MasterKey.Builder(context)
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .build()
    
    private val sharedPreferences = EncryptedSharedPreferences.create(
        context,
        "cipher_secure",
        masterKey,
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )
    
    fun saveToken(token: String) {
        sharedPreferences.edit().putString("jwt_token", token).apply()
        Timber.d("Token saved securely")
    }
    
    fun getToken(): String? = sharedPreferences.getString("jwt_token", null)
    
    fun clearToken() {
        sharedPreferences.edit().remove("jwt_token").apply()
        Timber.d("Token cleared")
    }
    
    fun saveDeviceId(deviceId: String) {
        sharedPreferences.edit().putString("device_id", deviceId).apply()
    }
    
    fun getDeviceId(): String? = sharedPreferences.getString("device_id", null)
    
    fun saveServerUrl(url: String) {
        sharedPreferences.edit().putString("server_url", url).apply()
    }
    
    fun getServerUrl(): String? = sharedPreferences.getString("server_url", null)
}

/**
 * HTTP Client builder with JWT auth support.
 */
object HttpClientBuilder {
    fun build(tokenStorage: SecureTokenStorage, debugMode: Boolean = false): OkHttpClient {
        val clientBuilder = OkHttpClient.Builder()
            .connectTimeout(30, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .writeTimeout(30, TimeUnit.SECONDS)
            .addInterceptor(JwtInterceptor(tokenStorage))
        
        if (debugMode) {
            val loggingInterceptor = HttpLoggingInterceptor { message ->
                Timber.d("OkHttp: $message")
            }
            loggingInterceptor.level = HttpLoggingInterceptor.Level.BODY
            clientBuilder.addInterceptor(loggingInterceptor)
        }
        
        return clientBuilder.build()
    }
}

/**
 * Interceptor to add JWT token to requests.
 */
class JwtInterceptor(private val tokenStorage: SecureTokenStorage) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): okhttp3.Response {
        val originalRequest = chain.request()
        
        val token = tokenStorage.getToken()
        if (token != null) {
            val authenticatedRequest = originalRequest.newBuilder()
                .header("Authorization", "Bearer $token")
                .build()
            return chain.proceed(authenticatedRequest)
        }
        
        return chain.proceed(originalRequest)
    }
}

/**
 * Moshi JSON adapter for type-safe serialization.
 */
object MoshiBuilder {
    fun build(): Moshi {
        return Moshi.Builder()
            .build()
    }
}
