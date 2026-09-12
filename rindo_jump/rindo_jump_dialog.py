# -*- coding: utf-8 -*-
from qgis.PyQt.QtGui import QIntValidator
from qgis.PyQt.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QDialogButtonBox,
                                 QComboBox,QLabel,QCheckBox)
from qgis.gui import QgsMapLayerComboBox,QgsFieldComboBox
from qgis.core import QgsMapLayerProxyModel

class RindoJumpDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('林道Jump'); self.resize(410,310)
        layout=QVBoxLayout(self); form=QFormLayout()
        self.layerCombo=QgsMapLayerComboBox(self)
        self.layerCombo.setFilters(QgsMapLayerProxyModel.VectorLayer)
        form.addRow('林道レイヤ',self.layerCombo)
        self.officeFieldCombo=QgsFieldComboBox(self); self.officeFieldCombo.setAllowEmptyFieldName(False)
        form.addRow('署コードフィールド',self.officeFieldCombo)
        self.officeCodeCombo=QComboBox(self); self.officeCodeCombo.setEditable(True)
        self.officeCodeCombo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.officeCodeCombo.lineEdit().setValidator(QIntValidator(self.officeCodeCombo))
        form.addRow('署コード',self.officeCodeCombo)
        self.roadFieldCombo=QgsFieldComboBox(self); self.roadFieldCombo.setAllowEmptyFieldName(False)
        form.addRow('林道名フィールド',self.roadFieldCombo)
        self.roadNameCombo=QComboBox(self); self.roadNameCombo.setEditable(True)
        self.roadNameCombo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        form.addRow('林道名',self.roadNameCombo)
        layout.addLayout(form)

        self.selectFeaturesCheckBox=QCheckBox('ズーム時に地物を選択',self)
        self.selectFeaturesCheckBox.setChecked(False)
        self.selectFeaturesCheckBox.setToolTip('オンの場合、ズーム後も対象地物を選択状態にします。')
        layout.addWidget(self.selectFeaturesCheckBox)
        self.closeAfterZoomCheckBox=QCheckBox('ズーム後にフォームを閉じる',self)
        self.closeAfterZoomCheckBox.setChecked(True)
        self.closeAfterZoomCheckBox.setToolTip('オフの場合、ズーム後もフォームを表示して続けて検索できます。')
        layout.addWidget(self.closeAfterZoomCheckBox)
        self.lockScaleCheckBox=QCheckBox('キャンバスの縮尺を固定',self)
        self.lockScaleCheckBox.setChecked(False)
        self.lockScaleCheckBox.setToolTip('オンの場合、現在の縮尺を維持して対象地物の中心へ移動します。')
        layout.addWidget(self.lockScaleCheckBox)

        layout.addWidget(QLabel('署コード＋林道名の完全一致で検索します。',self))
        self.button_box=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel,self)
        self.button_box.accepted.connect(self.accept); self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)
        self.layerCombo.layerChanged.connect(self.officeFieldCombo.setLayer)
        self.layerCombo.layerChanged.connect(self.roadFieldCombo.setLayer)
