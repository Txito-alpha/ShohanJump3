# -*- coding: utf-8 -*-
"""Rindo Jump dialog (tabbed, multi-layer)"""
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QDialogButtonBox,
                                 QComboBox, QLabel, QCheckBox, QWidget, QTabWidget, QToolButton, QTabBar)
from qgis.gui import QgsMapLayerComboBox, QgsFieldComboBox
from qgis.core import QgsMapLayerProxyModel


class RindoJumpTab(QWidget):
    """1タブ = 1つの道路レイヤの検索条件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.custom_title = ''   # 空ならレイヤ名をタブ名に使う
        self.values_loaded = False  # 候補値（署コード・路線名）を読み込んだか（遅延読み込み用）
        form = QFormLayout(self)
        self.layerCombo = QgsMapLayerComboBox(self)
        self.layerCombo.setFilters(QgsMapLayerProxyModel.Filter.VectorLayer)
        form.addRow('林道レイヤ', self.layerCombo)
        self.officeFieldCombo = QgsFieldComboBox(self); self.officeFieldCombo.setAllowEmptyFieldName(False)
        form.addRow('署情報フィールド', self.officeFieldCombo)
        self.officeCodeCombo = QComboBox(self); self.officeCodeCombo.setEditable(True)
        self.officeCodeCombo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        form.addRow('署コード／署名称', self.officeCodeCombo)
        self.roadFieldCombo = QgsFieldComboBox(self); self.roadFieldCombo.setAllowEmptyFieldName(False)
        form.addRow('路線名フィールド', self.roadFieldCombo)
        self.roadNameCombo = QComboBox(self); self.roadNameCombo.setEditable(True)
        self.roadNameCombo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        form.addRow('路線名', self.roadNameCombo)
        self.layerCombo.layerChanged.connect(self.officeFieldCombo.setLayer)
        self.layerCombo.layerChanged.connect(self.roadFieldCombo.setLayer)


class RindoJumpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('林道Jump'); self.resize(450, 360)
        layout = QVBoxLayout(self)

        self.tabWidget = QTabWidget(self)
        self.tabWidget.setTabsClosable(False)  # 閉じるボタンは attachCloseButton() で「×」を付ける
        self.tabWidget.setMovable(True)
        self.tabWidget.setUsesScrollButtons(True)
        self.tabWidget.setToolTip('タブ名をダブルクリックすると名前を変更できます。')
        corner = QWidget(self.tabWidget)
        corner_layout = QHBoxLayout(corner); corner_layout.setContentsMargins(0, 0, 0, 0); corner_layout.setSpacing(2)
        self.addTabButton = QToolButton(corner); self.addTabButton.setText('＋')
        self.addTabButton.setToolTip('道路レイヤのタブを追加')
        self.renameTabButton = QToolButton(corner); self.renameTabButton.setText('名前')
        self.renameTabButton.setToolTip('現在のタブ名を変更（空欄でレイヤ名に戻す）')
        corner_layout.addWidget(self.addTabButton); corner_layout.addWidget(self.renameTabButton)
        self.tabWidget.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        layout.addWidget(self.tabWidget)

        self.selectFeaturesCheckBox = QCheckBox('ズーム時に地物を選択', self)
        self.selectFeaturesCheckBox.setChecked(False)
        self.selectFeaturesCheckBox.setToolTip('オンの場合、ズーム後も対象地物を選択状態にします。')
        layout.addWidget(self.selectFeaturesCheckBox)
        self.closeAfterZoomCheckBox = QCheckBox('ズーム後にフォームを閉じる', self)
        self.closeAfterZoomCheckBox.setChecked(True)
        self.closeAfterZoomCheckBox.setToolTip('オフの場合、ズーム後もフォームを表示して続けて検索できます。')
        layout.addWidget(self.closeAfterZoomCheckBox)
        self.lockScaleCheckBox = QCheckBox('キャンバスの縮尺を固定', self)
        self.lockScaleCheckBox.setChecked(False)
        self.lockScaleCheckBox.setToolTip('オンの場合、現在の縮尺を維持して対象地物の中心へ移動します。')
        layout.addWidget(self.lockScaleCheckBox)

        layout.addWidget(QLabel('表示中のタブのレイヤで、署コードまたは署名称＋路線名の完全一致で検索します。', self))
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, self)
        self.button_box.accepted.connect(self.accept); self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    # --- helpers -------------------------------------------------------
    def attachCloseButton(self, tab):
        """タブ右端に標準の「×」ボタンを付ける（押すと tabCloseRequested を発行）。"""
        button = QToolButton(self.tabWidget.tabBar())
        button.setText('×')
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.ArrowCursor)
        button.setToolTip('このタブを閉じる')
        button.setFixedSize(18, 18)
        button.clicked.connect(
            lambda _checked=False, t=tab: self.tabWidget.tabCloseRequested.emit(self.tabWidget.indexOf(t))
        )
        self.tabWidget.tabBar().setTabButton(
            self.tabWidget.indexOf(tab), QTabBar.ButtonPosition.RightSide, button
        )

    def tabs(self):
        return [self.tabWidget.widget(i) for i in range(self.tabWidget.count())]

    def current_tab(self):
        return self.tabWidget.currentWidget()
