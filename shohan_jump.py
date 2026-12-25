# -*- coding: utf-8 -*-
"""
ShohanJump 3
A QGIS plugin
This plugin shows specific Shohan and filters by office name.
version              : 3.2.2
copyright            : (C) 2026 by Hokkaido IT Team
"""

from qgis.PyQt.QtCore import QSettings, QTranslator, QCoreApplication
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QToolBar
from qgis.utils import iface
from qgis.core import QgsVectorLayer
from qgis.core import QgsProject, QgsMapLayer, QgsExpression, QgsCoordinateTransform
from .shohan_jump_dialog import ShohanJumpDialog
from .rindo_jump.rindo_jump import RindoJump
import os.path

class ShohanJump:
    """QGIS Plugin Implementation."""

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        locale = QSettings().value('locale/userLocale')
        locale_path = os.path.join(self.plugin_dir, 'i18n', 'ShohanJump_{}.qm'.format(locale))
        if os.path.exists(locale_path):
            self.translator = QTranslator()
            self.translator.load(locale_path)
            QCoreApplication.installTranslator(self.translator)
        self.actions = []
        self.menu = self.tr(u'国有林ツール')
        self.toolbar = None
        self.toolbar_created_by_plugin = False
        self.first_start = None
        self.dialog_running = False
        self.main_action = None
        self.settings_prefix = 'HokkaidoITTeam/ShohanJump3'
        self.restored_office_name = ''
        self.rindo_plugin = RindoJump(iface)

    def tr(self, message):
        return QCoreApplication.translate('ShohanJump3', message)

    def get_national_forest_toolbar(self):
        """既存の国有林ツールバーを探し、なければ新規作成する。"""
        if self.toolbar is not None:
            return self.toolbar
        main_window = self.iface.mainWindow()
        for toolbar in main_window.findChildren(QToolBar):
            if (toolbar.objectName() == 'NationalForestToolbar'
                    or toolbar.objectName() == '国有林ツールバー'
                    or toolbar.windowTitle() == '国有林ツールバー'):
                toolbar.setObjectName('NationalForestToolbar')
                toolbar.setWindowTitle('国有林ツールバー')
                self.toolbar = toolbar
                self.toolbar_created_by_plugin = False
                return toolbar
        toolbar = self.iface.addToolBar(u'国有林ツールバー')
        toolbar.setObjectName('NationalForestToolbar')
        toolbar.setWindowTitle('国有林ツールバー')
        self.toolbar = toolbar
        self.toolbar_created_by_plugin = True
        return toolbar

    def add_action(self, icon_path, text, callback, enabled_flag=True,
                   add_to_menu=True, add_to_toolbar=True, status_tip=None,
                   whats_this=None, parent=None):
        icon = QIcon(icon_path)
        action = QAction(icon, text, parent)
        action.triggered.connect(callback)
        action.setEnabled(enabled_flag)
        if status_tip is not None:
            action.setStatusTip(status_tip)
        if whats_this is not None:
            action.setWhatsThis(whats_this)
        if add_to_toolbar:
            self.get_national_forest_toolbar().addAction(action)
        if add_to_menu:
            self.iface.addPluginToMenu(self.menu, action)
        self.actions.append(action)
        return action

    def initGui(self):
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon.png')
        self.main_action = self.add_action(icon_path, text=self.tr(u'小班JUMP3'), callback=self.run, parent=self.iface.mainWindow())
        self.first_start = True
        self.dlg = ShohanJumpDialog()
        self.rindo_plugin.initGui()

    def unload(self):
        self.rindo_plugin.unload()
        for action in self.actions:
            self.iface.removePluginMenu(self.tr(u'国有林ツール'), action)
            if self.toolbar is not None:
                self.toolbar.removeAction(action)
        if self.toolbar is not None and self.toolbar_created_by_plugin and not self.toolbar.actions():
            self.toolbar.deleteLater()
        self.toolbar = None
        self.toolbar_created_by_plugin = False

    def setting_key(self, name):
        return '{}/{}'.format(self.settings_prefix, name)

    def bool_setting(self, name, default=False):
        """QSettingsの文字列・数値・bool表現を安全にboolへ変換する。"""
        value = QSettings().value(self.setting_key(name), default)
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ('1', 'true', 'yes', 'on')

    def restore_layer_setting(self):
        """前回使用した小班区画レイヤをID、データソース、名称の順で復元する。"""
        settings = QSettings()
        layer_id = str(settings.value(self.setting_key('layerId'), '') or '')
        layer_source = str(settings.value(self.setting_key('layerSource'), '') or '')
        layer_name = str(settings.value(self.setting_key('layerName'), '') or '')
        layers = [layer for layer in QgsProject.instance().mapLayers().values()
                  if layer.type() == QgsMapLayer.LayerType.VectorLayer]

        target = None
        if layer_id:
            target = QgsProject.instance().mapLayer(layer_id)
            if target is not None and target.type() != QgsMapLayer.LayerType.VectorLayer:
                target = None
        if target is None and layer_source:
            target = next((layer for layer in layers if layer.source() == layer_source), None)
        if target is None and layer_name:
            target = next((layer for layer in layers if layer.name() == layer_name), None)
        if target is None:
            target = next((layer for layer in layers if layer.name() == '小班区画'), None)
        if target is None:
            target = next((layer for layer in layers if '小班区画' in layer.name()), None)
        if target is not None:
            self.dlg.shohankukaku.setLayer(target)

    def restore_input_settings(self):
        """前回の入力状態をダイアログへ復元する。"""
        settings = QSettings()
        self.restore_layer_setting()
        self.restored_office_name = str(
            settings.value(self.setting_key('officeName'), '') or ''
        ).strip()
        try:
            rinpan = int(settings.value(self.setting_key('rinpan'), 10))
        except (TypeError, ValueError):
            rinpan = 10
        self.dlg.rinpan.setValue(rinpan)
        self.dlg.shohan.setText(str(
            settings.value(self.setting_key('shohan'), '') or ''
        ))
        self.dlg.keep_selection.setChecked(
            self.bool_setting('keepSelection', False)
        )
        self.dlg.fixed_scale.setChecked(
            self.bool_setting('fixedScale', False)
        )
        settings = QSettings()
        close_key = self.setting_key('closeFormAfterZoom')
        if settings.contains(close_key):
            close_form = self.bool_setting('closeFormAfterZoom', True)
        elif settings.contains(self.setting_key('keepFormOpen')):
            # 旧3.1.3設定から意味を反転して移行する。
            close_form = not self.bool_setting('keepFormOpen', False)
        else:
            close_form = True
        self.dlg.close_form_after_zoom.setChecked(close_form)

    def save_input_settings(self):
        """現在の入力状態をQSettingsへ保存する。"""
        settings = QSettings()
        layer = self.dlg.shohankukaku.currentLayer()
        if layer is not None:
            settings.setValue(self.setting_key('layerId'), layer.id())
            settings.setValue(self.setting_key('layerName'), layer.name())
            settings.setValue(self.setting_key('layerSource'), layer.source())
        else:
            settings.remove(self.setting_key('layerId'))
            settings.remove(self.setting_key('layerName'))
            settings.remove(self.setting_key('layerSource'))
        settings.setValue(
            self.setting_key('officeName'),
            self.dlg.shomeisho.currentText().strip()
        )
        settings.setValue(self.setting_key('rinpan'), self.dlg.rinpan.value())
        settings.setValue(self.setting_key('shohan'), self.dlg.shohan.text())
        settings.setValue(
            self.setting_key('keepSelection'),
            self.dlg.keep_selection.isChecked()
        )
        settings.setValue(
            self.setting_key('fixedScale'),
            self.dlg.fixed_scale.isChecked()
        )
        settings.setValue(
            self.setting_key('closeFormAfterZoom'),
            self.dlg.close_form_after_zoom.isChecked()
        )
        settings.remove(self.setting_key('keepFormOpen'))

    def run(self):
        if self.dialog_running:
            if hasattr(self, 'dlg') and self.dlg is not None:
                self.dlg.raise_()
                self.dlg.activateWindow()
            return
        self.dialog_running = True
        if self.main_action is not None:
            self.main_action.setEnabled(False)
        try:
            def deselect_all_features():
                for layer in QgsProject.instance().mapLayers().values():
                    if layer.type() == QgsMapLayer.LayerType.VectorLayer and layer.selectedFeatureCount() > 0:
                        layer.removeSelection()

            def preferred_field(layer, names):
                """候補名のうちレイヤに存在する最初のフィールド名を返す。"""
                if layer is None:
                    return None
                available = [field.name() for field in layer.fields()]
                return next((name for name in names if name in available), None)

            def select_features(layer, field_d, value_d, field_a, value_a, field_b, value_b, field_c):
                conditions = []
                if value_d.strip():
                    conditions.append("{} = {}".format(QgsExpression.quotedColumnRef(field_d), QgsExpression.quotedString(value_d.strip())))
                conditions.append("{} = {}".format(QgsExpression.quotedColumnRef(field_a), value_a))
                base_expr = ' and '.join(conditions)
                if value_b.strip() == '':
                    layer.selectByExpression(base_expr)
                else:
                    characters = len(value_b)
                    i = 0
                    while i < characters:
                        ShohanEdaban = 0
                        s = 0
                        if i + 2 < characters and value_b[i+1].isdigit() and value_b[i+2].isdigit():
                            ShohanEdaban = value_b[i+1:i+3]
                            s = 2
                        elif i + 1 < characters and value_b[i+1].isdigit():
                            ShohanEdaban = value_b[i+1]
                            s = 1
                        expr = (
                            f"{base_expr} and "
                            f"{QgsExpression.quotedColumnRef(field_b)} LIKE "
                            f"{QgsExpression.quotedString(value_b[i] + '%')} and "
                            f"{QgsExpression.quotedColumnRef(field_c)} = {ShohanEdaban}"
                        )
                        layer.selectByExpression(expr, QgsVectorLayer.SelectBehavior.AddToSelection)
                        i += 1 + s

            def set_default_shohankukaku_layer():
                current_layer = self.dlg.shohankukaku.currentLayer()
                if current_layer is not None and current_layer.name() == '小班区画':
                    return
                exact_match = None
                partial_match = None
                for candidate in QgsProject.instance().mapLayers().values():
                    if candidate.type() != QgsMapLayer.LayerType.VectorLayer:
                        continue
                    if candidate.name() == '小班区画':
                        exact_match = candidate
                        break
                    if partial_match is None and '小班区画' in candidate.name():
                        partial_match = candidate
                target_layer = exact_match or partial_match
                if target_layer is not None:
                    self.dlg.shohankukaku.setLayer(target_layer)

            def populate_shomeisho(layer=None, preferred_text=None):
                if layer is None:
                    layer = self.dlg.shohankukaku.currentLayer()
                if preferred_text is None:
                    preferred_text = self.dlg.shomeisho.currentText().strip()
                preferred_text = str(preferred_text or '').strip()
                self.dlg.shomeisho.blockSignals(True)
                self.dlg.shomeisho.clear()
                self.dlg.shomeisho.addItem('')
                values = []
                if layer is not None and layer.type() == QgsMapLayer.LayerType.VectorLayer and '署名称' in [field.name() for field in layer.fields()]:
                    idx = layer.fields().indexFromName('署名称')
                    values = sorted({str(value) for value in layer.uniqueValues(idx)
                                     if value not in [None, '']})
                    self.dlg.shomeisho.addItems(values)
                if preferred_text and preferred_text in values:
                    self.dlg.shomeisho.setCurrentIndex(
                        self.dlg.shomeisho.findText(preferred_text)
                    )
                elif values:
                    self.dlg.shomeisho.setCurrentIndex(1)
                else:
                    self.dlg.shomeisho.setCurrentIndex(0)
                self.dlg.shomeisho.blockSignals(False)

            def jump_the_shohan(layer):
                """縮尺固定ONなら現縮尺を維持し、OFFなら選択地物全体を表示する。"""
                canvas = iface.mapCanvas()
                extent = layer.boundingBoxOfSelected()
                if extent.isNull() or extent.isEmpty():
                    return
                destination_crs = canvas.mapSettings().destinationCrs()
                if layer.crs() != destination_crs:
                    transform = QgsCoordinateTransform(layer.crs(), destination_crs, QgsProject.instance())
                    extent = transform.transformBoundingBox(extent)
                if self.dlg.fixed_scale.isChecked():
                    current_scale = canvas.scale()
                    canvas.setCenter(extent.center())
                    canvas.zoomScale(current_scale)
                else:
                    extent.scale(1.15)
                    canvas.setExtent(extent)
                canvas.refresh()

            self.restore_input_settings()
            set_default_shohankukaku_layer()
            populate_shomeisho(preferred_text=self.restored_office_name)
            try:
                self.dlg.shohankukaku.layerChanged.disconnect()
            except (TypeError, RuntimeError):
                pass
            self.dlg.shohankukaku.layerChanged.connect(populate_shomeisho)

            def execute_jump():
                # OKボタンではダイアログを閉じず、検索と地図移動だけを実行する。
                self.save_input_settings()
                selected_features = 0
                layer = self.dlg.shohankukaku.currentLayer()
                field_d = '署名称'
                value_d = self.dlg.shomeisho.currentText()
                field_a = '林班主番'
                value_a = self.dlg.rinpan.value()
                field_b = preferred_field(layer, ['小班名', '小班名称'])
                value_b = self.dlg.shohan.text()
                field_c = '小班枝番'
                translation_table = str.maketrans({chr(0xFF01 + i): chr(0x21 + i) for i in range(94)})
                value_b = value_b.translate(translation_table)
                if layer is not None and layer.type() == QgsMapLayer.LayerType.VectorLayer:
                    if not field_b:
                        self.dlg.label_5.setText('「小班名」または「小班名称」フィールドがありません。')
                        self.dlg.label_5.setStyleSheet('QLabel { color : red; }')
                        return
                    deselect_all_features()
                    select_features(layer, field_d, value_d, field_a, value_a, field_b, value_b, field_c)
                    selected_features = layer.selectedFeatureCount()
                if selected_features:
                    jump_the_shohan(layer)
                    if not self.dlg.keep_selection.isChecked():
                        layer.removeSelection()
                    comment = ''
                else:
                    comment = '小班が存在しません。'
                self.dlg.label_5.setText(comment)
                self.dlg.label_5.setStyleSheet('QLabel { color : red; }')

            def execute_jump_with_form_option():
                execute_jump()
                if self.dlg.close_form_after_zoom.isChecked():
                    self.dlg.accept()

            try:
                self.dlg.button_box.accepted.disconnect()
            except (TypeError, RuntimeError):
                pass
            self.dlg.button_box.accepted.connect(execute_jump_with_form_option)
            self.dlg.show()
            self.dlg.exec()
            self.save_input_settings()
        finally:
            self.dialog_running = False
            if self.main_action is not None:
                self.main_action.setEnabled(True)
