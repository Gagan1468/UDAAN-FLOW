package com.udaanflow.app.security

import android.app.Activity
import android.content.Context
import android.view.WindowManager
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.platform.LocalContext
import androidx.credentials.CreatePasswordRequest
import androidx.credentials.CredentialManager
import androidx.credentials.GetCredentialRequest
import androidx.credentials.GetPasswordOption
import androidx.credentials.PasswordCredential

object CredentialHelper {
    suspend fun savePasswordCredential(context: Context, email: String, password: String) {
        runCatching {
            val manager = CredentialManager.create(context)
            manager.createCredential(
                context = context,
                request = CreatePasswordRequest(id = email, password = password)
            )
        }
    }

    suspend fun getSavedPasswordCredential(context: Context): Pair<String, String>? {
        return runCatching {
            val manager = CredentialManager.create(context)
            val result = manager.getCredential(
                context = context,
                request = GetCredentialRequest(listOf(GetPasswordOption()))
            )
            val cred = result.credential as? PasswordCredential ?: return null
            cred.id to cred.password
        }.getOrNull()
    }
}

/**
 * Applies FLAG_SECURE only on genuinely sensitive screens (e.g. Security Settings,
 * Verification) without interfering with normal accessibility services.
 */
@Composable
fun SecureScreenFlag() {
    val context = LocalContext.current
    DisposableEffect(context) {
        val window = (context as? Activity)?.window
        window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        onDispose {
            window?.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
        }
    }
}
