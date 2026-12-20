package com.udaanflow.app.crash

import android.content.Context
import android.os.Build
import com.udaanflow.app.BuildConfig

data class PendingErrorReport(
    val errorType: String,
    val errorMessage: String,
    val stackTrace: String,
    val screenRoute: String = ""
)

object CrashReporter {
    private const val PREF_NAME = "udaan_crash_store"
    private const val KEY_TYPE = "pending_type"
    private const val KEY_MSG = "pending_msg"
    private const val KEY_STACK = "pending_stack"

    fun installGlobalCrashHandler(context: Context) {
        val appContext = context.applicationContext
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, throwable ->
            runCatching {
                val trace = throwable.stackTraceToString().take(7500)
                val msg = throwable.message?.takeIf { it.isNotBlank() }
                    ?: throwable::class.java.simpleName
                appContext.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
                    .edit()
                    .putString(KEY_TYPE, "APP_CRASH")
                    .putString(KEY_MSG, msg.take(900))
                    .putString(KEY_STACK, "Thread: ${thread.name}\n$trace")
                    .commit()
            }
            previous?.uncaughtException(thread, throwable)
        }
    }

    fun consumePendingCrash(context: Context): PendingErrorReport? {
        val prefs = context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
        val msg = prefs.getString(KEY_MSG, null) ?: return null
        val type = prefs.getString(KEY_TYPE, "APP_CRASH") ?: "APP_CRASH"
        val stack = prefs.getString(KEY_STACK, "") ?: ""
        prefs.edit().clear().apply()
        return PendingErrorReport(
            errorType = type,
            errorMessage = msg,
            stackTrace = stack,
            screenRoute = "last_session"
        )
    }

    fun deviceModel(): String = "${Build.MANUFACTURER} ${Build.MODEL}".trim()
    fun osVersion(): String = "Android ${Build.VERSION.RELEASE} (SDK ${Build.VERSION.SDK_INT})"
    fun appVersion(): String = "${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})"
}
