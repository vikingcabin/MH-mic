# MH-mic

把 **谷歌 Chromecast 遥控器（Chromecast Voice Remote）** 变成 Windows 上的无线麦克风与可编程按键设备的桌面工具。

遥控器按一下就能说话，语音直接落到当前光标所在的任意输入框里——不需要切窗口、不需要复制粘贴、不需要第三方输入法配合。

**当前版本：1.2.0** · 平台：Windows 10 1809+ / Windows 11（x64）· 许可：GPL-3.0-only

> [!WARNING]
> ### 游戏反作弊软件可能限制模拟按键，存在封号风险。请遵守游戏规则。
>
> 本程序通过 Windows 的模拟按键（SendInput，合成输入事件）与 HID 事件注入来实现语音触发和按键映射。部分游戏的反作弊系统会把这类输入判定为异常操作，可能导致账号被限制或封禁。
>
> - 请勿在禁止第三方输入工具或宏的联机游戏中使用本程序；
> - 请遵守你所使用游戏的用户协议与反作弊规则；
> - 由此产生的一切后果由使用者自行承担，本项目不提供任何规避检测的手段。

---

## 一、功能概览

| 能力 | 说明 |
|---|---|
| 语音输入 | 按遥控器麦克风键开始说话，再按一次结束，文字经 Chatterfly 等语音程序写进当前焦点输入框 |
| 应用自带语音 | 豆包电脑版、WorkBuddy、Codex 可直接唤起，前提是把系统默认麦克风输入设为 `CABLE Output` |
| 按键映射 | 遥控器按键可映射为键盘动作或唤起指定程序，可在「按键」页测试与自定义 |
| 逐应用映射 | 同一套遥控器，可按当前前台程序套用不同的按键配置：全局一套，某个程序单独覆盖，切走自动回落 |
| 设备范围 | 仅谷歌 Chromecast 遥控器；DJI Mic 2 作为 USB / 蓝牙音频麦克风可用 |
| 数据位置 | 设置、按键映射、日志与缓存统一在 `%LOCALAPPDATA%\MH-mic`，不在程序目录 |
| 更新方式 | 不提供在线更新，从发布页下载新版整包，解压即用 |
| 许可 | GPL-3.0-only，随包附完整许可证与版权声明 |

---

## 二、技术架构

```
遥控器（BLE）
   │
   ├─ ATVV 语音通道 ──→ WinRT GATT ──→ ADPCM 解码 ──→ VB-Cable（虚拟声卡）
   │                                                        │
   │                                                        ↓
   │                                              Chatterfly 等语音程序
   │                                                        │
   │                                              ← 识别结果写回焦点输入框
   │
   └─ HID 按键通道 ──→ Raw Input / ATT 报告 ──→ 按键映射 ──→ 模拟按键
                                                              │
                                                              ↓
                                                   唤起语音程序 / 执行动作
```

关键模块：

| 模块 | 职责 |
|---|---|
| `ble_transport_winrt.py` | WinRT BLE 连接、GATT 服务发现、ATVV 握手 |
| `bridge_input_sources.py` | 按键来源统一抽象（HID 报告 / Raw Input / ATT） |
| `chatterfly_control_windows.py` | 通过 `WM_COPYDATA (0x4A)` 向 Chatterfly 语音组件发 start/stop |
| `vb_cable_bundle.py` | VB-Cable 驱动包的哈希校验、解压、UAC 提权安装 |
| `product_identity.py` | 产品命名与版本的唯一真相源 |
| `device_catalog.py` | `device-profiles/*.json` 的严格加载器（展示元数据，不是驱动注册表） |
| `foreground_app.py` | 前台应用识别（`QueryFullProcessImageNameW`、UWP 反查、排除自身进程） |
| `app_bindings.py` | 逐应用按键覆盖表存储（增量补丁、严格校验、原子写） |
| `bridge_apps.py` | 运行时生效表解析（前台命中后合并全局、mtime 热重载、手势内记忆化） |
| `settings_app_mapping.py` | 设置侧「映射对象」模型（视图合并、添加/切换/开关/删除/恢复、补丁回写） |
| `qt_settings_app.py` | Qt Quick 设置界面与 QML 桥接 |

语音唤起快捷键默认 `Right Alt + 0`，可与 Chatterfly 或任意输入法对齐。

---

## 三、关键实现说明

> 1–5 项是 1.0.1 打下的底子，第 6 项是 1.0.2 的界面收口，第 7 项是 1.0.3 的支持页清理，第 8 项是 1.0.4 的更新入口改向，第 9 项是 1.0.5 的数据目录独立与随包说明，第 10 项是 1.0.6 的应用自带语音修复与界面适配，第 11 项是 1.1.0 的支持页版权与免责声明，第 12 项是 1.1.1 的权限助手文件名修复，第 13 项是 1.1.3 的日志开关即时停止，第 14 项是 1.1.4 的显示名改名与教程页回归，第 15 项是 1.2.0 的按键映射按前台应用区分。

### 1. 产品身份与命名的单一来源

`product_identity.py` 是全套命名的唯一真相源（single source of truth）：Python、PyInstaller spec、PowerShell 脚本都从这里取值，保证窗口标题、进程名、目录名、PE 版本资源永远一致。

| 常量 | 当前值 |
|---|---|
| `DISPLAY_NAME` | `无线麦MH-mic` |
| `WINDOWS_EDITION_NAME` | `""`（不区分版式后缀） |
| `WINDOWS_PRODUCT_NAME` | `无线麦MH-mic` |
| `HID_HELPER_EXECUTABLE_NAME` | `MH-micHelper.exe` |
| `WINDOWS_INTERNAL_NAME` | `MH-mic` |
| `VERSION` | `1.2.0` |

`LEGACY_WINDOWS_EXECUTABLE_NAME = "RemoteMicRC003.exe"` **故意保留**：它的作用只是识别旧版本的历史布局（老版本运行目录是 `_internal`，新版是 `程序文件`），属于兼容逻辑，不会作为产品名出现在任何界面上。

`PREVIOUS_WINDOWS_PRODUCT_NAME = "MH-mic"` 同样只用做兼容：1.1.4 起显示名加了「无线麦」前缀，旧前缀仍要能被认成当前布局，否则上一版写下的权限助手消费者标记会被一律判为未知状态。两个前缀共用同一套「名字 + 版本号.exe」识别规则。

命名统一覆盖 **29 个文件、128 处** 文案，涵盖 Qt 界面（`main.qml`、`SupportPage.qml`、`DevicePage.qml` 等）、错误提示、日志压缩包命名、安装脚本与便携版说明。

### 2. 设备支持范围

**当前支持的设备档案**：`device-profiles/chromecast-remote.json`（谷歌 Chromecast 遥控器），以及 `device-profiles/dji-mic-2.json`（DJI Mic 2，USB / 蓝牙音频麦克风，不属于遥控器，不参与按键映射）。

默认设备档案为 `chromecast-remote`，涉及 `config.py`（默认配置、`default_key_bindings`、`_normalize_display_notes`）、`remote_layout.py`（按键顺序、显示名、默认动作、热点坐标）、`settings_ui.py`、`resources.py`（遥控器照片查找）共 **10 处** 默认参数。

**为什么保留带 `xiaomi` 字样的模块**：`xiaomi_input_reports.py` 虽然名字带小米，但它在打包版里被 `app.py` 当作通用 HID 映射与状态模块导入（`if getattr(sys, "frozen", False)` 分支），`device_profile.py` 的 `BUTTON_USAGE_IDS` 又依赖它。删这两个文件会连带炸掉谷歌遥控器的按键链路。正确做法是只裁掉**用户可见的设备支持**，而不是去改内部标识符。

界面上的「增强按键」区块本来就带 `visible: SettingsController.isRc003Device` 条件，该条件恒为假，区块自动不出现，代码无需删除。

### 3. 不提供在线更新

本程序不做在线更新。自动检查会在版本号比较、下载源、覆盖安装三处引入不可控，因此从源头关闭。

- `application_update.py` 新增 `ONLINE_UPDATE_ENABLED = False`，仓库坐标改为记录来源用途；
- `claim_daily_update_check()` 首行短路，直接返回 `False`，不写时间戳、不发网络请求；
- `settings_updates._start_application_update_check()` 首行短路，界面提示不提供在线更新、升级需重新获取本地构建。

### 4. Chatterfly 语音输入的可重复唤起

Chatterfly 配合遥控器唤起语音输入时，第一次正常，从第二次开始彻底拉不起来，日志里连一行拒绝记录都不留。排查出三处逻辑问题，逐个修正后连按三次均正常。

三处改动（完整原理与验证过程见 `CHANGELOG.md`）：

1. `STOP_SECONDS` 由 `3.0` 降为 `1.0`；
2. `start()` 里的可见性预检由「发现已有会话就拒绝启动」改为「先发一次 stop 清场再继续」；
3. `_monitor()` 的 `cleanup_pending` 分支补上 `release = True`，让 `target` 在会话收尾后真正释放。

### 5. 业务代码以 pyc 分发

业务代码全部以 `.pyc` 打进 PYZ，不启用 Cython 编译。理由：源码本身以 GPL-3.0 公开，`.pyd` 不提供实质保护；`.pyd` 绑定 cp312 + win_amd64，改一行就得重新编译、调试丢行号；而性能瓶颈全在蓝牙、窗口注入、Qt 渲染这些 IO 上，编译成机器码并不会更快。

判断方法：产物里 `程序文件\ovb_rc003\` 只有一个 `VERSION` 文件，其余 54 个 `.pyd` 全部是 `_asyncio`、`_ssl`、`_ctypes` 这类 Python 标准库自带的 C 扩展。

### 6. 界面收口（1.0.2）

**按键页的设备切换合成一个按钮。** 设备只剩 Chromecast 一款之后，按键页顶部原来的两枚分段按钮失去区分意义：第二枚取 `deviceOptions[1]`，而该数组只有一项，会渲染成一个空白块。现改为单枚通栏按钮，文案「选择遥控器」，点击弹出设备选择对话框，`objectName` 仍是 `rc003DeviceButton`，以保持焦点链（`firstFocusItem`）与键盘 Tab 顺序。

**删除「使用教程」模块。** 导航栏原有「教程」一项，点开的是一个独立窗口（`TutorialPage.qml`），并非页面堆栈里的一页；内容已不再维护，点开是空白。本次连同导航项、未读红点（`tutorialUnreadDot`）、`tutorialWindow` / `tutorialComponent` / `openTutorial()` 一并删除，键盘导航改接为「语音 → 支持」。页面索引不变（0 设备 / 1 按键 / 2 语音 / 3 支持），因为教程从来不在页面堆栈里。Python 侧的 `tutorialUnread` / `placeTutorial` / `markTutorialRead` 保留未删：QML 已不再调用，属死代码，但不影响运行，留着便于将来恢复该模块。

### 7. 支持页只留必要项（1.0.3）

支持页只保留三项：**许可证**、**项目地址**、**版权与免责声明**。QQ 群、反馈邮箱、点星链接、其他产品推广与两枚微信 / 支付宝收款二维码全部删除。

两枚二维码图片（`sponsor-wechat.png`、`sponsor-alipay.png`）是**从仓库里物理删除**的，不只是界面不显示；`ASSET_LICENSES.md` 中对应的来源记录与群图记录同步删除。改完后整个界面层只剩项目地址这一个外链。

### 8. 更新入口改向（1.0.4）

在线更新关闭之后，设备页「通用设置 → 检查更新」那个按钮会变成点了没反应的空按钮：它仍然调用 `checkForApplicationUpdate()`，而后者第一行就因 `ONLINE_UPDATE_ENABLED = False` 返回，只把底部状态条写成一句不提供在线更新。

现在这个按钮改为「打开项目」，点击调 `SettingsController.openUsageGuide()`，用系统浏览器打开 `https://github.com/vikingcabin/MH-mic`。`openUsageGuide()` 取的是 `application_update.REPOSITORY_SLUG`。同一行的「GitHub 主页」文字链接走的也是这个函数，天然一致。

Python 侧那套下载 / 安装状态机（`settings_updates.py` 约 600 行）没删，QML 已不再调用检查入口，但 `applicationUpdate*` 系列 Property 仍被 `main.qml` 的更新对话框引用，硬拆会牵动上百处绑定，收益为零。它们现在永不被触发。

### 9. 数据目录与随包说明（1.0.5）

**配置目录。** 设置、按键映射、日志、缓存统一放在 `%LOCALAPPDATA%\MH-mic`——扁平一层，不保留产品子目录。改名不是靠环境变量绕过，而是改代码，且目录名收敛到唯一来源：

| 位置 | 改动 |
|---|---|
| `config.py` 新增 `CONFIG_DIR_NAME = "MH-mic"` | 全仓唯一的目录名来源 |
| `config.py` `config_root()` | `Path(base) / APP_ID / PRODUCT_ID` → `Path(base) / CONFIG_DIR_NAME` |
| `chromecast_hid_tap_windows.py` `_symbol_cache()` | `Path(root) / "RemoteMic" / "HidSymbols"` → `Path(root) / config.CONFIG_DIR_NAME / "HidSymbols"` |
| `element_navigation_control_windows.py` `_remote_mic_quicker_state_file()` | 三段 `join("RemoteMic","RC003",…)` → `join(config.CONFIG_DIR_NAME, …)` |
| `installer/RemoteMicRC003Setup.iss`、`installer/stop-app.ps1`、`scripts/collect-device-read-report.cmd` | 数据目录参数同步改名 |
| `logging_setup.log_dir()`、`single_instance`、`device_mic_test` 等 | 一律走 `config.config_root()`，自动跟随，未改动 |

**哪些 `RemoteMic` 前缀保留。** 互斥量名（`Local\RemoteMicRC003_BridgeInstance` 等 20 余个）、命名管道（`\\.\pipe\RemoteMic.Chromecast.*`、`RemoteMic.SourceHid.*`）、窗口类名（`RemoteMicRC003RawInputWindow-*`、`RemoteMicRC003BridgeTray.*`）、计划任务名（`\RemoteMicRC003-HidTap-*`）、`LEGACY_WINDOWS_EXECUTABLE_NAME`、`%ProgramFiles%\RemoteMic\RC003\HidHelperUsersV1\<SID>` 提权助手目录——这些是进程间通信、旧安装识别与已注册计划任务用的内部标识。它们不出现在界面上，也不参与「数据存在哪」的判断。改名会让已装好的提权任务和旧实例识别同时失效，收益为零。

**迁移实操（已在本机执行）。** 停掉运行中的程序 → 把 `%LOCALAPPDATA%\RemoteMic\RC003\` 下 9 个文件（`config.json`、`key_bindings.json`、`logs\`、`key-detection\`、`updates\`、`application-exit-v3\`、`bridge-runtime-status-s1.json`、`tutorial-seen`、`.settings.lock`）复制到 `%LOCALAPPDATA%\MH-mic\`，逐文件 SHA-256 比对 0 差异 → 删除整个 `%LOCALAPPDATA%\RemoteMic` → 启动 1.0.5 确认日志写进新目录、旧目录未被重新创建。

**随包「说明与许可」。** 发行包附带一个 `说明与许可` 文件夹，按「许可证全量、手册自写、失效脚本不带」处理：

| 内容 | 处理 | 理由 |
|---|---|---|
| `LICENSE.txt`、`COPYRIGHT.txt`、`ATTRIBUTION.md` | **全量随包** | GPL-3.0 要求随二进制提供许可证副本与版权声明 |
| `THIRD_PARTY_NOTICES.md`、`THIRD_PARTY_SOURCE.md`、`THIRD_PARTY_LICENSES\`（16 套许可证） | **全量随包** | Qt/PySide6（GPL/LGPL 双授权）、Frida（LGPL）、NumPy、OpenSSL、PortAudio 等均有署名与许可证义务 |
| `ASSET_LICENSES.md` | 用当前版本 | 旧版本记录的收款码与群图已在 1.0.3 删除 |
| `使用说明.txt` | **自写 MH-mic 版** | 旧版写的是小米遥控器、在线更新与旧数据目录，已全部失效 |
| `生成接收诊断报告.cmd` | **不随包** | 内部按旧产品文件名匹配，对 MH-mic 恒失败 |

汇集动作由 `build/stage-notices.ps1` 完成：从仓库现有位置复制，缺任何一项直接报错退出，避免「少带一个也能出包」。

### 10. 应用自带语音修复与界面适配（1.0.6）

**症状。** 在「语音 → 应用自带语音」勾上「豆包」或「WorkBuddy」后按遥控器语音键毫无反应——应用自带语音不出现，Chatterfly 也不被拉起。这条路径是失败关闭的：只要判定「前台属于受支持的应用且开关为开」，就绝不回落默认语音程序。

**三个根因叠在一起。**

1. **安装路径写死。** `recognized_installation()` 用 `os.environ["ProgramFiles"]` / `os.environ["LOCALAPPDATA"]` 拼绝对路径比对，装在非系统盘必然失败；豆包新版还把层级从 `<根>\Doubao\Application\app\` 改成了 `<根>\Doubao\app\`。日志表现为 `stage:identity_rejected`。
2. **渲染器哈希过期。** `Preset` 里写死了豆包 `local_webcontents/biz/biz.pak`、WorkBuddy `resources/app.asar` 的 SHA-256，应用一更新就对不上。
3. **录音端点不是虚拟声卡。** 前两道修好后按钮能点中、应用也真的开始录音，但 `written_frames:0`、`other_active_inputs:1`——应用用的是真实麦克风，`_AppCaptureWatch.read_capture()` 只接受 `_is_cable_capture()` 认定的虚拟声卡会话，音频没有落点，全部丢弃。

**改法。**

| 文件 | 改动 |
|---|---|
| `app_voice_identity.py` | 两个分支改为**结构匹配**：校验文件名 + 父目录是否为版本号 + 祖父目录是否为 `versions` / `app` + 曾祖父目录是否为产品名；豆包同时接受带与不带 `Application` 的两种层级。删除不再需要的 `import os` |
| `app_voice_controls.py` | `DOUBAO` / `WORKBUDDY` 的 `renderer_sha256` 更新为实测当前值 |
| `qml/VoicePage.qml` | 开关行由 `Flow` 改 `RowLayout`，三个开关右侧新增提示：需把系统默认麦克风输入设为 `CABLE Output (VB-Audio Virtual Cable)` |
| `qml/main.qml` | 默认窗口高度 560 → 700 |

**安全边界没有放松。** 结构匹配放宽的只是「装在哪」，不是「是不是这个程序」：签名主体与 `ProductName` 白名单校验保持不变，`explorer.exe`、`notepad.exe` 等负例实测仍全部拒绝。

**修复前后同一次按键的日志对比：**

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 绑定状态 | `waiting` | `tracking` |
| `bound_present` | false | true |
| 活跃录音会话 | 0 | 1 |
| 非虚拟声卡输入 | 1 | 0 |
| 写入样本 | 0 | 45448 |

**窗口高度。** 原 720×560 下「语音」页的「测试验证」模块与「按住型录音期间…」提示需要滚轮才能看到。实测该页完整内容在 720×693 内即可全部显示，默认高度取 700，留 7 像素余量避免压线出滚动条。其他页面更短，底部留白，可手动缩小。

### 11. 支持页版权与免责声明（1.1.0，1.1.2 补许可入口）

「支持 → 简介」原先只有两条：许可证、项目地址。GPL-3.0 第 5 条 (d) 要求交互界面显示 *Appropriate Legal Notices*（适当的法律声明），而第 0 条对它的定义包含三件事：显示适当的版权声明、声明不提供担保、告知可按本许可证分发以及如何查看许可证副本。原界面缺版权行与无担保声明，属于实质缺口，不只是排版问题。

**改法**：编号列表保持 1、2 不动，在下方加一条细分隔线和次要色小字块：

```text
Copyright © 2026 vikingcabin
作者：GitHub 上的 vikingcabin · github.com/vikingcabin
本程序不提供任何担保，可按 GPL-3.0 分发，完整条款见「说明与许可」文件夹中的 LICENSE.txt。
```

末句里的「说明与许可」与「LICENSE.txt」是链接：点前者用资源管理器打开程序目录下的「说明与许可」文件夹，点后者直接打开该文件。编号 1 的许可行只保留「许可证：GPL-3.0-only（GNU 通用公共许可证第 3 版）。」，原先跟在后面的「完整条款见…」与本块重复，已删。链接文字用随包实际文件名 `LICENSE.txt`——仓库里是 `LICENSE.md`，`build/stage-notices.ps1` 复制时改名为 `.txt`，包里没有 `.md`。

| 文件 | 改动 |
|---|---|
| `qml/SupportPage.qml` | 简介模块新增 `aboutLegalDivider`（`tokens.rowDivider` + `structuralDividerWidth`）与 `aboutCopyrightNotice`（`tokens.textSecondary`、`Text.Wrap`），不新增任何样式常量；1.1.2 起该块用 `Text.StyledText` 承载两个链接并进入 Tab 焦点链 |
| `settings_desktop.py` | `notices_directory()` 定位「说明与许可」目录（frozen 取 exe 所在目录，开发态取 `apps/windows/rc003`）；`notices_license_path()` 在发行包里取 `LICENSE.txt`，开发态回落到仓库根 `LICENSE.md`；`open_notices_folder()` / `open_notices_license()` 经 `shell_targets.open_external_target` 打开，失败时把原因写进支持页状态栏而非抛异常 |
| `qt_settings_app.py` | `openNoticesFolder()`、`openNoticesLicense()` 两个 slot 供 QML 调用 |
| `COPYRIGHT.md` | 重写为分节结构，写明版权归属、修改起始时间与改动范围 |

**没有做的事**：`LICENSE.md` 一字未改（GPL 全文自带「不许改动」），也没有添加任何「禁止商用」「转载须授权」之类的附加条款——那属于第 7 条之外、第 10 条明确禁止的 *further restrictions*（进一步限制），加了就等于违反本许可证。

### 12. 权限助手文件名改回单一真相源（1.1.1）

**症状**（开发期发现，用户侧无可见影响）。`hid_elevation_windows.py` 的 `bundled_helper_path()` 拼出的路径永远指向包里不存在的文件：它用的是 `HELPER_EXE_NAME`，而该常量在 1.0.1 统一产品命名时被漏掉，仍固定为旧名 `RemoteMicRC003HidHelper.exe`；包里实际只有 `程序文件\MH-micHelper.exe`。

后果链条：`bundled_helper_path(...).is_file()` 为假 → `inspect_installed_helper()` 一律返回 `HidHelperState(False, "bundled_helper_missing")` → `hidHelperIssueVisible`、`hidHelperRepairVisible`、`hidHelperRemovalVisible` 全部立不起来 → 设备页那两个「修复/移除按键映射权限」按钮永不出现。`bundled_helper_offer_id()` 同时返回空串，安装链路从源头短路。

**改法。**

| 位置 | 改前 | 改后 |
|---|---|---|
| `hid_elevation_windows.HELPER_EXE_NAME` | 硬编码 `"RemoteMicRC003HidHelper.exe"` | `product_identity.HID_HELPER_EXECUTABLE_NAME` |
| `hid_elevation_windows.LEGACY_HELPER_EXE_NAME` | 不存在 | 新增，`"RemoteMicRC003HidHelper.exe"` |
| `LEGACY_HELPER_RELATIVE_PATH` | 内嵌旧名字面量 | 改用 `LEGACY_HELPER_EXE_NAME` |
| `LEGACY_HELPER_BUNDLE_RELATIVE_PATH` | `_internal` + `HELPER_EXE_NAME` | `_internal` + `LEGACY_HELPER_EXE_NAME` |
| `build/check_native.py` | 硬编码旧名读 helper 归档 | `identity.HID_HELPER_EXECUTABLE_NAME` |

**刻意保留旧名的两处**：`LEGACY_HELPER_RELATIVE_PATH`（`%ProgramFiles%\RemoteMic\RC003\HidHelper\RemoteMicRC003HidHelper.exe`）与老布局的 `_internal\`。它们是用来识别旧安装残留的，换成新名反而失配。

**验证。**

```text
hid_elevation.HELPER_EXE_NAME        = MH-micHelper.exe
LEGACY_HELPER_RELATIVE_PATH          = RemoteMic\RC003\HidHelper\RemoteMicRC003HidHelper.exe
CURRENT_HELPER_BUNDLE_RELATIVE_PATH  = 程序文件\MH-micHelper.exe
bundled_helper_path(frozen=True)     = <输出目录>\MH-mic 1.1.1\程序文件\MH-micHelper.exe
该路径是否是已存在的文件             = True
bundled_helper_offer_id              = '1:1:14:5'    ← 修复前为空串
helper_relative_path('a'*64)         = generations\g0014-aaaaaaaaaaaa\MH-micHelper.exe
py -3.12 -m ovb_rc003 --dry-run      → all ovb_rc003 modules imported successfully
```

**这件事的教训**：改产品名时，只要某个文件名是「字符串常量 + 被多文件引用」，就必须收敛到一个来源。`product_identity.py` 本来就是做这个的，spec、PowerShell 脚本都从它取值，唯独 `hid_elevation_windows.py` 自己抄了一份字面量——抄的那份没人会去改，bug 就这样静置了十个版本。

### 13. 关闭诊断日志开关即停止一切写入（1.1.3）

**症状。** 「设置 → 支持」里的「诊断日志」开关关掉后，状态栏确实显示「已关闭诊断日志」，但 `%LOCALAPPDATA%\MH-mic\logs` 下的文件仍在增长：`app.log` 每秒数条，`diagnostic-report.json` 也在刷新。

**根因。** 这个开关原先只接到了 `DiagnosticTrace`，也就是只停掉 `diagnostic-trace.jsonl` 那一份。另外两份数据由常驻的 `EvidenceFileHandler`（异步轮转文件处理器）独立负责：

| 文件 | 由谁写 | 与开关的关系 |
|---|---|---|
| `diagnostic-trace.jsonl` | `DiagnosticTrace` | 开关直接控制 |
| `app.log` | `EvidenceFileHandler`，常驻挂载 | 无关 |
| `diagnostic-report.json` | 处理器同时 `acquire_fault_report()` 提交给共享报告写入器 | 无关 |

`chromecast_client._observe_evidence()` 里对非语音轮次的证据一律无条件 `logger.info("Chromecast evidence ...")`，连接期间每 2 秒一条 `summary`、外加每个 stage 一条，十分钟左右就写满 512 KiB 触发轮转。所以「关了还在写」在实际使用中非常显眼。

更根本的一点：开关是使用者主动关的。关掉之后仍在后台写，等于把界面上的承诺当成了装饰——这不该是一个长期设置应有的行为。

**改法。**

| 位置 | 改动 |
|---|---|
| `logging_setup.application_log_enabled()` | 新增。读 `config.json` 的 `diagnostic_trace_enabled`；键缺失按 `False` 处理，与 `config._normalize_desktop_behavior` 的规范化结果保持一致 |
| `logging_setup.get_logger()` | 开关关闭时不挂 `EvidenceFileHandler`，连 `logs` 目录都不创建，新起的子进程同样遵守 |
| `logging_setup.set_application_log_enabled()` | 新增。关闭：先丢弃队列中未落盘的记录 → `removeHandler` → 停异步 worker → `close()` 关文件句柄 → 释放共享故障报告写入器；打开：按缓存的处理器规格重建 |
| `EvidenceFileHandler.discard_pending()` | 新增。关闭瞬间不再把排队中的旧记录补写出去 |
| `logging_setup.write_parent_hid_helper_event()` | 开关关闭时直接返回 `False`，不再写 `hid-helper.log` |
| `settings_diagnostics.set_diagnostic_trace_enabled()` | 保存开关后立即对本进程卸载/重建处理器，界面进程自己也不留句柄 |
| `bridge_configuration.reload_settings_if_changed()` | 后台 bridge 检到开关翻转时同步处理；关闭路径先停详细轨迹，最后才卸 `app.log`，避免为了留痕多写一条 |
| `qml/SupportPage.qml` | 顶部提示改为「关闭后不再写入任何日志文件：应用日志、诊断轨迹、故障报告都会停止；需要反馈问题时请先打开再复现」 |

**验证（临时目录，脚本与目录已删除）。**

```text
开关为 True：首次写入后 app.log 64 字节 → 再写 5 条约 379 字节
set_application_log_enabled(False) 返回 True
关闭后写 50 条：379 → 379 字节，文件未增长
关闭后该文件可被重命名（句柄确实已释放）：True
重新打开后再写一条：445 字节，末行内容正确落盘
另一进程中开关为 False：handlers=0，app.log 不存在，logs 目录不创建
同一状态下写 helper 事件：返回 False，hid-helper.log 不存在
故障报告写入器数量：0
```

**边界。** 关闭期间发生的问题不会留下任何本地证据，重新打开后恢复记录，但不会补写关闭期间的内容；已写出的文件不会被自动删除，需要清理就手动删 `%LOCALAPPDATA%\MH-mic\logs`。

### 14. 显示名加「无线麦」前缀，教程页回到导航（1.1.4）

**改名。** `DISPLAY_NAME` 由 `MH-mic` 改为 `无线麦MH-mic`，顺带把窗口标题、可执行文件名、便携目录名、PE 版本资源一起带动，因为这几项全部由 `product_identity.py` 派生：

```text
presentation_label       无线麦MH-mic 1.1.4
executable_name          无线麦MH-mic 1.1.4.exe
portable_folder_name     无线麦MH-mic 1.1.4
```

**刻意不动的三处**：

| 项 | 保持 | 原因 |
|---|---|---|
| 配置目录 `%LOCALAPPDATA%\MH-mic` | 不改 | 改了等于把用户设置、按键映射、日志全部丢掉 |
| 权限助手 `MH-micHelper.exe` | 不改 | 1.1.1 刚把它收敛到单一真相源，再改名会重走一遍 legacy 识别链 |
| 内部标识（`ovb_rc003`、互斥量、管道名、窗口类名） | 不改 | 进程间通信与旧安装兼容依赖它们，且不显示在界面上 |

改名带出一个真问题：`recognized_windows_executable_layout()` 只认当前产品名，旧前缀的 exe 会被判成「不认识的程序」，上一版写在用户目录里的权限助手消费者标记（记录的是 `MH-mic 1.1.x.exe`）就会一律落到 `UNKNOWN`。所以新增 `PREVIOUS_WINDOWS_PRODUCT_NAME = "MH-mic"`，两个前缀共用同一套识别规则，旧标记继续有效。

**踩到的坑**：第一版把两个正则写成生成器表达式 `(re.compile(...) for name in (...))`，生成器只能遍历一次——第一次调用返回 `current`，第二次就变 `None`。改成 `tuple(...)` 后稳定。这种错误 `py_compile` 查不出来，只有连调两次才会暴露。

**教程页。** 1.0.3 曾把上游那个空白的「教程」独立窗口连同导航项一起删掉；1.1.4 重新加回，但换成页面堆栈里的正式一页，内容按本程序的五页结构重写：

| 项 | 改动 |
|---|---|
| `qml/TutorialPage.qml` | 新增，三段：开始之前 / 第一步 · 让遥控器连上电脑 / 第二步 · 把语音打通，底部两枚按钮跳设备页与语音页 |
| `qml/main.qml` | 导航插入「教程」项（设备 0、按键 1、语音 2、教程 3、支持 4）；`currentPageItem()`、状态栏空文案判断、`supportPageLoader.active`、焦点链同步改号 |
| `qt_settings_app.py` | 新增 `_TUTORIAL_PAGE_INDEX = 3`，`_SUPPORT_PAGE_INDEX` 由 3 改为 4；`_page_feedback` 列表按 `_SUPPORT_PAGE_INDEX + 1` 自动扩到 5 项，`set_active_page_index()` 的钳制上限自动跟随 |

页面索引全部通过常量引用（`ui._SUPPORT_PAGE_INDEX`），没有散落的字面量 3，所以 Python 侧只动两个常量。

**验证。**

```text
QML 编译（离屏，注册哑元单例）：TutorialPage.qml status=Ready，main.qml status=Ready
教程页实例化：23 个 objectName 控件全部命中，缺失 0
firstFocusItem  = tutorialOpenDeviceButton
lastFocusItem   = tutorialOpenVoiceButton
命名识别：无线麦MH-mic 1.1.4.exe → current，MH-mic 1.1.3.exe → current
          RemoteMicRC003.exe → legacy，随便.exe → None
重复调用三次稳定：current / current
py -3.12 -m ovb_rc003 --version → 1.1.4
```

**顺带修掉的文档债。** 随包 `说明与许可\使用说明.txt` 还停在 1.1.1：标题写着旧名、正文有「本改版与上游的差异」整节、首次使用只有六步。本版按当前五页结构与三步上手重写，并补上「诊断日志」开关关闭即停写的行为说明。

**默认窗口高度。** 教程页三段正文的实际排版高度超出原来的 720×700，底部「打开设备页 / 打开语音页」两枚按钮会被窗口下边缘切掉，只剩一条边露在外面。`main.qml` 第 11 行 `height` 由 `700` 改为 `730`，教程页整页落进可视区、按钮完整可见；其余四页本来就比教程页短，加高只是底部多出一点留白，不会出现空荡的观感。

窗口尺寸不做持久化（`config.py` 与真实 `config.json` 里都没有几何键），所以改默认值对所有用户立即生效，不存在「旧用户还记着 700」的情况。`minimumHeight: 480` 保持不变，小屏仍可手动缩小后滚动查看。

### 15. 按键映射按前台应用区分（1.2.0）

**需求。** 1.1.x 只有一套映射，切到哪个程序都是同一批动作。可实际用法并不一样：在豆包上希望方向键翻候选、确定键直接发送；在浏览器里希望上下就是滚动、返回就是后退。同一颗键在不同程序里该干的事本来就不同，靠「用之前手动换一套配置」不现实。

**模型：增量覆盖，不是复制整表。** 全局表（`key_bindings.json`）永远是底座，每个应用只存「改过的键」，没改的继续跟随全局：

| 层 | 存哪 | 什么时候生效 |
|---|---|---|
| 全局 | `key_bindings.json` | 前台没有匹配到任何已启用的应用时 |
| 单个应用 | `app_bindings.json` | 该应用的窗口在前台时，覆盖全局的同名键 |

好处很直接：全局改一次，所有没单独设过的程序一起跟着变，不会出现「N 个应用各存一份完整快照、改一次全局要改 N 遍」。每份应用覆盖还能单独开/关，关掉即刻回落全局。

**运行时怎么选表。** 按键进来后所有动作都从 `bridge_buttons.on_button_trigger()` 这一个出口分派，它原本直接读 `bridge._bindings`；现在改成读 `bridge._effective_button_bindings()`，由 `bridge_apps.effective_bindings()` 决定这一下用哪份：

```text
按键按下 → foreground_app.foreground_app()（SetWinEventHook 事件驱动，非轮询）
        → 取前台 exe 名 → 查 app_bindings.json
        → 命中且已启用 → merge(全局, 该应用补丁)
        → 否则 → 全局
```

判定只在「按下那一刻」取一次，并在整个手势期间锁定（0.05 s 记忆化），长按、双击、连发不会中途换表。设置文件改动后由 `bridge_apps.reload_if_changed()` 按 mtime 重载，不用重启程序。

**麦克风键不跟应用。** 语音是一条独立生命周期（按下开始录、松开结束，牵涉虚拟声卡与输入法状态），如果录到一半因为焦点转移而换表，会出现「声音还在录、结束动作却丢了」。所以 `primary_button_action` 与 `bridge_voice` 一侧继续读全局表——这是刻意保留，不是漏改。

**界面。** 「按键」页「选择遥控器」下方新增一条同宽的「映射对象」入口，点开是选择器：全局（所有应用）→ 已配置的应用（置顶，标明单独覆盖了几项）→ 正在运行的程序（附窗口标题，便于确认是哪个）→「选择程序…」手动指定 exe。选中某个应用后，下方映射矩阵直接换成该应用视角；在这个视角下改动只写进它的补丁，点「恢复内置默认」等于「这个应用不再单独设，重新跟随全局」。

**映射对象下面一排小标签。** 第一枚固定是「全局设定」，永远在首位，点它立刻回到所有应用共用的那张表；后面是单独改过至少一个键的应用（标签上带已覆盖项数），左键点一下切过去编辑，右键弹出「删除「某应用」的映射」，删掉之后前台是它时重新用全局。加进来但一个键都没改的应用不占位置，仍能从选择器里找到；当前正在编辑的那个始终在列，否则刚添加、还没改键时会突然消失。右键弹出的是单行删除项，白框整块都能点（文字四周的留白也算命中，不再是点不中的死区），悬停时整块转浅红底、光标变手型，能点的范围一眼看得出来。

提醒直接写在「映射对象」这枚按钮的文字里：全局时是「当前映射对象：全局（所有应用），点击增加其他单独设置应用映射」，选中某个应用时是「当前映射对象：X，点击增加其他单独设置应用映射」，两态同一个句式。按钮下面那行只补覆盖情况，例如「已单独覆盖 3 项，其余沿用全局。」，不再重复「点击增加」。

**边界（界面上也写明了）。**

| 情况 | 行为 |
|---|---|
| 同一个 exe 的不同窗口、网页标签 | 分不开，只到程序一级 |
| 商店应用（UWP）、部分 PWA | 前台进程可能是 `ApplicationFrameHost.exe`，程序会反查真实应用；反查失败按全局处理 |
| 目标程序以管理员权限运行 | 读不到它的 exe 路径时回落全局，并在诊断日志里留一条 |
| 本程序自己的窗口在前台 | 一律走全局，避免在设置界面里改映射时被自己的映射挡住 |
| 独占全屏游戏 | 能识别，但按键注入仍受反作弊限制，与本版无关 |

**存储与兼容。** 新文件是 `%LOCALAPPDATA%\MH-mic\app_bindings.json`，`key_bindings.json` 的结构一个字没动。文件缺失或为空按「没有逐应用映射」处理，不影响启动；文件被改坏时整体回落全局并只记一次警告，不静默重写用户数据。旧版本程序读到这个新文件会直接忽略。

**验证。**

```text
存储层：路径与大小写归一 MSEDGE.EXE → msedge.exe；保存后重载一致；坏文件抛 AppBindingsError
合并层：覆盖 up → arrow_down，未改的 ok 仍为 return，全局表未被污染
反向：只把改过的键写进补丁（down 不写入），无改动时补丁为空
运行层：伪造前台应用 → 命中覆盖；关闭该应用开关 → 立即回落全局；改文件 → mtime 变化被捡起
设置层：添加 / 切换 / 关闭 / 恢复 / 删除全流程通过；只读模式拒绝新增
QML：qmllint 无语法错误；离屏实例化 ButtonsPage，mappingTargetBar / mappingTargetButton / mappingTargetHint 全部命中
     SettingsController 契约核对：QML 引用的 40 个成员全部存在，缺失 0
```

**还没做的。** 按键卡片上的「继承」角标留到下一版，这一版先用顶部提示行说明哪些键仍在跟随全局，避免这一版改动面铺得过大。

---

## 四、目录结构

```
.
├── README.md                  ← 本文件
├── CHANGELOG.md               ← 版本改动记录
├── LICENSE.md                 ← GPL-3.0 全文
├── COPYRIGHT.md               ← 版权声明
├── THIRD_PARTY_*.md           ← 第三方组件声明与来源
├── device-profiles/           ← 设备档案（chromecast-remote / dji-mic-2）
└── apps/windows/rc003/
    ├── README.md              ← 技术文档
    ├── build/
    │   ├── RemoteMicRC003.spec        ← PyInstaller 打包配置
    │   ├── stage-notices.ps1          ← 随包许可证汇集（出包后必须执行）
    │   ├── check-release-privacy.ps1  ← 发版前隐私闸（只读检查）
    │   ├── fetch-vb-cable.ps1         ← 拉取 VB-Cable 驱动包（构建必需）
    │   ├── fetch-frida-gadget.ps1     ← 拉取 Frida gadget（已 retired，构建不用）
    │   ├── fetch-quarbor-driver.py    ← 拉取键盘驱动（构建期校验）
    │   └── third_party/               ← 第三方驱动包（已入库，字节级原样）
    └── src/ovb_rc003/
        ├── VERSION                    ← 版本号（1.2.0）
        ├── product_identity.py        ← 命名与版本真相源
        ├── qml/                       ← 43 个 Qt Quick 界面文件
        └── *.py                       ← 业务模块（171 个）
```

---

## 五、构建

### 环境要求

- Windows 10 1809+ / Windows 11 x64
- Python 3.12（`py -3.12`）
- PyInstaller 6.21.0

```powershell
py -3.12 -m pip install pyinstaller==6.21.0
```

不需要 Visual Studio、不需要 C++ 工作负载、不需要 Cython——因为走 pyc 路线。

### 出包

```powershell
cd apps\windows\rc003      # 在仓库根目录执行
py -3.12 -m PyInstaller 'build\RemoteMicRC003.spec' --distpath '<输出目录>' --workpath '<输出目录>\.build' --noconfirm
```

产物：`<输出目录>\无线麦MH-mic 1.2.0\无线麦MH-mic 1.2.0.exe` + `程序文件\` + `说明与许可\`（2153 个文件，约 205.7 MB）

构建完成后执行随包许可证汇集（缺文件会直接报错）：

```powershell
pwsh -File build\stage-notices.ps1 -DistDir '<输出目录>\无线麦MH-mic 1.2.0'
```

打包压缩之后、上传之前，必须再过一道隐私闸（只读检查，命中即退出码 1）：

```powershell
pwsh -File build\check-release-privacy.ps1 -DistDir '<输出目录>\无线麦MH-mic 1.2.0'
```

它查四类东西：本机环境痕迹（`sandbox_runtime`、`pyc-cache`、构建机的代码目录）、个人账号字串、形如 `Users\<某名字>\AppData` 的绝对用户目录、以及各 `*.dist-info\RECORD` 里出现的绝对路径。最后一条是 1.0.6 踩过的坑：`numpy-2.4.3.dist-info\RECORD` 记的是 Python 安装时的绝对路径，406 行全部带着打包机的用户名，PyInstaller 会原样带进产物。清洗办法是把这些行的安装前缀剥掉、只留包内相对路径（如 `numpy/__config__.cpython-312.pyc`），RECORD 只供 pip 卸载校验、运行时不读，剥离前缀不影响程序。

### 第三方资产

| 资产 | 是否构建必需 | 说明 |
|---|---|---|
| `build/third_party/VBCABLE_Driver_Pack45.zip` | **必需**，缺失则 fail closed | VB-Cable 虚拟声卡驱动，spec 第 204 行写入产物 |
| `build/third_party/quarbor-keyboard/`（5 个文件） | 必需 | 构建期由 `fetch-quarbor-driver.py` 按 SHA-256 校验 |
| `frida_assets/frida-gadget-*.dll.xz` | **不需要** | 已 retired，打包版走 `xiaomi_input_reports`，不加载 Frida |

两个必需资产已入库并锁定字节级一致（`.gitattributes` 里 `third_party/** -text` 禁止换行规范化，否则 SHA-256 校验会失败、构建直接中止）。

### 自检

```powershell
$env:PYTHONPATH="$PWD\src"      # 当前位于 apps\windows\rc003
py -3.12 -m ovb_rc003 --dry-run      # 导入全部模块，应输出 all modules imported successfully
py -3.12 -m ovb_rc003 --version      # 应输出 1.2.0
```

---

## 六、使用

1. **配对**：Windows 设置 → 蓝牙 → 添加设备，遥控器长按「返回键 + 主页键」直到指示灯闪烁，在列表里选中它。
2. **启动服务**：首次运行需要管理员权限（要装虚拟声卡、要访问 BLE）。启动后在设置窗口点「启动服务」。
3. **语音**：按遥控器麦克风键开始说话，再按一次结束。文字会经 Chatterfly 写进当前输入框。
4. **按键**：在「按键」页测试按键并自定义映射。
5. **长时间未使用后的重连**：遥控器闲置较久会进入休眠，蓝牙链路随之断开，托盘图标出现斜杠，此时按遥控器没有反应是正常的。按一下遥控器任意按键即可唤醒，通常 **10 秒左右**会自动恢复，不需要打开主界面；这一下按键只用于唤醒，不会触发它原本的功能。实测从链路检测通过到语音可用约 8.6–8.8 秒，加上 Windows 重建蓝牙链路的时间，体感在十秒上下。若按了之后超过一分钟仍未恢复，打开应用，在「设备」页第 2 条「遥控器连接」右侧点「重新连接」（该按钮在谷歌遥控器档案下执行的是重启遥控器服务）。

---

## 七、版本策略

- **大版本与次版本（1.x、2.x）由项目所有者决定**——代表功能方向上的变化。
- **修订号（1.0.x）由维护者按改动量自行编排**，规则：修 bug 递增末位；加功能但不动设备支持面也递增末位；新增设备或重构架构时等所有者定次版本。
- **发布硬要求（每次 Release 都必须满足，不随版本调整）**：
  1. Release 正文最顶部必须保留风险提示——「**游戏反作弊软件可能限制模拟按键，存在封号风险。请遵守游戏规则。**」；
  2. Release 正文必须说明本版本改了什么，以及关键能力、已知限制；
  3. 资产必须能从本页直接下载，并给出 SHA-256；
  4. 不得包含任何个人文件、个人路径或账号信息。

---

## 八、已知限制

- 仅支持 Windows，且需要 x64。
- 仅支持谷歌 Chromecast 遥控器；DJI Mic 2 作为音频麦克风可用，不参与按键映射。
- 逐应用按键只到程序（exe）一级，同一程序的不同窗口、网页或标签页分不开；商店应用（UWP）与以管理员权限运行的程序在反查失败时回落全局。
- 虚拟声卡（VB-Cable）安装需要管理员权限，且安装/卸载后需要重启系统才彻底生效。
- 本地语音模型（千问 0.6B / SenseVoice）转写后的文字**无法自动进入输入框**，这是走 Chatterfly 而不是本地模型的根本原因。本地模型路径仅是备用。
- 不做代码签名（unsigned），Windows SmartScreen 会提示未知发布者。
- 关闭「诊断日志」开关后不再产生任何本地日志文件；此时出现的问题没有现场证据，需要先打开开关再复现。

---

## 九、致谢

- 上游项目：[ZSTDJan/windows-remote-mic-app](https://github.com/ZSTDJan/windows-remote-mic-app)，GPL-3.0-only。协议实现、界面与打包体系全部来自这里。
- [VB-Audio VB-CABLE](https://vb-audio.com/Cable/)：donationware 虚拟声卡，本仓库按其许可原样附带未修改的厂商安装包。
- 相关开源参考实现：`xxb26553663-star/remote-bridge-hub`、`nijez/open-voice-bridge`（详见 `apps/windows/rc003/ATTRIBUTION.md`）。
