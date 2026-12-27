import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import OvbRc003Settings 1.0

Item {
    id: root
    property var tokens
    property var backTabTarget
    property var tabTarget
    signal openDeviceRequested()
    signal openVoiceRequested()
    readonly property var firstFocusItem: deviceShortcutButton
    readonly property var lastFocusItem: voiceShortcutButton

    component Para: UiLabel {
        tokens: root.tokens
        Layout.fillWidth: true
        Layout.leftMargin: root.tokens.rowHorizontalPadding
        Layout.rightMargin: root.tokens.rowHorizontalPadding
        Layout.topMargin: root.tokens.spacingSmall
        wrapMode: Text.WordWrap
    }

    component Hint: UiLabel {
        tokens: root.tokens
        kind: noteKind
        Layout.fillWidth: true
        Layout.leftMargin: root.tokens.rowHorizontalPadding
        Layout.rightMargin: root.tokens.rowHorizontalPadding
        Layout.topMargin: root.tokens.spacingTiny
        Layout.bottomMargin: root.tokens.spacingSmall
        wrapMode: Text.WordWrap
    }

    component Step: UiLabel {
        tokens: root.tokens
        Layout.fillWidth: true
        Layout.leftMargin: root.tokens.rowHorizontalPadding
        Layout.rightMargin: root.tokens.rowHorizontalPadding
        Layout.topMargin: root.tokens.spacingSmall
        wrapMode: Text.WordWrap
        textFormat: Text.StyledText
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
            objectName: "tutorialPageContent"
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

                SettingsSectionTitle {
                    objectName: "tutorialBeforeSectionTitle"
                    tokens: root.tokens
                    text: qsTr("开始之前")
                }

                Para {
                    objectName: "tutorialEnvironmentText"
                    text: qsTr("系统：Windows 10 1809 及以上、Windows 11，64 位。更早的系统没有做过完整验证，不保证可用。")
                }

                Para {
                    objectName: "tutorialAntivirusText"
                    text: qsTr("装了火绒、360 这类安全软件的电脑，首次解压和首次运行时程序可能被拦下。先把防护暂停，或把程序所在文件夹加入信任区，配置完成后再恢复防护。")
                }

                Para {
                    objectName: "tutorialRebootText"
                    text: qsTr("语音要用到虚拟声卡 VB-CABLE，它装完必须重启电脑才真正生效。第一次配置请预留一次重启的时间。")
                }
            }

            SectionFrame {
                tokens: root.tokens
                Layout.fillWidth: true
                horizontalPadding: 0
                verticalPadding: 4
                contentSpacing: 0

                SettingsSectionTitle {
                    objectName: "tutorialDeviceSectionTitle"
                    tokens: root.tokens
                    text: qsTr("第一步 · 让遥控器连上电脑")
                }

                Step {
                    objectName: "tutorialDeviceStep1"
                    text: qsTr("1. 确认电脑有蓝牙。台式机多半没有内置，插一个 USB 蓝牙适配器即可。")
                }

                Step {
                    objectName: "tutorialDeviceStep2"
                    text: qsTr("2. 在 Windows 的蓝牙设置里添加设备。遥控器进入配对：同时按住「返回键」和「主页键」不放，直到指示灯开始闪。")
                }

                Step {
                    objectName: "tutorialDeviceStep3"
                    text: qsTr("3. 打开无线麦MH-mic，进「设备」页，点「选择设备」，选中刚配对的遥控器，再点「使用此设备」。")
                }

                Step {
                    objectName: "tutorialDeviceStep4"
                    text: qsTr("4. 点「启动服务」，看第 2 条「遥控器连接」的状态。出现黄色或红色提示时，按那一行旁边的说明处理。")
                }

                Step {
                    objectName: "tutorialDeviceStep5"
                    text: qsTr("5. 连上之后按一下方向键，界面焦点或鼠标指针应当跟着动，这说明按键链路已经通了。")
                }

                Hint {
                    objectName: "tutorialDeviceHint"
                    text: qsTr("遥控器闲置太久会休眠，托盘图标出现斜杠。按一下任意按键等十来秒即可自动恢复，不必打开主界面。")
                }
            }

            SectionFrame {
                tokens: root.tokens
                Layout.fillWidth: true
                horizontalPadding: 0
                verticalPadding: 4
                contentSpacing: 0

                SettingsSectionTitle {
                    objectName: "tutorialVoiceSectionTitle"
                    tokens: root.tokens
                    text: qsTr("第二步 · 把语音打通")
                }

                Para {
                    objectName: "tutorialVoiceIntro"
                    text: qsTr("语音的路径是「遥控器 → 虚拟声卡 → 输入法」。程序和输入法各管一半，只配一边不会出声。")
                }

                Step {
                    objectName: "tutorialVoiceStep1"
                    text: qsTr("1. 「语音」页点「安装音频」，装好 VB-CABLE，然后重启电脑。")
                }

                Step {
                    objectName: "tutorialVoiceStep2"
                    text: qsTr("2. 重启后回到「语音」页，选一个语音程序：搜狗输入法、微信、豆包电脑版，或 Chatterfly。")
                }

                Step {
                    objectName: "tutorialVoiceStep3"
                    text: qsTr("3. 在本程序里把「输出端点」设为「CABLE Input」。")
                }

                Step {
                    objectName: "tutorialVoiceStep4"
                    text: qsTr("4. 打开所选输入法（或 Chatterfly）自己的设置，把它的麦克风设为「CABLE Output」。")
                }

                Step {
                    objectName: "tutorialVoiceStep5"
                    text: qsTr("5. 确认「按键模式」。谷歌遥控器两种都支持：按住型是按住说话、松开结束；开关型是按一次开始、再按一次结束。")
                }

                Step {
                    objectName: "tutorialVoiceStep6"
                    text: qsTr("6. 搜狗、微信、豆包这类还要绑快捷键：在输入法里给语音功能设一个键，再把本程序「语音」页的「语音按键」设成同一个键。程序通常能自动读到，读不到就在界面里手动录入。")
                }

                Step {
                    objectName: "tutorialVoiceStep7"
                    text: qsTr("7. 把光标放进任意文字框，按遥控器话筒键试一次，文字应当直接落到框里。")
                }

                Hint {
                    objectName: "tutorialVoiceHint"
                    text: qsTr("按了键却没出字，先回头检查第 4 步：输入法的麦克风是不是「CABLE Output」。绝大多数情况卡在这里。")
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: root.tokens.rowHorizontalPadding
                Layout.rightMargin: root.tokens.rowHorizontalPadding
                Layout.topMargin: root.tokens.spacingSmall
                spacing: root.tokens.spacingMedium

                CompactButton {
                    id: deviceShortcutButton
                    objectName: "tutorialOpenDeviceButton"
                    tokens: root.tokens
                    text: qsTr("打开设备页")
                    KeyNavigation.backtab: root.backTabTarget
                    KeyNavigation.tab: voiceShortcutButton
                    onClicked: root.openDeviceRequested()
                }

                CompactButton {
                    id: voiceShortcutButton
                    objectName: "tutorialOpenVoiceButton"
                    tokens: root.tokens
                    text: qsTr("打开语音页")
                    KeyNavigation.backtab: deviceShortcutButton
                    KeyNavigation.tab: root.tabTarget
                    onClicked: root.openVoiceRequested()
                }

                Item { Layout.fillWidth: true }
            }
        }
    }
}
