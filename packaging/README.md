# 打包资源

本目录只存放 Windows 打包相关资源与脚本，运行时业务资源位于根目录 `resource/`。

| 文件 | 用途 |
|---|---|
| `assets/logo.svg` | 应用图标的矢量母版（书页、播放符号与书签） |
| `assets/logo.png` | 1024×1024 图标位图母版 |
| `assets/app.ico` | 写入 exe 的多尺寸图标（16/24/32/48/64/128/256） |
| `assets/logo_preview.png` | 各尺寸图标检查图，由脚本生成，不参与打包 |
| `build_logo_ico.py` | 从矢量定义重新生成上述图标资源 |
| `version_info.txt` | 写入 exe 的 Windows 版本信息 |
| `使用说明.txt` | 随发布包分发的用户说明模板 |
| `AceInstaller.iss` | Inno Setup 6 安装程序配置 |

## 重新生成图标

在项目根目录执行：

```bash
python packaging/build_logo_ico.py
```

## 构建 Windows 客户端

先构建前端，再使用根目录的 PyInstaller 配置打包：

```bash
cd frontend
npm ci
npm run build
cd ..
pyinstaller --noconfirm --clean Fenshuajiang.spec
# 需要安装 Inno Setup 6；传入与 pyproject.toml 一致的版本号
iscc /DAppVersion=0.3.3 packaging/AceInstaller.iss
```

`Fenshuajiang.spec` 使用相对路径引用本目录的 `assets/app.ico` 和 `version_info.txt`，因此打包命令需在项目根目录执行。

公开发布包不包含 `gui_config.json`、`cookies.txt`、`.state/` 或运行日志。通过 `v*` 标签触发 GitHub Actions 时，CI 会构建前端、运行 Python 检查、生成 `dist/Ace-<版本>-windows-x64-setup.exe` 及其 SHA-256 校验文件，并在独立临时目录验证安装和卸载。安装默认限当前用户，保留运行期间创建的配置和登录状态。包内仅保留 Playwright 控制程序，不包含 Chromium；运行时使用本机 Edge 或 Chrome。

公开版本以 `pyproject.toml` 的版本号为准，同步关于窗口、使用说明及 EXE 版本信息。每次新发版在 `docs/releases/v<版本>.md` 记录面向用户的改动；标签必须与包版本一致。
