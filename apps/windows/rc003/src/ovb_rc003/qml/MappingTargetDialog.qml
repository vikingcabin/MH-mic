import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import OvbRc003Settings 1.0

SettingsDialog {
    id: root
    objectName: "mappingTargetDialog"
    title: qsTr("选择映射对象")
    preferredWidth: 520
    closeButtonObjectName: "mappingTargetCloseButton"
    dismissalEnabled: !exeDialog.visible && !resetConfirm.visible
    property var rows: []
    property string selectedId: ""
    property string message: ""
    readonly property bool readOnly: SettingsController.configurationReadOnly
    readonly property var selectedRow: {
        for (let i = 0; i < rows.length; ++i)
            if (rows[i].id === selectedId) return rows[i]
        return null
    }
    readonly property bool selectedConfigured:
        !!selectedRow && selectedRow.configured && selectedRow.id !== ""
    readonly property bool selectedEnabled: !!selectedRow && selectedRow.enabled
    readonly property bool selectedOverridden:
        !!selectedRow && selectedRow.overrides > 0

    function syncSelection() {
        let index = -1
        for (let i = 0; i < rows.length; ++i)
            if (rows[i].id === selectedId) { index = i; break }
        picker.currentIndex = index
    }

    function refresh() {
        rows = SettingsController.mappingPickerRows()
        selectedId = SettingsController.mappingTargetId
        Qt.callLater(syncSelection)
    }

    function openTarget(target) {
        const result = target
            ? SettingsController.addMappingTarget(target, "")
            : { ok: true, message: "" }
        message = result.message
        if (!result.ok) return
        const switched = SettingsController.selectMappingTarget(target)
        message = switched.message
        if (switched.ok) root.accept()
    }

    function applySelected() {
        const row = selectedRow
        if (!row) { message = qsTr("请先选择一个映射对象。"); return }
        if (!row.configured && row.id !== "") { openTarget(row.id); return }
        const result = SettingsController.selectMappingTarget(row.id)
        message = result.message
        if (result.ok) root.accept()
    }

    onAboutToShow: refresh()
    onSelectedIdChanged: Qt.callLater(syncSelection)

    contentItem: ColumnLayout {
        spacing: root.tokens.spacingSmall
        UiLabel {
            tokens: root.tokens; kind: bodyKind
            Layout.fillWidth: true
            text: qsTr("现在前台：%1").arg(
                SettingsController.currentForegroundApplication() || qsTr("未能识别"))
        }
        SelectionComboBox {
            id: picker
            objectName: "mappingTargetPicker"
            tokens: root.tokens
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            model: root.rows
            textRole: "label"
            currentIndex: -1
            displayText: root.selectedRow ? root.selectedRow.label : qsTr("请选择映射对象")
            onActivated: index => {
                root.message = ""
                root.selectedId = model[index].id
            }
            onModelChanged: Qt.callLater(root.syncSelection)
            onCountChanged: Qt.callLater(root.syncSelection)
        }
        UiLabel {
            tokens: root.tokens; kind: noteKind
            Layout.fillWidth: true
            visible: text.length > 0
            text: root.selectedRow ? (root.selectedRow.detail || "") : qsTr("列表上方是已配置的应用，下方是当前正在运行的程序。")
            textFormat: Text.PlainText
            wrapMode: Text.WrapAnywhere
        }
        UiLabel {
            objectName: "mappingTargetMessage"
            tokens: root.tokens; kind: noteKind
            Layout.fillWidth: true
            visible: text.length > 0
            text: root.message
            textFormat: Text.PlainText
            wrapMode: Text.WrapAnywhere
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: root.tokens.spacingSmall
            CompactButton {
                objectName: "mappingTargetToggleButton"
                tokens: root.tokens
                text: root.selectedEnabled ? qsTr("关闭独立映射") : qsTr("启用独立映射")
                visible: root.selectedConfigured
                enabled: !root.readOnly && root.selectedConfigured
                onClicked: {
                    const result = SettingsController.setMappingTargetEnabled(
                        root.selectedId, !root.selectedEnabled)
                    root.message = result.message
                    root.refresh()
                }
            }
            CompactButton {
                objectName: "mappingTargetResetButton"
                tokens: root.tokens
                text: qsTr("恢复跟随全局")
                visible: root.selectedConfigured
                enabled: !root.readOnly && root.selectedConfigured && root.selectedOverridden
                onClicked: resetConfirm.open()
            }
            Item { Layout.fillWidth: true }
            CompactButton {
                objectName: "mappingTargetDeleteButton"
                tokens: root.tokens
                danger: true
                text: qsTr("删除")
                visible: root.selectedConfigured
                enabled: !root.readOnly && root.selectedConfigured
                onClicked: {
                    const result = SettingsController.removeMappingTarget(root.selectedId)
                    root.message = result.message
                    root.selectedId = ""
                    root.refresh()
                }
            }
        }
        UiLabel {
            tokens: root.tokens; kind: noteKind
            Layout.fillWidth: true
            text: qsTr("只按程序区分，同一程序的不同窗口和网页无法分开。")
            wrapMode: Text.WordWrap
        }
    }

    footer: SettingsDialogFooter {
        tokens: root.tokens
        CompactButton {
            tokens: root.tokens
            text: qsTr("选择程序…")
            enabled: !root.readOnly
            onClicked: exeDialog.open()
        }
        Item { Layout.fillWidth: true }
        CompactButton {
            tokens: root.tokens
            text: qsTr("取消")
            enabled: root.dismissalEnabled
            compactMinimumWidth: tokens.buttonWidth4Chars
            onClicked: root.reject()
        }
        CompactButton {
            objectName: "mappingTargetApplyButton"
            tokens: root.tokens
            text: qsTr("编辑这个对象"); highlighted: true
            enabled: !root.readOnly
            onClicked: root.applySelected()
        }
    }

    FileDialog {
        id: exeDialog
        title: qsTr("选择要单独映射的程序")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("程序 (*.exe)"), qsTr("所有文件 (*)")]
        onAccepted: root.openTarget(selectedFile.toString().replace(/\\/g, "/"))
    }

    SettingsDialog {
        id: resetConfirm
        objectName: "mappingTargetResetConfirm"
        tokens: root.tokens
        title: qsTr("恢复跟随全局？")
        standardButtons: Dialog.Ok | Dialog.Cancel
        contentItem: DialogInfo {
            tokens: root.tokens; kind: bodyKind
            textFormat: Text.PlainText
            text: qsTr("清除“%1”单独设置的全部按键，之后它和所有应用一样按全局映射响应。")
                .arg(root.selectedRow ? root.selectedRow.label : "")
            wrapMode: Text.WrapAnywhere
        }
        onAccepted: {
            const result = SettingsController.resetMappingTarget(root.selectedId)
            root.message = result.message
            root.refresh()
        }
    }
}
