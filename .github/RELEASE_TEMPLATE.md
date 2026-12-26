<!--
发版模板。每次创建 Release 都从这份复制正文，正文最顶部的风险提示不可删除、不可下移、
不可精简成一行小字。

原因：本程序通过模拟按键与 HID 事件注入工作，部分游戏的反作弊系统会判定为异常输入。
这条提示是发布硬要求，详见 README「九、版本策略」。
-->

> [!WARNING]
> ### 游戏反作弊软件可能限制模拟按键，存在封号风险。请遵守游戏规则。
>
> 本程序通过 Windows 的模拟按键（SendInput，合成输入事件）与 HID 事件注入来实现语音触发和按键映射。部分游戏的反作弊系统会把这类输入判定为异常操作，可能导致账号被限制或封禁。
>
> - 请勿在禁止第三方输入工具或宏的联机游戏中使用本程序；
> - 请遵守你所使用游戏的用户协议与反作弊规则；
> - 由此产生的一切后果由使用者自行承担，本项目不提供任何规避检测的手段。

---

## MH-mic <版本号> — <一句话标题>

<两到三句说明本版做了什么、修了什么。>

### 与上游 v1.0.146 的差异

| 维度 | 上游 v1.0.146 | MH-mic <版本号> |
|---|---|---|
| 产品名 | 无线麦 win版 | **MH-mic** |
| 可执行文件 | `无线麦 win版 1.0.146.exe` | `MH-mic <版本号>.exe` |
| 权限助手 | `RemoteMicRC003HidHelper.exe` | `MH-micHelper.exe` |
| 支持的遥控器 | 小米遥控器 2 Pro、谷歌 Chromecast 遥控器 | **仅谷歌 Chromecast 遥控器** |
| 在线更新 | 检查 GitHub Releases 并下载 | **完全关闭**，按钮改为「打开项目」 |
| Chatterfly 联动 | 只能成功一次 | **可重复使用** |
| 业务代码形态 | Cython 编译为 `.pyd` | **`.pyc`** |
| 设置界面导航 | 设备 / 按键 / 语音 / 教程 / 支持 | 设备 / 按键 / 语音 / 支持 |
| 支持页 | QQ 群、邮箱、点星、序匠推广、两枚收款码 | **简介**：许可证 + 项目地址 |
| 配置与日志目录 | `%LOCALAPPDATA%\RemoteMic\RC003` | **`%LOCALAPPDATA%\MH-mic`** |
| 随包说明 | 上游手册与已失效的诊断脚本 | 许可证全量随包，手册改写为 MH-mic 版 |

### 下载

| 文件 | 说明 | SHA-256 |
|---|---|---|
| `MH-mic-<版本号>-portable-unsigned.zip` | 便携版，解压即用 | `<sha256>` |

不做代码签名，Windows SmartScreen 会提示未知发布者。校验方式：

```powershell
Get-FileHash .\MH-mic-<版本号>-portable-unsigned.zip -Algorithm SHA256
```

### 数据目录

设置、按键映射与日志位于 `%LOCALAPPDATA%\MH-mic`，不在程序目录里。换用新版解压目录不会丢设置。

### 已知限制

- 仅 Windows x64（10 1809 及以上）。
- 仅支持谷歌 Chromecast 遥控器。
- 虚拟声卡 VB-Cable 安装需要管理员权限，安装/卸载后需重启系统彻底生效。
- 本地语音模型转写结果无法自动进入输入框，本版走 Chatterfly 方案。

### 许可

GPL-3.0-only 派生作品，基于 [ZSTDJan/windows-remote-mic-app](https://github.com/ZSTDJan/windows-remote-mic-app) v1.0.146 修改。
完整许可证、版权声明与第三方许可见随包 `说明与许可\` 目录，或仓库根目录 `LICENSE.md`。
