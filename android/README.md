# 分刷酱 · Ace Android 0.1.0 预览版

独立于桌面程序运行的双平台学习工作台：超星学习通和智慧树。原生 Kotlin 界面沿用 Ace 的图标和浅/深色配色，使用系统 Android WebView 展示平台官方课程空间。

## 当前功能

- 两个平台的独立入口与官方网页登录，手动完成平台验证码或其他验证。
- 访问官方课程、章节与由平台展示的学习进度；不自行推算或修改学习记录。
- 平台切换、返回、重新加载、系统浏览器入口、原生视频全屏界面。退出页面后由系统管理 WebView，会话数据仅保存在本应用。
- HTTPS 官方域名校验，不读取或导出密码、Cookie；关闭明文连接及文件访问，不为网页注入本地原生接口。外部站点需用户明确选择在系统浏览器打开。
- 支持手动清除本应用两个平台的登录数据，不影响系统浏览器。

这是独立的移动端预览版，**不是桌面 Ace 的全功能移植**，不含自动签到、答题、刷课或后台自动播放。部分学校认证或平台功能若限制嵌入式网页，需使用平台官方应用或系统浏览器。真实课程账号尚未验收。

## 下载与签名

Android 8.0（API 26）以上。发布的 `Ace-Android-0.1.0-preview.apk` 是调试签名的预览版，包名为 `com.praxpur.ace.preview`。CI 的临时签名可能随构建变化；不要把它当作稳定升级渠道。正式版会使用独立正式包名与固定发布签名，不能直接覆盖这个预览版。请从本仓库官方发布页面下载，并核对 SHA256。

## 开发构建

推荐 Android Studio 打开 `android/`，JDK 17、Android API 35、Gradle 8.9。

```bash
gradle -p android :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
gradle -p android :app:connectedDebugAndroidTest
```

CI 运行域名策略单元测试、Lint、真机模拟器原生界面烟雾测试和 APK 签名校验。Android 发布独立使用 `android-v*` 标签，不会覆盖 Windows 稳定版本。

源代码属于 Ace 主仓库，沿用 GPL-3.0 许可。非超星或智慧树官方应用；课程学习应遵守平台和学校的规范。
