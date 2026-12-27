import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import OvbRc003Settings 1.0

Item {
    id: root
    property var tokens
    property var backTabTarget
    property var tabTarget
    readonly property var firstFocusItem: exportLink.enabled ? exportLink : locationLink
    readonly property var lastFocusItem: uninstallButton.visible ? uninstallButton : projectLink
    readonly property Item postLogFocusItem: backupDriverInstall.visible && backupDriverInstall.enabled
        ? backupDriverInstall
        : backupDriverUninstall.visible && backupDriverUninstall.enabled ? backupDriverUninstall : projectLink

    function refreshBackupDriver() {
        if (visible && SettingsController.chromecastEnhancedKeysOption)
            SettingsController.refreshXiaomiButtonDriver()
    }

    onVisibleChanged: refreshBackupDriver()
    Component.onCompleted: refreshBackupDriver()
    Connections {
        target: SettingsController
        function onRemoteSelectionChanged() { root.refreshBackupDriver() }
        function onBridgeConnectedChanged() { root.refreshBackupDriver() }
    }

    component FeedbackRow: InlineSettingsRow {
        tokens: root.tokens
        titleWidth: tokens.buttonWidth2Chars
        alignTextBaseline: true
    }

    component FeedbackLink: CompactButton {
        id: link
        required property FeedbackRow feedbackRow
        tokens: root.tokens
        transform: Translate { y: link.feedbackRow.textBaselineShift(link.contentItem) }
    }

    component ProjectLine: UiLabel {
        id: projectLine
        required property url target
        required property string linkTitle
        tokens: root.tokens
        Layout.fillWidth: true
        textFormat: Text.StyledText
        wrapMode: Text.Wrap
        linkColor: tokens.accentForeground
        activeFocusOnTab: true
        Accessible.role: Accessible.Link
        Accessible.name: linkTitle
        Accessible.onPressAction: openProject()
        function openProject() {
            SettingsController.reportSupportProjectOpened(Qt.openUrlExternally(target))
        }
        onLinkActivated: openProject()
        Keys.onReturnPressed: openProject()
        Keys.onEnterPressed: openProject()
        HoverHandler {
            cursorShape: projectLine.hoveredLink ? Qt.PointingHandCursor : Qt.ArrowCursor
        }
        background: Rectangle {
            color: "transparent"
            border.color: root.tokens.accent
            border.width: projectLine.activeFocus ? 1 : 0
            radius: root.tokens.cornerRadiusControl
        }
    }

    FileDialog {
        id: logExportDialog
        objectName: "logExportDialog"
        title: qsTr("导出诊断报告")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("ZIP 压缩文件 (*.zip)")]
        defaultSuffix: "zip"
        function restoreFocus() {
            Qt.callLater(function() {
                if (!root.visible)
                    return
                if (root.Window.window)
                    root.Window.window.requestActivate()
                const target = exportLink.enabled ? exportLink : locationLink
                target.forceActiveFocus()
            })
        }
        onAccepted: {
            SettingsController.exportLogs(selectedFile)
            restoreFocus()
        }
        onRejected: restoreFocus()
    }

    ScrollView {
        id: scroll
        anchors.fill: parent
        clip: true
        contentWidth: availableWidth
        contentHeight: content.implicitHeight + root.tokens.pageVerticalPadding * 2
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            id: content
            objectName: "supportPageContent"
            width: Math.max(0, scroll.availableWidth - root.tokens.pageHorizontalPadding * 2)
            x: root.tokens.pageHorizontalPadding
            y: root.tokens.pageVerticalPadding
            spacing: root.tokens.spacingMedium

            SectionFrame {
                tokens: root.tokens
                Layout.fillWidth: true
                horizontalPadding: 0
                verticalPadding: 4
                contentSpacing: 0

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingMedium

                    SettingsSectionTitle {
                        objectName: "supportFeedbackSectionTitle"
                        tokens: root.tokens
                        Layout.fillWidth: false
                        Layout.alignment: Qt.AlignBaseline
                        text: qsTr("问题反馈")
                    }

                    UiLabel {
                        objectName: "supportLogUsageNotice"
                        tokens: root.tokens
                        kind: warningNoticeKind
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignBaseline
                        Layout.rightMargin: root.tokens.rowHorizontalPadding
                        Layout.topMargin: root.tokens.spacingSmall
                        Layout.bottomMargin: root.tokens.spacingSmall
                        wrapMode: Text.Wrap
                        text: qsTr("关闭后不再写入任何日志文件：应用日志、诊断轨迹、故障报告都会停止；需要反馈问题时请先打开再复现。")
                    }
                }

                FeedbackRow {
                    id: diagnosticRow
                    objectName: "diagnosticTraceRow"
                    titleText: qsTr("诊断日志")
                    descriptionText: qsTr("请描述问题和发生时间，并附上导出的 ZIP 日志。")
                    FeedbackLink {
                        id: exportLink
                        objectName: "supportExportLink"
                        feedbackRow: diagnosticRow
                        text: SettingsController.logExportBusy ? qsTr("导出中…") : qsTr("导出日志")
                        enabled: !SettingsController.logExportBusy
                        KeyNavigation.backtab: root.backTabTarget
                        KeyNavigation.tab: locationLink
                        onClicked: {
                            logExportDialog.selectedFile = SettingsController.logExportDefaultFile()
                            logExportDialog.open()
                        }
                    }
                    FeedbackLink {
                        id: locationLink
                        objectName: "supportLogLocationLink"
                        feedbackRow: diagnosticRow
                        text: qsTr("打开日志位置")
                        KeyNavigation.tab: diagnosticTraceSwitch.enabled
                            ? diagnosticTraceSwitch : root.postLogFocusItem
                        onClicked: SettingsController.openLogLocation()
                    }
                    CompactSwitch {
                        id: diagnosticTraceSwitch
                        objectName: "diagnosticTraceSwitch"
                        tokens: root.tokens
                        checked: SettingsController.diagnosticTraceEnabled
                        enabled: !SettingsController.configurationReadOnly
                        Accessible.name: qsTr("诊断日志")
                        KeyNavigation.tab: root.postLogFocusItem
                        onToggled: {
                            if (checked !== SettingsController.diagnosticTraceEnabled)
                                SettingsController.setDiagnosticTraceEnabled(checked)
                        }
                    }
                }

                SettingsListRow {
                    id: backupDriverRow
                    objectName: "chromecastBackupDriverRow"
                    tokens: root.tokens
                    visible: SettingsController.chromecastEnhancedKeysOption
                    titleText: qsTr("备用按键驱动")
                    descriptionText: qsTr("漏键或无反应时试用。")
                    inlineDescription: true
                    showDivider: false
                    readonly property bool actionAvailable: !SettingsController.xiaomiButtonDriverBusy
                        && !SettingsController.remoteSelectionBusy && !SettingsController.configurationReadOnly
                        && !SettingsController.inputCaptureInUse && !SettingsController.voiceRuntimeBusy
                        && !SettingsController.bridgeLaunchBusy && !SettingsController.bridgeReconnectBusy
                        && !DiagnosticsController.driverActionRunning && !DiagnosticsController.vbCableTestRunning
                        && !SettingsController.voiceHotkeyBusy && !SettingsController.endpointPreflightBusy

                    RowLayout {
                        spacing: root.tokens.spacingSmall
                        CompactButton {
                            id: backupDriverInstall
                            objectName: "chromecastBackupDriverInstall"
                            tokens: root.tokens
                            compactMinimumWidth: root.tokens.buttonWidth4Chars
                            text: qsTr("安装驱动")
                            enabled: backupDriverRow.actionAvailable && SettingsController.xiaomiButtonDriverAvailable
                                && !SettingsController.xiaomiEnhancedKeys
                            KeyNavigation.tab: backupDriverUninstall.enabled ? backupDriverUninstall : projectLink
                            onClicked: SettingsController.setXiaomiEnhancedKeys(true)
                        }
                        CompactButton {
                            id: backupDriverUninstall
                            objectName: "chromecastBackupDriverUninstall"
                            tokens: root.tokens
                            compactMinimumWidth: root.tokens.buttonWidth4Chars
                            text: qsTr("卸载驱动")
                            enabled: backupDriverRow.actionAvailable && (SettingsController.chromecastBackupPackageInstalled
                                || SettingsController.xiaomiEnhancedKeys)
                            KeyNavigation.tab: projectLink
                            onClicked: SettingsController.setXiaomiEnhancedKeys(false)
                        }
                        HoverHandler { id: backupDriverHover }
                        CompactToolTip {
                            tokens: root.tokens
                            active: backupDriverHover.hovered
                                && !backupDriverInstall.enabled && !backupDriverUninstall.enabled
                            text: SettingsController.xiaomiButtonDriverBusy ? qsTr("正在切换按键驱动…")
                                : !SettingsController.xiaomiButtonDriverAvailable
                                ? qsTr("请连接所选遥控器，并确认按键驱动状态")
                                : qsTr("请先结束录音、按键检测或当前设备操作")
                        }
                    }
                }
            }

            // MH-mic：这里原是一个“支持”框，含 QQ 群、反馈邮箱、
            // 点星链接、其他项目推广，以及两枚微信/支付宝
            // 打赏二维码。现已全部移除，只保留许可证与本项目的地址。
            SectionFrame {
                tokens: root.tokens
                Layout.fillWidth: true
                horizontalPadding: 0
                verticalPadding: root.tokens.spacingSmall
                contentSpacing: 0
                SettingsSectionTitle {
                    objectName: "aboutSectionTitle"
                    tokens: root.tokens
                    text: qsTr("简介")
                }
                GridLayout {
                    columns: 2
                    Layout.fillWidth: true
                    Layout.margins: root.tokens.rowHorizontalPadding
                    Layout.topMargin: 2
                    columnSpacing: root.tokens.spacingSmall
                    rowSpacing: root.tokens.spacingSmall
                    component NumberLabel: UiLabel {
                        tokens: root.tokens
                        color: tokens.textSecondary
                        Layout.alignment: Qt.AlignTop
                    }
                    NumberLabel { text: "1." }
                    UiLabel {
                        objectName: "licenseLine"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: qsTr("许可证：GPL-3.0-only（GNU 通用公共许可证第 3 版）。")
                    }
                    NumberLabel { text: "2." }
                    ProjectLine {
                        id: projectLink
                        objectName: "projectLinkLine"
                        target: "https://github.com/vikingcabin/MH-mic"
                        linkTitle: qsTr("github.com/vikingcabin/MH-mic")
                        text: qsTr("项目地址：<a href='%1'>%2</a>").arg(target).arg(linkTitle)
                        KeyNavigation.tab: uninstallButton.visible ? uninstallButton : root.tabTarget
                    }
                }

                // 版权与免责：GPL-3.0 第 5(d) 条要求交互界面显示 Appropriate
                // Legal Notices，其第 0 条定义包含「适当的版权声明」与「无担保
                // 声明、可按本许可证分发、如何查看许可证副本」三件事。这里用
                // 次要色收在分割线下方，不占编号列表，也不抢许可证的位置。
                Rectangle {
                    objectName: "aboutLegalDivider"
                    Layout.fillWidth: true
                    Layout.leftMargin: root.tokens.rowHorizontalPadding
                    Layout.rightMargin: root.tokens.rowHorizontalPadding
                    Layout.topMargin: root.tokens.spacingSmall
                    Layout.bottomMargin: root.tokens.spacingSmall
                    implicitHeight: root.tokens.structuralDividerWidth
                    color: root.tokens.rowDivider
                }
                UiLabel {
                    id: aboutCopyrightNotice
                    objectName: "aboutCopyrightNotice"
                    tokens: root.tokens
                    color: tokens.textSecondary
                    Layout.fillWidth: true
                    Layout.leftMargin: root.tokens.rowHorizontalPadding
                    Layout.rightMargin: root.tokens.rowHorizontalPadding
                    Layout.bottomMargin: root.tokens.spacingSmall
                    wrapMode: Text.Wrap
                    textFormat: Text.StyledText
                    linkColor: tokens.accentForeground
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Link
                    Accessible.name: qsTr("版权与许可说明")
                    text: qsTr("Copyright © 2026 vikingcabin<br/>作者：GitHub 上的 vikingcabin · github.com/vikingcabin<br/>本程序不提供任何担保，可按 GPL-3.0 分发，完整条款见 <a href='notices-folder'>「说明与许可」</a> 文件夹中的 <a href='notices-license'>LICENSE.txt</a>。")
                    function openFolder() {
                        SettingsController.openNoticesFolder()
                    }
                    function openLicense() {
                        SettingsController.openNoticesLicense()
                    }
                    onLinkActivated: function(link) {
                        if (link === "notices-license") {
                            openLicense()
                        } else {
                            openFolder()
                        }
                    }
                    Keys.onReturnPressed: openFolder()
                    Keys.onEnterPressed: openFolder()
                    HoverHandler {
                        cursorShape: aboutCopyrightNotice.hoveredLink ? Qt.PointingHandCursor : Qt.ArrowCursor
                    }
                    background: Rectangle {
                        color: "transparent"
                        border.color: root.tokens.accent
                        border.width: aboutCopyrightNotice.activeFocus ? 1 : 0
                        radius: root.tokens.cornerRadiusControl
                    }
                }
            }

            CompactButton {
                id: uninstallButton
                objectName: "uninstallStandaloneButton"
                visible: SettingsController.standaloneDistribution
                tokens: root.tokens
                Layout.alignment: Qt.AlignRight
                text: qsTr("卸载MH-mic")
                danger: true
                KeyNavigation.tab: root.tabTarget
                onClicked: SettingsController.requestUninstall()
            }
        }
    }
}
