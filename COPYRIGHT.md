# Copyright

**无线麦MH-mic** · 谷歌 Chromecast 遥控器 Windows 客户端

## 上游

- 原始项目：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)（GPL-3.0-only）
- 仓库沿革：`HD838A/remote-mic-app` → [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app) v1.0.146
- 上游 Windows RC003 实现：上游仓库的 `apps/windows/rc003/`
- 上游版权声明：Copyright (C) 2026 Remote Mic contributors

本仓库当前只维护 Windows RC003 客户端，在 GPL-3.0-only 条件下保留并适配上述
上游实现，并按本仓库的应用名称、配置目录、中文文档、构建流程和测试边界进行改造。
来源与逐项改动说明见
[`apps/windows/rc003/ATTRIBUTION.md`](apps/windows/rc003/ATTRIBUTION.md)。

## 本改版

Copyright © 2026 vikingcabin (https://github.com/vikingcabin)

Author: vikingcabin on GitHub

修改部分版权归 vikingcabin，自 2026-12 起，包括：产品更名为 MH-mic（1.1.4 起
显示名与可执行文件名前加「无线麦」，内部标识不变）、设备支持
裁剪为谷歌 Chromecast 遥控器、关闭在线更新并把入口改为打开本项目、修复
Chatterfly 语音输入只能拉起一次、配置与日志目录迁至 `%LOCALAPPDATA%\MH-mic`、
恢复应用自带语音、支持页清理与版权声明、界面适配。逐版本改动见
[`CHANGELOG.md`](CHANGELOG.md)。

上游部分版权仍归 Remote Mic contributors。上述署名不改变 GPL-3.0 授予任何人的
权利，也不构成对上游作者的任何额外限制。

## 许可

Windows 客户端的代码按 `GPL-3.0-only` 发布，整个作品作为一个整体适用本许可证。
完整许可见 [`LICENSE.md`](LICENSE.md)，第三方来源和软件边界见
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

本 Windows-only 分支不分发原 macOS 应用的 Swift 源码、AppKit 资源、官方 Logo 或
macOS 驱动安装包；因此不对这些已移除内容的品牌资产授予任何使用权。
