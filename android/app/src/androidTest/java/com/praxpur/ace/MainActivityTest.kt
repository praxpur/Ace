package com.praxpur.ace

import android.widget.Button
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

/** Local native-screen test, no real accounts, pages or network. */
@RunWith(AndroidJUnit4::class)
class MainActivityTest {
    @Test fun canSwitchBothPlatformsWithoutLoadingAnyWebPage() {
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            scenario.onActivity { activity ->
                activity.findViewById<Button>(R.id.platform_chaoxing).performClick()
                assertTrue(activity.findViewById<TextView>(R.id.portal_summary).text.contains("超星"))
                assertNull(activity.findViewById<android.webkit.WebView>(R.id.portal_webview))
                activity.findViewById<Button>(R.id.platform_zhihui).performClick()
                assertTrue(activity.findViewById<TextView>(R.id.portal_summary).text.contains("智慧树"))
                assertTrue(activity.findViewById<Button>(R.id.portal_open).text.contains("智慧树"))
                assertNull(activity.findViewById<android.webkit.WebView>(R.id.portal_webview))
                activity.findViewById<Button>(R.id.platform_chaoxing).performClick()
                assertTrue(activity.findViewById<TextView>(R.id.portal_summary).text.contains("超星"))
            }
        }
    }
}
