package com.praxpur.ace

import java.net.URI
import java.util.Locale

/** Only official HTTPS portals are embedded in the application. */
enum class Portal(val displayName: String, val home: String, private val domains: Set<String>) {
    CHAOXING("超星学习通", "https://i.chaoxing.com/", setOf("chaoxing.com")),
    ZHIHUI("智慧树", "https://hike-teaching-center.polymas.com/stu-hike/agent-course-hike/ai-course-center",
        setOf("zhihuishu.com", "polymas.com"));

    fun accepts(raw: String?): Boolean {
        val uri = parseHttps(raw) ?: return false
        val host = uri.host.lowercase(Locale.ROOT)
        return domains.any { host == it || host.endsWith(".$it") }
    }

    companion object {
        fun parseHttps(raw: String?): URI? = try {
            val uri = raw?.let { URI(it) }
            uri?.takeIf {
                it.scheme.equals("https", ignoreCase = true) &&
                    it.host != null && it.rawUserInfo == null &&
                    (it.port == -1 || it.port == 443)
            }
        } catch (_: Exception) {
            null
        }
    }
}
