# 变更记录（Changelog）

本文件记录 MH-mic 每个版本的改动。写法参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)（保留变更日志），版本号遵循语义化版本（Semantic Versioning）。

版本编排规则：**大版本与次版本（1.x、2.x）由项目所有者决定**，修订号（1.0.x）由维护者按改动量编排。

> 1.0.1 之前的版本属于上游发行版，其记录见 [`apps/windows/rc003/CHANGELOG.md`](apps/windows/rc003/CHANGELOG.md)。

---

## [1.2.0] — 2026-12-31

### 新增 — 按键映射可按前台应用区分

**背景。** 此前只有一套全局映射，切到哪个程序都是同一批动作。实际用法并不一样：在豆包上希望方向键翻候选、确定键发送；在浏览器里希望上下是滚动、返回是后退。本版让同一颗键在不同程序里干不同的事。

**模型。** 全局表永远是底座，每个应用只存改过的键（增量覆盖），没改的继续跟随全局；每份应用覆盖可单独开关，关掉立即回落全局。

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/foreground_app.py` | 新增：前台应用识别（`QueryFullProcessImageNameW`）、UWP 反查、自身进程排除、运行中应用枚举 |
| `src/ovb_rc003/app_bindings.py` | 新增：逐应用覆盖表存储（schema 1、严格校验、原子写、`merge_bindings`、`diff_bindings`、`override_count`） |
| `src/ovb_rc003/bridge_apps.py` | 新增：运行时生效表解析（加载 / 坏库回落 / mtime 热重载 / 手势内记忆化 / `effective_bindings` / `describe_overrides`） |
| `src/ovb_rc003/settings_app_mapping.py` | 新增：设置侧「映射对象」模型（视图合并、添加/移除/开关/恢复、补丁回写）；`configured_rows` 输出「全局设定」固定行 + 改过键的应用 |
| `src/ovb_rc003/bridge_buttons.py` | 11 处映射读取由 `bridge._bindings` 改为 `bridge._effective_button_bindings()` |
| `src/ovb_rc003/config.py` | 新增 `APP_BINDINGS_FILENAME`、`app_bindings_path()` |
| `src/ovb_rc003/bridge_configuration.py` | 载入设置时加载覆盖表；按键表切换时刷新；设置轮询中检测覆盖表改动 |
| `src/ovb_rc003/app.py` | 新增 `_effective_button_bindings()` 委托 |
| `src/ovb_rc003/qt_settings_app.py` | 新增 `mappingTargets` / `mappingConfiguredApps` / `mappingTargetId` / `mappingTargetLabel` / `mappingTargetOverrideCount` 属性与六个槽 |
| `src/ovb_rc003/qml/MappingTargetDialog.qml` | 新增：映射对象选择器（全局 / 已配置 / 正在运行 / 手动选 exe，含开关、恢复、删除） |
| `src/ovb_rc003/qml/ButtonsPage.qml` | 「选择遥控器」下方新增「映射对象」入口；下面一排小标签：「全局设定」固定首位，改过键的应用跟在后面，左键切换编辑、右键弹出单行删除项；「映射对象」按钮的文字直接带提醒：全局是「当前映射对象：全局（所有应用），点击增加其他单独设置应用映射」，应用是「当前映射对象：X，点击增加其他单独设置应用映射」；两态同一外观（灰底、常规字重，不做选中高亮）；下面那行只写覆盖情况；右键删除项的宽度按文字实际宽度算，不再被省略成「…」；删除项白框整块可点（含文字四周留白，不再是死区），悬停时整块转浅红底、光标变手型，尺寸按原比例略放大到 244×42 |

| `README.md` | 当前版本、`VERSION` 表、架构表、目录结构、产物规模与命令示例同步到 1.2.0；已知限制补 exe 级边界 |

**刻意不改。** 麦克风键与语音相关映射继续读全局表（语音是独立生命周期，录音中途换表会丢结束动作）；`key_bindings.json` 结构不动，旧版本程序读到 `app_bindings.json` 会直接忽略。

**边界。** 只到程序（exe）一级：同一 exe 的不同窗口/网页标签分不开；UWP 前台进程为 `ApplicationFrameHost.exe` 时反查真实应用，反查失败回落全局；目标程序以管理员权限运行、读不到 exe 路径时回落全局并记日志；本程序自身窗口在前台时一律走全局；独占全屏游戏可识别但注入仍受反作弊限制。

**验证。**

```text
存储：MSEDGE.EXE → msedge.exe；保存后重载一致；坏文件抛 AppBindingsError
合并：覆盖 up → arrow_down，未改的 ok 仍为 return，全局表未被污染
反向：只写改过的键，无改动时补丁为空
运行：伪造前台命中覆盖；关闭开关立即回落；改文件被 mtime 捡起
设置：添加/切换/关闭/恢复/删除通过；只读模式拒绝新增
QML：qmllint 无语法错误；离屏实例化 ButtonsPage，新控件全部命中；控制器契约缺失 0
```

**未做。** 按键卡片的「继承」角标留到下一版，本版用顶部提示行说明继承关系。

## [1.1.4] — 2026-12-27

### 变更 — 显示名加「无线麦」前缀，导航恢复「教程」页

**改名。** 界面标题与可执行文件名统一为 `无线麦MH-mic`：窗口标题显示「无线麦MH-mic 1.x.x」，可执行文件为 `无线麦MH-mic 1.x.x.exe`，便携目录同名。窗口标题、exe 名、目录名、PE 版本资源本来都从 `product_identity.DISPLAY_NAME` 派生，改一处即可全线跟随。

**保持不动的三处。** 配置目录仍是 `%LOCALAPPDATA%\MH-mic`（改了等于丢设置与按键映射）；权限助手仍是 `MH-micHelper.exe`（1.1.1 刚收敛到单一来源，再改名要重走一遍 legacy 识别）；内部标识（`ovb_rc003`、互斥量、管道名、窗口类名）不变。

**旧名兼容。** 新增 `PREVIOUS_WINDOWS_PRODUCT_NAME = "MH-mic"`，与当前产品名共用「名字 + 版本号.exe」识别规则。否则上一版写下的权限助手消费者标记（记录的是 `MH-mic 1.1.x.exe`）会被判成未知状态。

**教程页回归。** 1.0.3 删掉的是上游那个空白的「教程」独立窗口。本版重新加入，作为页面堆栈里的正式一页，位置在「语音」之后、「支持」之前；内容按本程序结构重写为三段：开始之前（系统要求、杀软拦截、VB-CABLE 要重启）、第一步 · 让遥控器连上电脑（5 步）、第二步 · 把语音打通（7 步 + 一条排错提示）。页面底部两枚按钮可直接跳到设备页与语音页。

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/product_identity.py` | `DISPLAY_NAME` 改为 `无线麦MH-mic`；新增 `PREVIOUS_WINDOWS_PRODUCT_NAME`；`recognized_windows_executable_layout()` 改为遍历两个前缀的正则 |
| `src/ovb_rc003/qt_settings_app.py` | 新增 `_TUTORIAL_PAGE_INDEX = 3`，`_SUPPORT_PAGE_INDEX` 由 3 改为 4 |
| `src/ovb_rc003/qml/TutorialPage.qml` | 新增 |
| `src/ovb_rc003/qml/main.qml` | 导航插入「教程」项；`currentPageItem()`、状态栏判断、`supportPageLoader.active`、焦点链同步改号；窗口默认高度 `700` → `730` |
| `apps/windows/rc003/说明与许可/使用说明.txt` | 按 1.1.4 与五页结构重写，去掉「与上游的差异」整节，补诊断日志开关行为 |
| `COPYRIGHT.md` | 产品名同步为「无线麦MH-mic」，并注明 1.1.4 起加前缀、内部标识不变 |
| `README.md` | 新增第 14 项；命名表、版本引用、产物路径同步 |

**默认窗口高度。** 教程页三段正文比原来 720×700 的窗口高，底部「打开设备页 / 打开语音页」两枚按钮被窗口下边缘切掉。`main.qml` 第 11 行 `height` 改为 `730`，教程页整页可见、按钮露出；窗口尺寸不持久化，改默认值对已有用户同样生效。

**验证。**

```text
presentation_label  无线麦MH-mic 1.1.4
executable_name     无线麦MH-mic 1.1.4.exe
识别：无线麦MH-mic 1.1.4.exe → current ；MH-mic 1.1.3.exe → current
      RemoteMicRC003.exe → legacy ；随便.exe → None
离屏 QML 编译：TutorialPage.qml Ready，main.qml Ready
教程页实例化：23 个 objectName 控件全部命中
py -3.12 -m ovb_rc003 --version → 1.1.4
```

**踩坑记录。** 双前缀识别第一版写成生成器表达式，只能遍历一次，第二次调用就失效；改为 `tuple(...)` 才稳定。这类错误编译期查不出来。

---

## [1.1.3] — 2026-12-27

### 修复 — 关闭「诊断日志」开关后仍在后台写入 `app.log` 与故障报告

**症状。** 关闭「设置 → 支持」的「诊断日志」开关后，状态栏显示已关闭，`diagnostic-trace.jsonl` 也确实停在最后一条 `session_finished`；但同一日志目录下的 `app.log` 仍在每秒数条增长，`diagnostic-report.json` 也继续刷新。遥控器连接期间十分钟左右就能写满 512 KiB 并轮转到 `app.log.1`。

**根因。** 开关只接到 `DiagnosticTrace` 一条链路。`app.log` 由常驻的 `EvidenceFileHandler` 独立写，`diagnostic-report.json` 由同一处理器 `acquire_fault_report()` 驱动，二者都不读开关；`chromecast_client._observe_evidence()` 对非语音轮次的证据无条件 `logger.info("Chromecast evidence ...")`，`log_diagnostic` 的注释甚至写着 "even with trace off"。这不是漏判，是原先有意保留的少量事件，但对使用者而言等同于「关了还在偷偷写」。

**改法。** 关闭即彻底静默：卸载处理器、关闭句柄、释放故障报告写入器。

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/logging_setup.py` | 新增 `application_log_enabled()`（读 `config.json` 的 `diagnostic_trace_enabled`，键缺失按 `False`）、`_handler_spec()`、`_create_handler()`、`set_application_log_enabled()`；`get_logger()` 在开关关闭时不挂处理器且不创建 `logs` 目录；`EvidenceFileHandler` 新增 `discard_pending()` 丢弃队列中未落盘记录；`write_parent_hid_helper_event()` 在关闭时返回 `False`，不再写 `hid-helper.log` |
| `src/ovb_rc003/settings_diagnostics.py` | 保存开关后立即对本进程调用 `set_application_log_enabled()`；关闭时状态栏文案改为「已关闭诊断日志，日志写入已停止。」 |
| `src/ovb_rc003/bridge_configuration.py` | 后台 bridge 检到开关翻转时同步卸载/重建处理器；关闭路径先停详细轨迹、最后才卸 `app.log`，避免为了留痕多写一条 |
| `src/ovb_rc003/qml/SupportPage.qml` | 顶部提示改为「关闭后不再写入任何日志文件：应用日志、诊断轨迹、故障报告都会停止；需要反馈问题时请先打开再复现」 |
| `README.md` | 新增「关闭诊断日志开关即停止一切写入（1.1.3）」一节；已知限制补充「关闭后不再产生本地日志，出问题需先打开开关再复现」 |

**验证（临时目录，脚本与目录已删除）。**

```text
开关 True：写入后 app.log 64 字节 → 再写 5 条约 379 字节
set_application_log_enabled(False) → True
关闭后写 50 条：仍 379 字节，未增长
关闭后文件可重命名（句柄已释放）：True
重新打开后写一条：445 字节，末行正确落盘
新进程 + 开关 False：handlers=0，app.log 与 logs 目录都不创建
同状态下写 helper 事件：False，hid-helper.log 不存在
故障报告写入器数量：0
```

**边界。** 关闭期间的问题不留本地证据；重新打开后恢复记录但不补写历史；已写出的文件不自动删除。

---

## [1.1.2] — 2026-12-27

### 变更 — 支持页「简介」改为独立署名，许可说明可直接打开

**简介块。** 原有四行：版权行、作者行、来源归属行、无担保与分发声明。本版删除来源归属行，保留其余三行。

编号 1 的许可行原为「许可证：GPL-3.0-only（GNU 通用公共许可证第 3 版）。完整条款见「说明与许可」文件夹中的 LICENSE.md。」，末半句与下方版权块重复，删掉，只留前半句。

版权块末句中的「说明与许可」与「LICENSE.txt」改为可点击链接：前者打开程序目录下的「说明与许可」文件夹，后者直接打开该文件夹里的许可证文件。链接文字用 `LICENSE.txt` 而非仓库里的 `LICENSE.md`，因为随包文件由 `build/stage-notices.ps1` 改名复制，包里实际只有 `.txt`。

**合规检查。** GPL-3.0 第 5 条 (d) 要求交互界面显示 Appropriate Legal Notices，其定义含四项：适当的版权声明、无担保声明、可按本许可证分发、如何查看许可证副本。改后四项仍在，且「如何查看许可证副本」从文字描述变成了可点击入口。`LICENSE.md` 全文与 `COPYRIGHT.md` 中的版权声明均未改动。

**改法。**

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/qml/SupportPage.qml` | `licenseLine` 去掉重复末半句；`aboutCopyrightNotice` 改用 `Text.StyledText` + `linkColor`（`tokens.accentForeground`），两个词组改为 `<a>` 链接并经 `onLinkActivated` 分发；进入 Tab 焦点链，Enter/Return 打开文件夹，悬停链接显示手型 |
| `src/ovb_rc003/settings_desktop.py` | 新增 `notices_directory()`（frozen 取 exe 所在目录，开发态取仓库 `apps/windows/rc003`）、`notices_license_path()`（发行包取 `LICENSE.txt`，开发态回落仓库 `LICENSE.md`）、`_open_local_target()`、`open_notices_folder()`、`open_notices_license()`，复用已有的 `shell_targets.open_external_target` 与 `ui._report_external_target` |
| `src/ovb_rc003/qt_settings_app.py` | 新增 `openNoticesFolder()`、`openNoticesLicense()` 两个 slot |
| `README.md` | 重写为以本项目为主体的九节结构，来源、动机、差异对照章节移除 |
| `.github/releases/*.md` | 各版本说明同步重写，来源句与差异表移除，改为「关键能力」表 |

**验证。**

```text
简介可见文本（三行）：
Copyright © 2026 vikingcabin
作者：GitHub 上的 vikingcabin · github.com/vikingcabin
本程序不提供任何担保，可按 GPL-3.0 分发，完整条款见「说明与许可」文件夹中的 LICENSE.txt。

notices_directory()（开发态）：
<仓库目录>\apps\windows\rc003\说明与许可
LICENSE.txt 存在：True
py_compile settings_desktop.py / qt_settings_app.py：OK
```

---

## [1.1.1] — 2026-12-26

### 修复 — 权限助手文件名与 `product_identity` 不同步

**症状（开发期发现，用户侧无可见影响）。** `hid_elevation_windows.py` 的 `bundled_helper_path()` 拼出的路径永远指向一个包内不存在的文件：它用的是 `HELPER_EXE_NAME`，而该常量在 1.0.1 统一产品命名时被漏掉，仍固定为上游旧名 `RemoteMicRC003HidHelper.exe`；包里实际只有 `程序文件\MH-micHelper.exe`。

后果链条：`bundled_helper_path(...).is_file()` 为假 → `inspect_installed_helper()` 一律返回 `HidHelperState(False, "bundled_helper_missing")` → `hidHelperIssueVisible`、`hidHelperRepairVisible`、`hidHelperRemovalVisible` 全部立不起来 → 设备页那两个“修复/移除按键映射权限”按钮永不出现。因为 `bundled_helper_offer_id()` 同样返回空串，安装链路从源头就走不通，所以也没有任何机器真正装上过这套受保护的助手，改名不留历史包袱。

**改法。**

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/hid_elevation_windows.py` | 新增 `LEGACY_HELPER_EXE_NAME = "RemoteMicRC003HidHelper.exe"` 专供历史路径；`HELPER_EXE_NAME` 改为 `product_identity.HID_HELPER_EXECUTABLE_NAME`，改名回到单一真相源；`LEGACY_HELPER_RELATIVE_PATH`、`LEGACY_HELPER_BUNDLE_RELATIVE_PATH` 改用 `LEGACY_HELPER_EXE_NAME` |
| `build/check_native.py` | 构建期校验的 helper 路径由硬编码旧名改为 `identity.HID_HELPER_EXECUTABLE_NAME`，否则该脚本会去读一个不存在的文件 |

**刻意保留旧名的地方**：`LEGACY_HELPER_RELATIVE_PATH`（`%ProgramFiles%\RemoteMic\RC003\HidHelper\RemoteMicRC003HidHelper.exe`）与 `LEGACY_HELPER_BUNDLE_RELATIVE_PATH`（老布局 `_internal\`）。这两处是用来识别上游安装残留的，改成新名反而会失配。

**验证。**

```text
hid_elevation.HELPER_EXE_NAME        = MH-micHelper.exe
LEGACY_HELPER_RELATIVE_PATH          = RemoteMic\RC003\HidHelper\RemoteMicRC003HidHelper.exe
CURRENT_HELPER_BUNDLE_RELATIVE_PATH  = 程序文件\MH-micHelper.exe
bundled_helper_path(frozen=True)     = <输出目录>\MH-mic 1.1.0\程序文件\MH-micHelper.exe
该路径是否是已存在的文件             = True
bundled_helper_offer_id              = '1:1:14:5'    ← 修复前为空串
helper_relative_path('a'*64)         = generations\g0014-aaaaaaaaaaaa\MH-micHelper.exe
py -3.12 -m ovb_rc003 --dry-run      → all ovb_rc003 modules imported successfully
```

---

## [1.1.0] — 2026-12-26

### 新增 — 支持页显示版权与免责声明

**背景。** 「支持 → 简介」此前只有「许可证」「项目地址」两条。GPL-3.0 第 5 条 (d) 要求交互界面显示 *Appropriate Legal Notices*（适当的法律声明），第 0 条对该词的定义包含三项：显示适当的版权声明、声明不提供担保、告知可按本许可证分发以及如何查看许可证副本。原界面缺版权行与无担保声明，是实质缺口。

**改法。**

- `qml/SupportPage.qml`：编号列表下方新增分割线 `aboutLegalDivider`（`tokens.rowDivider`，高度 `structuralDividerWidth`）与次要色小字块 `aboutCopyrightNotice`（`tokens.textSecondary`，`Text.Wrap`），内容为：

  ```text
  Copyright © 2026 vikingcabin
  作者：GitHub 上的 vikingcabin · github.com/vikingcabin
  本程序基于 ZSTDJan/windows-remote-mic-app v1.0.146 修改，上游版权归 Remote Mic contributors。
  本程序不提供任何担保，可按 GPL-3.0 分发，完整条款见仓库内 LICENSE.md。
  ```

  未新增样式常量，未进入 Tab 焦点链，`lastFocusItem` / `postLogFocusItem` 保持原样。
- `COPYRIGHT.md`：从单段改为「上游」「本改版」「许可」三节。上游节保留 `Copyright (C) 2026 Remote Mic contributors` 与来源链（`nijez/open-voice-bridge` → `HD838A/remote-mic-app` → `ZSTDJan/windows-remote-mic-app` v1.0.146）；本改版节新增 `Copyright © 2026 vikingcabin`、`Author: vikingcabin on GitHub`、修改起始时间与改动范围。

**边界。** `LICENSE.md` 一字未改（GPL 全文自带「changing it is not allowed」）。没有添加「禁止商用」「转载须授权」一类附加条款——那属于第 10 条禁止的 *further restrictions*（进一步限制）。上游版权声明全部保留，署名与其并存而非覆盖：GPL-3.0 第 4、5 条要求分发时保留上游全部版权与许可声明，第 5 条 (a) 要求显著声明「已修改」并给出日期。

**版本号。** 按本文件的编排规则，次版本号由项目所有者决定：本次改动落在用户可见界面与版权声明的呈现上，定为 `1.1.0`，`VERSION` 由 `1.0.6` 升为 `1.1.0`。

---

## [1.0.6] — 2026-12-26

### 修复 — 「应用自带语音」对豆包电脑版与 WorkBuddy 完全无响应

**症状。** 在「语音 → 应用自带语音」勾上「豆包」或「WorkBuddy」后，按遥控器语音键什么都不发生：应用自带的语音界面不出现，Chatterfly 也不被拉起。因为这条路径是失败关闭（fail-closed）的——只要判定"当前前台属于受支持的应用且开关为开"，就绝不回落到默认语音程序。

**根因 A：安装路径写死。** `app_voice_identity.recognized_installation()` 用环境变量拼绝对路径比对：

```python
root = Path(os.environ["ProgramFiles"]) / "WorkBuddy" / "versions"
root = Path(os.environ["LOCALAPPDATA"]) / "Doubao" / "Application" / "app"
```

应用装在非系统盘时 `ProgramFiles` 仍是 `C:\Program Files`，比对必然失败。豆包新版还把目录层级从 `<根>\Doubao\Application\app\` 改成了 `<根>\Doubao\app\`，多一层 `Application` 的老写法同时失效。两条路径都不匹配，日志里表现为 `stage:identity_rejected`、`identity:unverified`。

**根因 B：渲染器哈希过期。** 两个 `Preset` 里写死了渲染器文件的 SHA-256（豆包 `local_webcontents/biz/biz.pak`、WorkBuddy `resources/app.asar`）。应用一更新这两个文件就变，`known_build` 不再成立。

**根因 C：录音端点没指向虚拟声卡。** 修好 A、B 后按钮已能点中、应用也确实开始录音，但日志同时出现：

```text
received_frames:213, decoded_samples:54340     ← 遥控器声音收到了
written_frames:0,  written_samples:0           ← 一帧都没写出去
active_count:0, other_active_inputs:1          ← 有一个录音会话，但不是虚拟声卡
```

`app_voice_controls._AppCaptureWatch.read_capture()` 只接受 `_is_cable_capture()` 判定为虚拟声卡的会话，其余一律计为「其他输入」。应用当时用的是真实麦克风，音频没有可写入的落点，于是声音全部丢弃。

**改法。**

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/app_voice_identity.py` | `recognized_installation()` 的 `workbuddy` 与 `doubao_chat` 分支改为**结构匹配**：不再读取 `ProgramFiles` / `LOCALAPPDATA`，改为校验文件名 + 父目录是否为版本号 + 祖父目录是否为 `versions` / `app` + 曾祖父目录是否为产品名。豆包同时接受 `Doubao\app` 与 `Doubao\Application\app` 两种层级。删除因此不再使用的 `import os` |
| `src/ovb_rc003/app_voice_controls.py` | `DOUBAO.renderer_sha256`、`WORKBUDDY.renderer_sha256` 更新为本机实测当前值 |
| `src/ovb_rc003/qml/VoicePage.qml` | 「应用自带语音」按钮行由 `Flow` 改为 `RowLayout`，三个开关右侧新增提示：需把系统默认麦克风输入设为 `CABLE Output`，否则这里开启的应用收不到声音 |
| `src/ovb_rc003/qml/main.qml` | 默认窗口高度 560 → 700 |
| `src/ovb_rc003/VERSION` | 1.0.5 → 1.0.6 |

**安全侧没有放松。** 结构匹配只放宽了"装在哪"，没有放宽"是不是这个程序"：签名主体、`ProductName` 白名单校验保持不变，`C:\Windows\explorer.exe`、`notepad.exe` 这类负例实测仍全部拒绝。

**验证。** 同一支遥控器、同一个按键，修复前后同一次尝试的日志对比：

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 绑定状态 `state` | `waiting` | `tracking` |
| `bound_present` | false | true |
| 活跃录音会话 `active_count` | 0 | 1 |
| 非虚拟声卡输入 `other_active_inputs` | 1 | 0 |
| 写入帧 `written_frames` | 0 | 29（45448 样本） |
| `failed_frames` | — | 0 |

`app_voice_start` 三个阶段（`started`、`stage`、`identity`）全部正常，豆包与 WorkBuddy 的本机冒烟测试均能正常识别语音。

### 变更 — 默认窗口高度适配最长页面

原默认尺寸 720×560 下，「语音」页的「测试验证」模块与「按住型录音期间…」提示需要滚动才能看到，不熟悉滚轮的场景会以为内容只有这些。实测该页完整内容在 720×693 内可全部显示，默认高度调整为 700，留 7 像素余量避免压线出现滚动条。其他页面内容更短，底部会留白，可手动缩小。

### 变更 — 随包使用说明同步

`说明与许可\使用说明.txt` 版本号改为 1.0.6，首次使用顺序中补充：使用「应用自带语音」前需把系统默认麦克风输入设为 `CABLE Output`，并在差异摘要中补记 1.0.6 的三项改动。

---

## [1.0.5] — 2026-12-26

### 变更 — 配置与日志目录迁到 `%LOCALAPPDATA%\MH-mic`

**症状。** 1.0.1 已经把程序名、窗口标题、可执行文件名改成了 MH-mic，但设置、按键映射、日志、缓存仍然写在 `%LOCALAPPDATA%\RemoteMic\RC003`。名字对不上，清理残留时要专门记一句“实际在 RemoteMic 目录”，将来公开仓库也容易被当成没改干净。

**根因。** 目录是由 `config.py` 的两个常量拼出来的：

```python
APP_ID = "RemoteMic"
PRODUCT_ID = "RC003"
...
return Path(base) / APP_ID / PRODUCT_ID   # config_root()
```

另外有三个模块没有走 `config_root()`，各自拼了一遍字符串：`chromecast_hid_tap_windows._symbol_cache()`、`element_navigation_control_windows._remote_mic_quicker_state_file()`、`logging_setup.log_dir()`（这一处走的是 `config_root()`，属于自动跟随）。安装版脚本 `installer/RemoteMicRC003Setup.iss`、`installer/stop-app.ps1` 和诊断脚本 `scripts/collect-device-read-report.cmd` 里也各有一份 `RemoteMic\RC003` 硬编码。

**改法。** 新增单一来源常量，把目录压平到一层：

| 文件 | 改动 |
|---|---|
| `src/ovb_rc003/config.py` | 新增 `CONFIG_DIR_NAME = "MH-mic"`；`APP_ID` 改为 `"MH-mic"` 仅作语义常量，`PRODUCT_ID` 保留但不再参与路径；`config_root()` 返回 `Path(base) / CONFIG_DIR_NAME`；模块 docstring 同步 |
| `src/ovb_rc003/chromecast_hid_tap_windows.py` | 引入 `config`，`_symbol_cache()` 用 `config.CONFIG_DIR_NAME` 拼 `HidSymbols` |
| `src/ovb_rc003/element_navigation_control_windows.py` | 引入 `config`，`quicker-navigation.json` 目录改为 `config.CONFIG_DIR_NAME` |
| `installer/RemoteMicRC003Setup.iss` | 两处 `{localappdata}\RemoteMic\{#AppFolder}` → `{localappdata}\MH-mic` |
| `installer/stop-app.ps1` | `$ConfigRoot` 默认值改为 `Join($localAppData,"MH-mic")` |
| `scripts/collect-device-read-report.cmd` | 日志目录改为 `'MH-mic\logs'` |
| `installer/readme-rc003.txt`、`readme-portable-rc003.txt`、`apps/windows/rc003/README.md` | `%LOCALAPPDATA%\RemoteMic\RC003` → `%LOCALAPPDATA%\MH-mic` |

**没有改的 `RemoteMic`。** 互斥量名、命名管道名、窗口类名、窗口属性名、计划任务名、ETW 会话名、`LEGACY_WINDOWS_EXECUTABLE_NAME`、发布包文件名模式、`%ProgramFiles%\RemoteMic\RC003\HidHelperUsersV1\<SID>` 提权助手目录——这些是进程间通信、旧安装识别与已注册计划任务的标识，改名会让已装好的提权任务和旧实例识别同时失效，对外也不可见。界面、路径、文档里已经没有任何一处露出 `RemoteMic`。

**数据迁移（本机已执行一次）。** 停掉 1.0.4 的两个进程 → 复制 `%LOCALAPPDATA%\RemoteMic\RC003\` 下 9 个文件到 `%LOCALAPPDATA%\MH-mic\` → 逐文件 SHA-256 比对（9/9 一致，0 差异）→ `Remove-Item` 删除整个 `%LOCALAPPDATA%\RemoteMic` → 启动 1.0.5，日志写进 `MH-mic\logs\app.log`，旧目录未被重新创建。

> 说明：`%LOCALAPPDATA%\MH-mic\cache\qmlcache\` 在 1.0.5 之前就已经存在——Qt 用应用名建缓存目录，与本次迁移无关，迁移时按“合并”处理而不是整目录替换。

### 变更 — 随包「说明与许可」按许可义务重新编排

上游发行包里的 `说明与许可` 文件夹混合了三类东西：许可证与版权声明、给最终用户看的使用手册、以及一个抓诊断报告的批处理。逐项判断后不再整包照搬：

| 文件 | 处理 | 理由 |
|---|---|---|
| `LICENSE.txt`、`COPYRIGHT.txt`、`ATTRIBUTION.md` | 全量随包，逐字节复制 | GPL-3.0 要求随二进制提供许可证副本与版权声明；`ATTRIBUTION.md` 记录上游与本仓库的关系 |
| `THIRD_PARTY_NOTICES.md`、`THIRD_PARTY_SOURCE.md`、`THIRD_PARTY_LICENSES\`（16 套） | 全量随包 | Qt/PySide6 是 GPL/LGPL 双授权、Frida 是 LGPL，NumPy/OpenSSL/PortAudio/PyInstaller 等各有署名义务 |
| `ASSET_LICENSES.md` | 用改版版本 | 上游版本记录的收款二维码与 QQ 群图来源已在 1.0.3 删除 |
| `使用说明.txt` | **改写**为 MH-mic 版，5481 字节 | 上游版写的是小米遥控器 2 Pro、在线更新流程、旧数据目录，三项在本改版里全部不成立 |
| `生成接收诊断报告.cmd` | **不随包** | 脚本按 `无线麦 win版 *.exe` 文件名匹配主程序，对 `MH-mic 1.0.x.exe` 恒失败；提示语还写“请将报告发给开发者”，指向上游支持渠道 |

汇集动作交给新增的 `build/stage-notices.ps1`：

```powershell
pwsh -File build\stage-notices.ps1 -DistDir '<输出目录>\MH-mic 1.0.5'
```

脚本从仓库现有位置复制（不另存副本，避免两份内容漂移），任何一项缺失直接 `throw` 退出，不允许“少带一个也能出包”。产物里的 `说明与许可\` 共 24 个文件。

### 验证

- `py -3.12 -m ovb_rc003 --version` → `1.0.5`
- `--dry-run` → `all ovb_rc003 modules imported successfully`
- 单元级校验：`config.config_root()` → `C:\Users\<用户>\AppData\Local\MH-mic`；`chromecast_hid_tap_windows._symbol_cache()` → `...\MH-mic\HidSymbols`；`element_navigation_control_windows._remote_mic_quicker_state_file()` → `...\MH-mic\quicker-navigation.json`
- 构建退出码 0，产物 `<输出目录>\MH-mic 1.0.5\`（2151 个文件，205.7 MB）
- 启动后进程名为 `MH-mic 1.0.5`，`logs\app.log` 有新写入，`RemoteMic` 旧目录未复活
- 全库复核：文本文件里不再有指向 `%LOCALAPPDATA%\RemoteMic` 的数据路径（本 CHANGELOG 的历史条目除外）

### 影响与注意

- 从 1.0.4 升级到 1.0.5 **不会自动迁移**旧目录。旧数据需要手工搬到 `%LOCALAPPDATA%\MH-mic\`，否则程序会以默认设置启动。
- 便携版不写注册表，删除程序目录即可；数据在 `%LOCALAPPDATA%\MH-mic`，需单独清理。

---
## [1.0.4] — 2026-12-26

### 变更 — 设备页「检查更新」按钮改为「打开项目」

上游该按钮点击后走 `checkForApplicationUpdate()` → GitHub API 拉 Releases，有新版本则弹窗下载。1.0.1 已经用 `ONLINE_UPDATE_ENABLED = False` 把整条链路短路，于是这个按钮点下去只会把底部状态条改成一句“不提供在线更新”，没有后续动作——一个点了没反应的按钮。

现在改为直接调用 `SettingsController.openUsageGuide()`，用系统浏览器打开 `https://github.com/vikingcabin/MH-mic`。该函数取的是 `application_update.REPOSITORY_SLUG`，1.0.1 已把仓库坐标改成 `vikingcabin/MH-mic`。按钮文案由「检查更新 / 查看更新 / 检查中…」三态改为固定的「打开项目」；打开结果沿用 `_report_external_target` 上报，成功时底部显示「已打开：https://github.com/vikingcabin/MH-mic」。

同一行的「GitHub 主页」文字链接走的也是 `openUsageGuide()`，本来就指向同一地址，未改。

底部提示同步调整：`UPDATE_DISABLED_TEXT` 由「升级请重新构建本地版本」改为「点「打开项目」到 GitHub 获取最新构建。」

### 没有删除的部分

Python 侧的 `checkForApplicationUpdate()`、`showApplicationUpdate()` 以及整套下载/安装状态机（`settings_updates.py` 约 600 行）全部保留。QML 已不再调用检查入口，但 `applicationUpdate*` 系列 Property 仍被 `main.qml` 的更新对话框与后台状态机引用，整体拆除会牵动 `qt_settings_app.py` 上百处绑定，收益为零。它们现在处于“永不被触发”的状态。

### 验证

- `--dry-run` 通过，`--version` → `1.0.4`
- 构建退出码 0，产物 `<输出目录>\MH-mic 1.0.4\`
- 启动后日志无 QML 报错
- `qml/*.qml` 内 `updatesRow` / `deviceUsageLink` / `checkApplicationUpdateButton` 的 KeyNavigation 引用完整，无悬空 id

---

## [1.0.3] — 2026-12-26

界面与合规清理。

### 移除 — 「支持」页的联系方式与打赏入口

上游支持页上半框含「QQ群：89641716 · 仅用于反馈问题」与「邮箱：w.jan@FOXmail.com」两行；下半框是一个「支持」区块，内容包括给上游点亮 star 的链接、推广作者另一款产品「序匠」、以及两枚微信/支付宝打赏二维码。

按自用改版的定位全部移除：

| 内容 | 处理 |
|---|---|
| QQ 群行（`feedbackQqRow`） | 删除 |
| 邮箱行（`feedbackEmailRow`） | 删除 |
| `ContactValue` 组件（仅这两行使用） | 删除 |
| 点星链接（`starProjectLine`，指向上游仓库） | 删除 |
| 「序匠」推广（`shixuProjectLine`） | 删除 |
| 打赏文案（`sponsorDescription`） | 删除 |
| 微信/支付宝二维码（`SponsorCode` 组件 + 两枚 `sponsor-*.png`） | 组件与图片文件一并删除 |
| `ASSET_LICENSES.md` 里两枚二维码与 QQ 群图的来源记录 | 删除 |

### 变更 — 「支持」区块改为「简介」

新内容只有两项：

1. **许可证**：GPL-3.0-only，并说明本程序基于 ZSTDJan/windows-remote-mic-app v1.0.146 修改。保留出处是 GPL-3.0 的义务，这里的措辞是纯文本，不带外链。
2. **项目地址**：`https://github.com/vikingcabin/MH-mic`，点击用系统浏览器打开。

焦点链随之调整：`lastFocusItem` 与 `postLogFocusItem` 由原来的 `shixuLine` / `qqValue` 改指 `projectLink`；「备用按键驱动」成为上半框最后一行，补 `showDivider: false`。

### 说明 — 界面层外链的唯一出口

改完后 `apps/windows/rc003/src/ovb_rc003/qml/` 下只剩一个 http(s) 字面量，即 `SupportPage.qml` 里的本项目地址（`ModelServiceDialog.qml` 另有一处 `https://example.com/v1`，那是输入框占位示例，不是链接）。

### 验证

- `--dry-run` 通过，`--version` → `1.0.3`
- 全库 grep `89641716` / `FOXmail` / `shixu` / `sponsor` 零命中（除本文件与 `ASSET_LICENSES.md` 的说明文字）
- 构建退出码 0，产物 `<输出目录>\MH-mic 1.0.3\`
- 启动后日志无 QML 报错

---

## [1.0.2] — 2026-12-26

界面收口。1.0.1 只动了身份、设备支持和更新链路，没碰操作界面；这一版处理两个用户实际点得到的冗余入口。

### 变更 — 按键页设备切换合并为一个按钮

**原状**：`ButtonsPage.qml` 顶部是一个 `SectionFrame` 分组框，里面用 `RowLayout` 并排两枚分段按钮（`rc003DeviceButton` 与 `futureDeviceButton`），`text` 分别取 `SettingsController.deviceOptions[0]` 和 `[1]`，`onClicked` 都调用 `root.selectRemoteRequested()`——两个入口，一个行为。

**问题**：设备支持收敛到 Chromecast 后，`deviceOptions` 只剩一项，`deviceOptions[1]` 求值为 `undefined`，第二枚按钮渲染成没有文字的空白块；第一枚虽还有文本，但作为“分段”已无第二段可切。两块并排摆在页面最上方、占满整行，信息量为零。

**改法**：`futureDeviceButton` 整枚删除；`rc003DeviceButton` 保留并改为通栏，文本固定为「选择遥控器」，去掉 `highlighted` / `subduedText`（单按钮下分段选中态无意义），补 `Layout.fillHeight` 使其撑满 36 px 分组框高度。

保留 `objectName: rc003DeviceButton` 是有意为之：`ButtonsPage.qml` 第 34 行的 `firstFocusItem` 直接引用它（`SettingsController.configurationReadOnly ? manageMappingPresetsButton : rc003DeviceButton`），改名会切断键盘焦点链起点。

### 移除 — 使用教程模块

**原状**：导航栏五项，最后一项「教程」与其他四项不同——它不切页，而是 `onClicked: window.openTutorial()` 创建一个独立窗口（`tutorialComponent` → `TutorialPage.qml`），并带未读红点 `tutorialUnreadDot`。

**问题**：该页内容已不再维护，点开是空白窗口。

**改法**（四处）：

| 文件 | 操作 |
|---|---|
| `qml/TutorialPage.qml` | 删除文件（备份在 `_backup\TutorialPage.qml.bak`） |
| `qml/main.qml` | 删除 `property var tutorialWindow`、`Component { id: tutorialComponent }`、`function openTutorial()` |
| `qml/main.qml` | 删除导航项 `tutorialTabButton` 及其内部未读红点 |
| `qml/main.qml` | 键盘导航改接：`voiceTabButton.KeyNavigation.tab` → `supportTabButton`，`supportTabButton.KeyNavigation.backtab` → `voiceTabButton` |

**没有动的**：

- 页面索引 `0/1/2/3` 原样保留。教程从来不是 `tabBar` 里的一页，删它不影响任何 `requestPage(n)` 的映射。
- Python 侧 `tutorialUnread`（Property）、`placeTutorial()`、`markTutorialRead()` 全部保留。QML 不再引用，属死代码，但不参与启动路径，将来若要恢复教程页可直接接回。

**副作用**：`settings_desktop.py:131` 仍会在设置变化时 `ui.tutorialUnreadChanged.emit()`，只是没有监听者，无实际开销。

### 验证

- `py -3.12 -m ovb_rc003 --dry-run` → all modules imported successfully
- `py -3.12 -m ovb_rc003 --version` → `1.0.2`
- PyInstaller 构建退出码 0，产物 `<输出目录>\MH-mic 1.0.2\`
- 实机启动：窗口标题 `MH-mic 1.0.2`，日志 `app_version: 1.0.2`、`runtime: frozen`、设备扫描 `state: success`，无任何 QML 报错
- 截图核对：按键页顶部为单枚通栏「选择遥控器」按钮；导航栏仅剩 设备 / 按键 / 语音 / 支持

---

## [1.0.1] — 2026-12-26

MH-mic 的第一个自用改版版本。基线为上游 `ZSTDJan/windows-remote-mic-app` v1.0.146。

### 修复 — Chatterfly 语音输入只能拉起一次

这是本改版存在的原因，也是本版最重要的一项。

**症状**

遥控器麦克风键第一次按下能正常唤起 Chatterfly 语音条，说完话正常出字；从第二次开始完全拉不起来，且没有任何报错。重启无线麦服务后又能用一次，之后再次失效——表现为“一次性工具”。

**根因**

`chatterfly_control_windows.py` 里有三处逻辑叠加，导致第一次会话结束后内部状态永远卡在“清理中”：

1. **可见性预检把自己挡死了。** `start()` 开头有一句“目标窗口已可见就拒绝启动”的保护：

   ```python
   if self.transport.visible(target):
       self.logger.warning("Chatterfly already has a voice session; start refused")
       return False
   ```

   但 Chatterfly 的 `VoiceBarWnd`（语音条窗口）在录音结束后**并不会隐藏**，实测枚举结果始终是 `visible=True`。于是第一次会话一结束，这个预检就把之后每一次启动请求都静默拒绝了。

2. **`target` 永不释放。** `_monitor()` 里判定会话收尾时，只有 `release` 为真才会执行 `self.target = None`；而超时进入 `cleanup_pending`（清理待完成）分支时没有置 `release`，`target` 就再也回不到 `None`，下一次启动只能对着同一个旧目标打转。

3. **等待窗口太长。** `STOP_SECONDS = 3.0`，每次 stop 之后要空等 3 秒才判定超时，进一步放大了“卡住”的体感。

**证据**

日志里 `Chatterfly voice IPC generation=1 state=cleanup_pending` 每 3 秒重复一次，`generation` 永远是 1，`operation_id` 只有 `voice:1`，从来没出现过 `voice:2`。窗口枚举显示 `VoiceBarWnd` 为 `visible=True`、`owner=False`，录音结束后依然常驻可见。

**修复**

三处改动，均在 `apps/windows/rc003/src/ovb_rc003/chatterfly_control_windows.py`：

| 位置 | 改动 |
|---|---|
| 常量区 | `STOP_SECONDS` 由 `3.0` 改为 `1.0` |
| `start()` 的可见性预检 | 由「已可见就 `return False`」改为「先发一次 stop 清场，再继续启动」（带 `OSError` 保护） |
| `_monitor()` 的 `cleanup_pending` 分支 | 补上 `release = True`，让 `target` 在收尾后真正释放 |

**验证**

重启服务后连按三次，日志出现三个独立会话 `voice:1 / voice:2 / voice:3`，`generation` 依次为 `1 / 2 / 3`，状态分别走到 `cleanup_pending` / `ready` / `ready`。实机确认三次都能弹出语音条并正常出字。

**残留小瑕疵**：停止收尾仍依赖超时判断，每次重试约 36 次、耗时约 1 秒（`STOP_SECONDS=1.0` 所致），功能无影响，后续版本可优化为事件驱动。

---

### 变更 — 产品身份

- `DISPLAY_NAME`：`无线麦` → `MH-mic`
- `WINDOWS_EDITION_NAME`：`win版` → 空（不再区分版式后缀）
- `WINDOWS_PRODUCT_NAME`：`无线麦 win版` → `MH-mic`
- `HID_HELPER_EXECUTABLE_NAME`：`RemoteMicRC003HidHelper.exe` → `MH-micHelper.exe`
- `WINDOWS_INTERNAL_NAME`：`RemoteMicRC003` → `MH-mic`
- `VERSION`：`1.0.146` → `1.0.1`

由此自动派生的结果：

- 主程序：`MH-mic 1.0.1.exe`
- 窗口标题 / 关于页标签：`MH-mic 1.0.1`
- 权限助手：`程序文件\MH-micHelper.exe`
- 产物目录：`<输出目录>\MH-mic 1.0.1\`

`build/RemoteMicRC003.spec` 第 70 行的 `HID_HELPER_NAME` 原本硬编码为 `RemoteMicRC003HidHelper`，与 `product_identity` 不同步，本版一并改为 `MH-micHelper`；`COLLECT(name=...)` 由硬编码 `RemoteMicRC003` 改为 `MAIN_EXECUTABLE_STEM`，使产物目录名跟随版本号。

全局文案替换：**29 个文件、128 处**“无线麦”改为 `MH-mic`，覆盖 Qt 界面、错误提示、日志包命名、安装脚本、便携版说明文档。

`LEGACY_WINDOWS_EXECUTABLE_NAME = "RemoteMicRC003.exe"` 保留不动——它只用于识别上游历史目录布局，不参与任何界面显示。

### 变更 — 设备支持裁剪为仅谷歌 Chromecast 遥控器

**移除**

- `device-profiles/xiaomi-rc003.json`（小米遥控器 2 Pro 设备档案）
- 所有把小米当作默认设备的逻辑

**保留**

- `device-profiles/chromecast-remote.json`（谷歌 Chromecast 遥控器）
- `device-profiles/dji-mic-2.json`（DJI Mic 2，USB/蓝牙音频麦克风，不属于遥控器范畴）

**默认设备切换**

默认档案由 `xiaomi-rc003` 改为 `chromecast-remote`，共 10 处默认参数：

| 文件 | 位置 |
|---|---|
| `config.py` | 默认配置、`default_key_bindings()`、`_normalize_display_notes()` |
| `remote_layout.py` | `button_order()`、`display_names()`、`default_actions()`、`hotspot_for()` |
| `settings_ui.py` | `default_display_state()` |
| `resources.py` | `_candidate_paths()`、`find_remote_photo()` |

**界面文案清理**

| 文件 | 原文案 | 新文案 |
|---|---|---|
| `BatteryGauge.qml` | 小米遥控器2 Pro 电量 %1% | 遥控器电量 %1% |
| `RemoteDeviceDialog.qml` | 给这只小米恢复旧设置 | 给这只遥控器恢复旧设置 |
| `TutorialPage.qml` | 小米长按「主页键 + 菜单键」重置，谷歌长按「返回键 + 主页」重置 | 长按「返回键 + 主页键」即可重置遥控器 |
| `ButtonsPage.qml` | 请先在设备页选择小米遥控器 | 请先在设备页选择遥控器 |
| `__main__.py` | MH-mic - 小米遥控器2 Pro Windows 客户端 | MH-mic - Windows 遥控器语音与按键客户端 |
| `device_catalog.py` | 档案缺失时回退显示“小米遥控器2 Pro” | 回退显示“遥控器” |
| `device_profile.py` | `DISPLAY_NAME = "小米遥控器2 Pro"` | `DISPLAY_NAME = "遥控器"` |
| `xiaomi_button_driver.py` | 请先唤醒并连接所选小米遥控器 | 请先唤醒并连接所选遥控器 |

**为什么没有删除全部带 `xiaomi` 字样的代码**

`xiaomi_input_reports.py` 虽然命名带小米，但在打包版里由 `app.py` 的 `if getattr(sys, "frozen", False)` 分支当作通用 HID 映射与状态模块导入；它又依赖 `device_profile.BUTTON_USAGE_IDS`。删掉这两个文件会连带破坏谷歌遥控器的按键链路。所以本次只裁掉**用户可见的设备支持**，不动内部标识符。

`ButtonsPage.qml` 的「增强按键」区块原本就带 `visible: SettingsController.isRc003Device` 条件，小米档案移除后该条件恒为假，区块自动隐藏，无需删除代码。

### 变更 — 在线更新关闭

上游每天检查一次 GitHub Releases 并允许下载更新包。对自用改版有害：上游版本号（1.0.146）永远高于本地（1.0.1），会持续提示“有新版本”，用户一旦安装，本地改造被整体覆盖。

- `application_update.py`：新增 `ONLINE_UPDATE_ENABLED = False`；仓库坐标改为记录来源；`claim_daily_update_check()` 首行短路返回 `False`，不写时间戳、不发请求
- `settings_updates.py`：新增 `UPDATE_DISABLED_TEXT` 常量；`_start_application_update_check()` 首行短路，界面提示「MH-mic 自用改版不提供在线更新，升级请重新构建本地版本。」

### 变更 — 构建形态改为 pyc

上游用 Cython 把业务模块编译成 `.pyd`。本版改为全部 `.pyc` 打进 PYZ：

- `.pyd` 绑定 cp312 + win_amd64，改一行就得重编，调试丢失行号；
- 源码本就以 GPL-3.0 公开，pyd 保不了密；
- 性能瓶颈在蓝牙、窗口注入、Qt 渲染等 IO，编译成机器码无收益。

验证方式：产物 `程序文件\ovb_rc003\` 只有一个 `VERSION` 文件，54 个 `.pyd` 全部是标准库 C 扩展（`_asyncio`、`_ssl`、`_ctypes` 等）。

### 移除 — Frida gadget 资产

删除本地 `frida_assets/frida-gadget-17.15.3-windows-x86_64.dll.xz`（6.77 MB）。上游在 `native_inventory.RETIRED_INPUT_MODULES` 里已把整套 Frida 注入模块列为 retired（仅作为历史测试夹具保留，不属于发行依赖图），打包版按键走 BLE/ATVV，不加载 Frida。上游 `fetch-frida-gadget.ps1` 保留，需要时可重新拉取。

### 新增 — 仓库与文档

- 私有仓库 `vikingcabin/MH-mic`，从 1.0.146 源码初始化（不是公开 Fork）
- 本 `README.md` 与 `CHANGELOG.md`
- `.gitattributes` 增加 `apps/windows/rc003/build/third_party/** -text`，防止换行规范化破坏驱动包哈希
- 第三方必需资产（VB-Cable 驱动包、quarbor 键盘驱动）入库，字节级保持厂商原样

---

### 升级注意

- 本版**不复用**上游发行版目录，全部产物在 `<输出目录>\MH-mic 1.0.1\`。
- 配置文件仍在 `%LOCALAPPDATA%\RemoteMic\RC003\`（沿用上游路径，避免丢失已有设置）。当前配置里 `profile` 已是 `chromecast-remote`，无需迁移。
- 如曾用小米遥控器，其设备档案已被移除，按键映射需重新在「按键」页配置。

### 未采纳的方案（记录以免重复踩坑）

| 方案 | 不采纳原因 |
|---|---|
| 清理 Chatterfly 旧版组件 6761/6945、重装 7071 | 与故障无关，重装后仍然只能拉起一次 |
| 把按键模式从「按住型」改为「开关型」 | 同上，不解决根因 |
| 改用本地语音模型（千问 0.6B / SenseVoice） | 能转写，但文字无法自动进入输入框，必须手动复制粘贴，不可日常使用 |
| 从 GitHub 主页 Download ZIP 取源码 | 默认分支 main 停留在 1.0.111，与发行版 1.0.146 不是同一份代码；必须从 release 的 tag 取 |
| 用公开 Fork 做私有改版 | GitHub Fork 必然公开，会挂在上游 fork 列表上；正确做法是下载源码后在自己的私有仓库重新 init |
