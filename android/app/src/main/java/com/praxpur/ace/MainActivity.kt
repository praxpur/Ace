package com.praxpur.ace

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.net.http.SslError
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowManager
import android.webkit.CookieManager
import android.webkit.RenderProcessGoneDetail
import android.webkit.SslErrorHandler
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebStorage
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import kotlin.math.max

/** Native, account-neutral shell around the official course portals. */
class MainActivity : Activity() {
    private lateinit var root: FrameLayout
    private lateinit var column: LinearLayout
    private lateinit var body: FrameLayout
    private lateinit var status: TextView
    private lateinit var progress: ProgressBar
    private lateinit var cxTab: Button
    private lateinit var zhTab: Button
    private lateinit var backButton: Button
    private lateinit var refreshButton: Button
    private var portal = Portal.CHAOXING
    private var web: WebView? = null
    private var failedLoad = false
    private var fullscreen: View? = null
    private var fullscreenCallback: WebChromeClient.CustomViewCallback? = null

    private fun dp(n: Int) = (n * resources.displayMetrics.density + 0.5).toInt()
    private fun color(id: Int) = getColor(id)
    private fun box(fill: Int, radius: Int = 12, stroke: Int? = null) = GradientDrawable().apply {
        setColor(fill)
        cornerRadius = dp(radius).toFloat()
        if (stroke != null) setStroke(dp(1), stroke)
    }
    private fun text(value: String, size: Float, tint: Int = R.color.ace_text, bold: Boolean = false) =
        TextView(this).apply {
            this.text = value
            textSize = size
            setTextColor(color(tint))
            if (bold) setTypeface(typeface, Typeface.BOLD)
        }
    private fun button(label: String, solid: Boolean = false, action: () -> Unit) =
        Button(this).apply {
            text = label
            textSize = 13f
            isAllCaps = false
            minHeight = dp(48)
            minimumWidth = 0
            setPadding(dp(8), 0, dp(8), 0)
            background = box(color(if (solid) R.color.ace_primary else R.color.ace_surface), 10,
                if (solid) null else color(R.color.ace_border))
            setTextColor(color(if (solid) R.color.ace_on_primary else R.color.ace_text))
            setOnClickListener { action() }
        }
    private fun row() = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
    }
    private fun addWeighted(row: LinearLayout, view: View, spacing: Int = 5) {
        val lp = LinearLayout.LayoutParams(0, dp(48), 1f)
        lp.marginStart = dp(spacing)
        lp.marginEnd = dp(spacing)
        row.addView(view, lp)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val stored = getPreferences(MODE_PRIVATE).getString("portal", null)
        portal = Portal.entries.firstOrNull { it.name == stored } ?: Portal.CHAOXING
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
        root = FrameLayout(this).apply { setBackgroundColor(color(R.color.ace_page)) }
        root.setOnApplyWindowInsetsListener { view, insets ->
            if (Build.VERSION.SDK_INT >= 30) {
                val bars = insets.getInsets(WindowInsets.Type.systemBars())
                val ime = insets.getInsets(WindowInsets.Type.ime())
                view.setPadding(bars.left, bars.top, bars.right, max(bars.bottom, ime.bottom))
            } else {
                @Suppress("DEPRECATION")
                view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                    insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            }
            insets
        }
        setContentView(root)
        column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(14), dp(14), dp(10))
        }
        root.addView(column, FrameLayout.LayoutParams(-1, -1))
        val header = row().apply { setPadding(dp(3), dp(2), dp(3), dp(12)) }
        val logo = ImageView(this).apply {
            setImageResource(R.drawable.ic_ace)
            contentDescription = "Ace"
        }
        header.addView(logo, LinearLayout.LayoutParams(dp(46), dp(46)))
        val titles = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(11), 0, 0, 0)
            addView(text("分刷酱 · Ace", 21f, bold = true))
            addView(text("双平台学习工作台  /  ANDROID", 11f, R.color.ace_secondary))
        }
        header.addView(titles, LinearLayout.LayoutParams(0, -2, 1f))
        header.addView(text("预览版", 11f, R.color.ace_secondary))
        column.addView(header, LinearLayout.LayoutParams(-1, -2))

        val tabs = row().apply {
            background = box(color(R.color.ace_surface), 14, color(R.color.ace_border))
            setPadding(dp(4), dp(4), dp(4), dp(4))
        }
        cxTab = button("超星学习通") { switchPortal(Portal.CHAOXING) }.apply { id = R.id.platform_chaoxing }
        zhTab = button("智慧树") { switchPortal(Portal.ZHIHUI) }.apply { id = R.id.platform_zhihui }
        addWeighted(tabs, cxTab)
        addWeighted(tabs, zhTab)
        column.addView(tabs, LinearLayout.LayoutParams(-1, -2))

        val nav = row().apply { setPadding(0, dp(8), 0, dp(2)) }
        backButton = button("返回") { goBackOrHome() }
        refreshButton = button("刷新") { web?.reload() }
        addWeighted(nav, backButton, 3)
        addWeighted(nav, button("课程首页") { openPortal() }, 3)
        addWeighted(nav, refreshButton, 3)
        addWeighted(nav, button("浏览器") { openExternal(portal.home) }, 3)
        column.addView(nav, LinearLayout.LayoutParams(-1, -2))

        status = text("", 12f, R.color.ace_secondary).apply {
            id = R.id.status_text
            setPadding(dp(8), dp(6), dp(8), dp(6))
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }
        column.addView(status, LinearLayout.LayoutParams(-1, -2))
        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            progressTintList = ColorStateList.valueOf(color(R.color.ace_primary))
            visibility = View.INVISIBLE
        }
        column.addView(progress, LinearLayout.LayoutParams(-1, dp(3)))
        body = FrameLayout(this).apply {
            background = box(color(R.color.ace_surface), 12, color(R.color.ace_border))
            clipToOutline = true
        }
        column.addView(body, LinearLayout.LayoutParams(-1, 0, 1f))
        updateTabs()
        showHome()
        root.requestApplyInsets()
    }

    private fun updateTabs() {
        listOf(cxTab to Portal.CHAOXING, zhTab to Portal.ZHIHUI).forEach { (tab, target) ->
            val selected = portal == target
            tab.isSelected = selected
            tab.background = box(color(if (selected) R.color.ace_selected else R.color.ace_surface), 10)
            tab.setTextColor(color(if (selected) R.color.ace_on_selected else R.color.ace_secondary))
        }
    }

    private fun switchPortal(target: Portal) {
        if (target == portal) return
        closeBrowser()
        portal = target
        getPreferences(MODE_PRIVATE).edit().putString("portal", portal.name).apply()
        updateTabs()
        showHome()
    }

    private fun showHome() {
        failedLoad = false
        body.removeAllViews()
        backButton.isEnabled = false
        refreshButton.isEnabled = false
        progress.visibility = View.INVISIBLE
        setStatus("已选择 ${portal.displayName} · 等待连接")
        val scroll = ScrollView(this)
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(24), dp(18), dp(18))
        }
        content.addView(text("课程与学习进度", 23f, bold = true))
        val summary = text("${portal.displayName} · 官方学习空间", 15f, R.color.ace_secondary).apply {
            id = R.id.portal_summary
            setPadding(0, dp(8), 0, dp(16))
        }
        content.addView(summary)
        content.addView(text("通过官方网页登录，进入课程、章节及平台提供的学习进度页面。", 15f))
        val open = button("进入${portal.displayName}", solid = true) { openPortal() }.apply { id = R.id.portal_open }
        content.addView(open, LinearLayout.LayoutParams(-1, dp(52)).apply { topMargin = dp(20) })
        content.addView(text("登录安全", 15f, bold = true).apply { setPadding(0, dp(26), 0, dp(5)) })
        content.addView(text("密码、验证码和协议由平台原生页面处理。Ace 不读取账号密码、不修改学习记录，也不自动登录。", 13f, R.color.ace_secondary))
        content.addView(button("清除本应用登录数据") { confirmClear() },
            LinearLayout.LayoutParams(-1, dp(48)).apply { topMargin = dp(16) })
        content.addView(text("预览版 · 不需要连接电脑。若网页要求官方应用或校内认证，可从系统浏览器继续。", 12f, R.color.ace_secondary)
            .apply { setPadding(0, dp(18), 0, 0) })
        scroll.addView(content)
        body.addView(scroll, FrameLayout.LayoutParams(-1, -1))
    }

    private fun setStatus(message: String, error: Boolean = false) {
        status.text = message
        status.setTextColor(color(if (error) R.color.ace_error else R.color.ace_secondary))
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun openPortal() {
        if (!portal.accepts(portal.home)) {
            setStatus("无法打开未知入口。", true)
            return
        }
        if (web == null) {
            body.removeAllViews()
            val currentPortal = portal
            val view = WebView(this).apply {
                id = R.id.portal_webview
                settings.apply {
                    javaScriptEnabled = true
                    domStorageEnabled = true
                    allowFileAccess = false
                    allowContentAccess = false
                    mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
                    safeBrowsingEnabled = true
                    setSupportMultipleWindows(false)
                    javaScriptCanOpenWindowsAutomatically = false
                    mediaPlaybackRequiresUserGesture = true
                    useWideViewPort = true
                    loadWithOverviewMode = true
                    builtInZoomControls = true
                    displayZoomControls = false
                }
                CookieManager.getInstance().setAcceptCookie(true)
                CookieManager.getInstance().setAcceptThirdPartyCookies(this, false)
                webViewClient = portalClient(currentPortal)
                webChromeClient = portalChrome()
            }
            web = view
            view.resumeTimers()
            body.addView(view, FrameLayout.LayoutParams(-1, -1))
        }
        web?.loadUrl(portal.home)
        backButton.isEnabled = true
        refreshButton.isEnabled = true
    }

    private fun portalClient(active: Portal) = object : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            if (!request.isForMainFrame) return false
            val url = request.url.toString()
            if (active.accepts(url)) return false
            // Never load external or non-HTTPS destinations inside an authenticated WebView.
            offerExternal(url)
            return true
        }

        override fun onPageStarted(view: WebView, url: String?, favicon: android.graphics.Bitmap?) {
            failedLoad = false
            if (!active.accepts(url)) {
                failedLoad = true
                view.stopLoading()
                setStatus("已阻止非官方 HTTPS 页面。", true)
                return
            }
            progress.visibility = View.VISIBLE
            setStatus("正在连接 ${Portal.parseHttps(url)?.host.orEmpty()}…")
        }

        override fun onPageFinished(view: WebView, url: String?) {
            CookieManager.getInstance().flush()
            progress.visibility = View.INVISIBLE
            if (!failedLoad && active.accepts(url)) {
                setStatus("${Portal.parseHttps(url)?.host.orEmpty()} · 官方页面")
            }
        }

        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
            if (request.isForMainFrame) {
                failedLoad = true
                progress.visibility = View.INVISIBLE
                setStatus("页面无法加载，请检查网络或手动刷新。", true)
            }
        }

        override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, response: WebResourceResponse) {
            if (request.isForMainFrame) {
                failedLoad = true
                setStatus("平台返回 HTTP ${response.statusCode}，请查看页面提示。", true)
            }
        }

        override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
            handler.cancel()
            failedLoad = true
            progress.visibility = View.INVISIBLE
            setStatus("连接证书验证失败，已终止请求。", true)
        }

        override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
            if (web === view) {
                hideFullscreen()
                web = null
                (view.parent as? ViewGroup)?.removeView(view)
                view.destroy()
                showHome()
                setStatus("系统 WebView 已停止，可重新连接。", true)
            }
            return true
        }
    }

    private fun portalChrome() = object : WebChromeClient() {
        override fun onProgressChanged(view: WebView, value: Int) {
            if (web === view) {
                progress.progress = value
                progress.visibility = if (value < 100 && !failedLoad) View.VISIBLE else View.INVISIBLE
            }
        }

        override fun onShowCustomView(view: View, callback: CustomViewCallback) {
            if (fullscreen != null) { callback.onCustomViewHidden(); return }
            fullscreen = view
            fullscreenCallback = callback
            root.addView(view, FrameLayout.LayoutParams(-1, -1))
            view.setBackgroundColor(Color.BLACK)
            column.visibility = View.INVISIBLE
        }

        override fun onHideCustomView() = hideFullscreen()
    }

    private fun hideFullscreen() {
        fullscreen?.let { root.removeView(it) }
        fullscreen = null
        val callback = fullscreenCallback
        fullscreenCallback = null
        callback?.onCustomViewHidden()
        if (::column.isInitialized) column.visibility = View.VISIBLE
    }

    private fun offerExternal(url: String) {
        val uri = Portal.parseHttps(url)
        if (uri == null) {
            setStatus("不支持该链接类型；请使用官方页面。", true)
            return
        }
        if (isFinishing) return
        AlertDialog.Builder(this)
            .setTitle("在系统浏览器打开？")
            .setMessage("页面将前往 ${uri.host}。离开官方站点后，Ace 的登录会话不会自动传递。")
            .setNegativeButton("取消", null)
            .setPositiveButton("打开") { _, _ -> openExternal(url) }
            .show()
    }

    private fun openExternal(raw: String) {
        if (Portal.parseHttps(raw) == null) {
            setStatus("已阻止不安全的链接。", true); return
        }
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(raw)).apply { addCategory(Intent.CATEGORY_BROWSABLE) })
        } catch (_: android.content.ActivityNotFoundException) {
            setStatus("没有可打开 HTTPS 网页的系统浏览器。", true)
        }
    }

    private fun confirmClear() {
        AlertDialog.Builder(this).setTitle("清除 Ace 登录数据")
            .setMessage("将清除本应用中超星和智慧树的网页 Cookie 与站点数据；不会清除系统浏览器的数据。")
            .setNegativeButton("取消", null).setPositiveButton("清除") { _, _ ->
                closeBrowser()
                CookieManager.getInstance().removeAllCookies {
                    CookieManager.getInstance().flush()
                    WebStorage.getInstance().deleteAllData()
                    showHome()
                    setStatus("本应用登录数据已清除。")
                }
            }.show()
    }

    private fun closeBrowser() {
        hideFullscreen()
        val view = web ?: return
        web = null
        view.stopLoading()
        (view.parent as? ViewGroup)?.removeView(view)
        view.destroy()
    }

    private fun goBackOrHome() {
        if (fullscreen != null) { hideFullscreen(); return }
        val view = web
        if (view != null && view.canGoBack()) view.goBack()
        else if (view != null) { closeBrowser(); showHome() }
    }

    @Deprecated("Android back navigation handled by the current page first")
    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        if (fullscreen != null || web != null) goBackOrHome() else super.onBackPressed()
    }

    override fun onResume() {
        super.onResume()
        web?.resumeTimers()
        web?.onResume()
    }

    override fun onPause() {
        hideFullscreen()
        web?.onPause()
        web?.pauseTimers()
        CookieManager.getInstance().flush()
        super.onPause()
    }

    override fun onDestroy() {
        closeBrowser()
        super.onDestroy()
    }
}
