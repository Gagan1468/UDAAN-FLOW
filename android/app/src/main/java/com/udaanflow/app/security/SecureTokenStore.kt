package com.udaanflow.app.security

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import java.util.UUID

/**
 * Hardware-backed Android Keystore storage for session tokens and the
 * application-level random device registration ID (never IMEI or MAC).
 */
class SecureTokenStore(context: Context) {
    private val masterKey = MasterKey.Builder(context)
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .build()

    private val prefs = EncryptedSharedPreferences.create(
        context,
        "udaan_flow_secure_prefs",
        masterKey,
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    fun saveAccessToken(token: String) {
        prefs.edit().putString(KEY_ACCESS_TOKEN, token).apply()
    }

    fun getAccessToken(): String? = prefs.getString(KEY_ACCESS_TOKEN, null)

    fun clearAccessToken() {
        prefs.edit().remove(KEY_ACCESS_TOKEN).apply()
    }

    fun getOrCreateDeviceRegistrationId(): String {
        val existing = prefs.getString(KEY_DEVICE_REG_ID, null)
        if (existing != null) return existing
        val created = "uf-and-${UUID.randomUUID()}"
        prefs.edit().putString(KEY_DEVICE_REG_ID, created).apply()
        return created
    }

    fun isDarkMode(): Boolean = prefs.getBoolean(KEY_DARK_MODE, false)

    fun setDarkMode(enabled: Boolean) {
        prefs.edit().putBoolean(KEY_DARK_MODE, enabled).apply()
    }

    fun saveCachedUser(id: String, fullName: String, email: String, role: String?) {
        prefs.edit()
            .putString(KEY_USER_ID, id)
            .putString(KEY_USER_NAME, fullName)
            .putString(KEY_USER_EMAIL, email)
            .putString(KEY_USER_ROLE, role ?: "STUDENT")
            .apply()
    }

    fun getCachedUser(): Triple<String, String, String>? {
        val name = prefs.getString(KEY_USER_NAME, null) ?: return null
        val email = prefs.getString(KEY_USER_EMAIL, null) ?: return null
        val role = prefs.getString(KEY_USER_ROLE, "STUDENT") ?: "STUDENT"
        return Triple(name, email, role)
    }

    fun clearCachedUser() {
        prefs.edit()
            .remove(KEY_USER_ID)
            .remove(KEY_USER_NAME)
            .remove(KEY_USER_EMAIL)
            .remove(KEY_USER_ROLE)
            .apply()
    }

    companion object {
        private const val KEY_ACCESS_TOKEN = "access_token"
        private const val KEY_DEVICE_REG_ID = "device_registration_id"
        private const val KEY_DARK_MODE = "dark_mode_enabled"
        private const val KEY_USER_ID = "cached_user_id"
        private const val KEY_USER_NAME = "cached_user_name"
        private const val KEY_USER_EMAIL = "cached_user_email"
        private const val KEY_USER_ROLE = "cached_user_role"
    }
}
