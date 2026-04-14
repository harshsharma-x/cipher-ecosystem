package com.cipher.app

import android.app.Application
import dagger.hilt.android.HiltAndroidApp
import timber.log.Timber

/**
 * Main application class for the CIPHER Android app.
 */
@HiltAndroidApp
class CipherApplication : Application() {
    
    override fun onCreate() {
        super.onCreate()
        
        // Initialize Timber logging
        if (Timber.treeCount() == 0) {
            Timber.plant(Timber.DebugTree())
        }
        
        Timber.d("CipherApplication: App initialized")
    }
}
