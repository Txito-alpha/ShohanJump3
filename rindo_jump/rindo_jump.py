# -*- coding: utf-8 -*-
"""Rindo Jump 1.2.0 (tabbed / multiple road layers)"""
import os
from functools import partial
from qgis.PyQt.QtCore import Qt, QSettings
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (QAction, QMessageBox, QCompleter, QToolBar, QDialog,
                                 QInputDialog, QLineEdit)
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeatureRequest, QgsExpression,
                       Qgis, QgsRectangle, QgsCoordinateTransform)
from .rindo_jump_dialog import RindoJumpDialog, RindoJumpTab
from . import office_codes

SETTINGS_GROUP = 'HokkaidoITTeam/RindoJump'
TABS_GROUP = SETTINGS_GROUP + '/tabs'
TOOLBAR_TITLE = '国有林ツールバー'; TOOLBAR_OBJECT_NAME = 'NationalForestToolbar'
ZOOM_MARGIN_RATIO = 0.10; MIN_EXTENT_SIZE = 1.0
MAX_TABS = 20
TAB_KEYS = ('layer_id', 'layer_name', 'office_field', 'office_code', 'road_field', 'road_name', 'title')
OFFICE_FIELD_CANDIDATES = ['署コード', '署名称', '森林管理署', '署CD', '署コード番号']
ROAD_FIELD_CANDIDATES = ['林道名', '路線名', '名称', 'name', 'Name']


class RindoJump:
    def __init__(self, iface):
        self.iface = iface; self.plugin_dir = os.path.dirname(__file__)
        self.action = None; self.toolbar = None; self.dlg = None; self._is_dialog_open = False

    def initGui(self):
        self.action = QAction(QIcon(os.path.join(self.plugin_dir, 'icon.png')), '林道Jump', self.iface.mainWindow())
        self.action.setObjectName('RindoJumpAction'); self.action.triggered.connect(self.run)
        self.toolbar = self._get_toolbar(); self.toolbar.addAction(self.action)
        self.iface.addPluginToMenu('国有林ツール', self.action)

    def unload(self):
        if self.action:
            self.iface.removePluginMenu('国有林ツール', self.action)
            if self.toolbar: self.toolbar.removeAction(self.action)

    def _get_toolbar(self):
        mw = self.iface.mainWindow(); tb = mw.findChild(QToolBar, TOOLBAR_OBJECT_NAME)
        if tb is None:
            for x in mw.findChildren(QToolBar):
                if x.windowTitle() == TOOLBAR_TITLE or x.objectName() == TOOLBAR_TITLE: tb = x; break
        if tb is None: tb = self.iface.addToolBar(TOOLBAR_TITLE)
        tb.setObjectName(TOOLBAR_OBJECT_NAME); tb.setWindowTitle(TOOLBAR_TITLE); return tb

    # ------------------------------------------------------------------
    def run(self):
        if self._is_dialog_open:
            self.dlg.raise_(); self.dlg.activateWindow(); return
        self.dlg = RindoJumpDialog(self.iface.mainWindow()); self._is_dialog_open = True
        if self.action is not None:
            self.action.setEnabled(False)
        try:
            self.dlg.addTabButton.clicked.connect(self._on_add_tab_clicked)
            self.dlg.renameTabButton.clicked.connect(self._on_rename_current_tab)
            self.dlg.tabWidget.tabBarDoubleClicked.connect(self._on_rename_tab)
            self.dlg.tabWidget.tabCloseRequested.connect(self._on_close_tab)
            self.dlg.tabWidget.currentChanged.connect(self._on_current_tab_changed)
            self._restore_ui_state()
            while True:
                result = self.dlg.exec()
                self._save_dialog_geometry()
                if result != QDialog.DialogCode.Accepted:
                    # キャンセル時も、タブ構成（レイヤ・フィールド・入力値）は記録しておく
                    self._save_ui_state()
                    break
                self._save_ui_state()
                if not self._jump_to_rindo(self.dlg.current_tab()):
                    continue
                if self.dlg.closeAfterZoomCheckBox.isChecked(): break
        finally:
            self._is_dialog_open = False
            if self.action is not None:
                self.action.setEnabled(True)
            if self.dlg is not None: self.dlg.deleteLater()
            self.dlg = None

    def _settings(self): return QSettings()

    # --- tab management ------------------------------------------------
    def _create_tab(self, state=None, make_current=False):
        """state: dict(layer_id, layer_name, office_field, office_code, road_field, road_name, title)"""
        state = state or {}
        tab = RindoJumpTab(self.dlg.tabWidget)
        tab.custom_title = state.get('title', '') or ''
        layer = self._resolve_layer(state.get('layer_id', ''), state.get('layer_name', ''))
        if layer is None:
            # 未設定、または記録したレイヤがプロジェクトに無い場合は既定のレイヤを使う
            layer = self._find_default_rindo_layer(exclude=self._used_layer_ids())
        if layer is not None:
            tab.layerCombo.setLayer(layer)
            tab.officeFieldCombo.setLayer(layer); tab.roadFieldCombo.setLayer(layer)
            self._set_field(tab.officeFieldCombo, layer, [state.get('office_field', '')] + OFFICE_FIELD_CANDIDATES)
            self._set_field(tab.roadFieldCombo, layer, [state.get('road_field', '')] + ROAD_FIELD_CANDIDATES)
        tab.officeCodeCombo.setCurrentText(state.get('office_code', '') or '')
        tab.roadNameCombo.setCurrentText(state.get('road_name', '') or '')
        # シグナルは初期値設定の後で接続（復元時に全タブの候補値を一度に読み込まないため）
        tab.layerCombo.layerChanged.connect(partial(self._on_layer_changed, tab))
        tab.officeFieldCombo.fieldChanged.connect(partial(self._on_office_field_changed, tab))
        tab.roadFieldCombo.fieldChanged.connect(partial(self._on_road_field_changed, tab))
        index = self.dlg.tabWidget.addTab(tab, '')
        self.dlg.attachCloseButton(tab)
        self._update_tab_title(tab)
        if make_current: self.dlg.tabWidget.setCurrentIndex(index)
        return tab

    def _used_layer_ids(self):
        if not self.dlg: return set()
        ids = set()
        for t in self.dlg.tabs():
            layer = t.layerCombo.currentLayer()
            if isinstance(layer, QgsVectorLayer): ids.add(layer.id())
        return ids

    def _tab_title(self, tab):
        if tab.custom_title: return tab.custom_title
        layer = tab.layerCombo.currentLayer()
        if isinstance(layer, QgsVectorLayer): return layer.name()
        return 'タブ{}'.format(self.dlg.tabWidget.indexOf(tab) + 1)

    def _update_tab_title(self, tab):
        if not self.dlg: return
        index = self.dlg.tabWidget.indexOf(tab)
        if index < 0: return
        title = self._tab_title(tab)
        self.dlg.tabWidget.setTabText(index, title)
        layer = tab.layerCombo.currentLayer()
        self.dlg.tabWidget.setTabToolTip(index, layer.name() if isinstance(layer, QgsVectorLayer) else '')

    def _on_add_tab_clicked(self):
        if self.dlg.tabWidget.count() >= MAX_TABS:
            QMessageBox.information(self.dlg, '林道Jump', 'タブは最大{}個までです。'.format(MAX_TABS)); return
        tab = self._create_tab(make_current=True)
        self._ensure_values_loaded(tab)

    def _on_rename_current_tab(self):
        self._on_rename_tab(self.dlg.tabWidget.currentIndex())

    def _on_rename_tab(self, index):
        if index < 0: return
        tab = self.dlg.tabWidget.widget(index)
        text, ok = QInputDialog.getText(self.dlg, '林道Jump', 'タブ名（空欄でレイヤ名を表示）:',
                                        QLineEdit.EchoMode.Normal, tab.custom_title or self._tab_title(tab))
        if not ok: return
        text = text.strip()
        layer = tab.layerCombo.currentLayer()
        # レイヤ名と同じ名前が入力された場合は「自動」扱いにする
        if isinstance(layer, QgsVectorLayer) and text == layer.name(): text = ''
        tab.custom_title = text
        self._update_tab_title(tab)

    def _on_close_tab(self, index):
        if self.dlg.tabWidget.count() <= 1:
            QMessageBox.information(self.dlg, '林道Jump', '最後のタブは削除できません。'); return
        tab = self.dlg.tabWidget.widget(index)
        answer = QMessageBox.question(self.dlg, '林道Jump', 'タブ「{}」を削除しますか？'.format(self._tab_title(tab)),
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes: return
        self.dlg.tabWidget.removeTab(index)
        tab.deleteLater()
        for t in self.dlg.tabs(): self._update_tab_title(t)

    def _on_current_tab_changed(self, index):
        if not self.dlg or index < 0: return
        self._ensure_values_loaded(self.dlg.tabWidget.widget(index))

    def _ensure_values_loaded(self, tab):
        if tab is not None and not tab.values_loaded:
            self._refresh_office_codes(tab); self._refresh_road_names(tab)

    # --- settings ------------------------------------------------------
    def _resolve_layer(self, layer_id, layer_name):
        if layer_id:
            candidate = QgsProject.instance().mapLayer(layer_id)
            if isinstance(candidate, QgsVectorLayer): return candidate
        if layer_name:
            for candidate in QgsProject.instance().mapLayers().values():
                if isinstance(candidate, QgsVectorLayer) and candidate.name() == layer_name: return candidate
        return None

    def _load_tab_states(self, s):
        count = s.value(TABS_GROUP + '/count', -1, type=int)
        if count is None or count < 0:
            # 旧バージョン（単一レイヤ）の設定から移行
            legacy = {k: s.value(SETTINGS_GROUP + '/' + k, '', type=str) for k in TAB_KEYS if k != 'title'}
            return [legacy], 0
        states = []
        for i in range(min(count, MAX_TABS)):
            states.append({k: s.value('{}/{}/{}'.format(TABS_GROUP, i, k), '', type=str) for k in TAB_KEYS})
        current = s.value(TABS_GROUP + '/current', 0, type=int) or 0
        return states, current

    def _restore_ui_state(self):
        s = self._settings(); geometry = s.value(SETTINGS_GROUP + '/dialog_geometry')
        if geometry: self.dlg.restoreGeometry(geometry)
        states, current = self._load_tab_states(s)
        self.dlg.tabWidget.blockSignals(True)
        for state in states: self._create_tab(state)
        if self.dlg.tabWidget.count() == 0: self._create_tab()
        current = max(0, min(current, self.dlg.tabWidget.count() - 1))
        self.dlg.tabWidget.setCurrentIndex(current)
        self.dlg.tabWidget.blockSignals(False)
        self._ensure_values_loaded(self.dlg.current_tab())
        self.dlg.selectFeaturesCheckBox.setChecked(s.value(SETTINGS_GROUP + '/select_features', False, type=bool))
        self.dlg.closeAfterZoomCheckBox.setChecked(s.value(SETTINGS_GROUP + '/close_after_zoom', True, type=bool))
        self.dlg.lockScaleCheckBox.setChecked(s.value(SETTINGS_GROUP + '/lock_scale', False, type=bool))

    def _tab_state(self, tab):
        layer = tab.layerCombo.currentLayer()
        return {
            'layer_id': layer.id() if isinstance(layer, QgsVectorLayer) else '',
            'layer_name': layer.name() if isinstance(layer, QgsVectorLayer) else '',
            'office_field': tab.officeFieldCombo.currentField(),
            'office_code': self._office_raw(tab),
            'road_field': tab.roadFieldCombo.currentField(),
            'road_name': tab.roadNameCombo.currentText().strip(),
            'title': tab.custom_title,
        }

    def _save_ui_state(self):
        s = self._settings()
        s.remove(TABS_GROUP)
        tabs = self.dlg.tabs()
        for i, tab in enumerate(tabs):
            for k, v in self._tab_state(tab).items():
                s.setValue('{}/{}/{}'.format(TABS_GROUP, i, k), v)
        s.setValue(TABS_GROUP + '/count', len(tabs))
        s.setValue(TABS_GROUP + '/current', self.dlg.tabWidget.currentIndex())
        # 旧形式のキーにも現在のタブを書いておく（旧バージョンに戻した場合の互換用）
        cur = self.dlg.current_tab()
        if cur is not None:
            for k, v in self._tab_state(cur).items():
                if k != 'title':
                    s.setValue(SETTINGS_GROUP + '/' + k, v)
        s.setValue(SETTINGS_GROUP + '/select_features', self.dlg.selectFeaturesCheckBox.isChecked())
        s.setValue(SETTINGS_GROUP + '/close_after_zoom', self.dlg.closeAfterZoomCheckBox.isChecked())
        s.setValue(SETTINGS_GROUP + '/lock_scale', self.dlg.lockScaleCheckBox.isChecked())
        s.setValue(SETTINGS_GROUP + '/dialog_geometry', self.dlg.saveGeometry()); s.sync()

    def _save_dialog_geometry(self):
        s = self._settings(); s.setValue(SETTINGS_GROUP + '/dialog_geometry', self.dlg.saveGeometry()); s.sync()

    # --- layer / field handling ------------------------------------------
    def _vector_layers(self): return [x for x in QgsProject.instance().mapLayers().values() if isinstance(x, QgsVectorLayer)]

    def _find_default_rindo_layer(self, exclude=None):
        exclude = exclude or set()
        layers = self._vector_layers()
        unused = [x for x in layers if x.id() not in exclude]
        for pool in (unused, layers):
            for x in pool:
                if x.name().strip() == '林道': return x
            for x in pool:
                if '林道' in x.name(): return x
        active = self.iface.activeLayer()
        if isinstance(active, QgsVectorLayer) and active.id() not in exclude: return active
        if unused: return unused[0]
        return layers[0] if layers else None

    def _on_layer_changed(self, tab, layer):
        if not self.dlg: return
        self._update_tab_title(tab)
        if not isinstance(layer, QgsVectorLayer): return
        tab.officeFieldCombo.setLayer(layer); tab.roadFieldCombo.setLayer(layer)
        self._set_field(tab.officeFieldCombo, layer, OFFICE_FIELD_CANDIDATES)
        self._set_field(tab.roadFieldCombo, layer, ROAD_FIELD_CANDIDATES)
        self._refresh_office_codes(tab); self._refresh_road_names(tab)

    def _on_office_field_changed(self, tab, *args): self._refresh_office_codes(tab)

    def _on_road_field_changed(self, tab, *args): self._refresh_road_names(tab)

    def _set_field(self, combo, layer, names):
        available = [f.name() for f in layer.fields()]
        for name in names:
            if name and name in available: combo.setField(name); return

    def _unique_values(self, layer, field_name, integer_only=False):
        if not isinstance(layer, QgsVectorLayer) or not field_name: return []
        idx = layer.fields().indexFromName(field_name)
        if idx < 0: return []
        req = QgsFeatureRequest().setFlags(QgsFeatureRequest.Flag.NoGeometry); req.setSubsetOfAttributes([idx]); values = set()
        for f in layer.getFeatures(req):
            value = f[field_name]
            if value is None: continue
            text = str(value).strip()
            if not text or text.upper() == 'NULL': continue
            if integer_only:
                try: text = str(int(float(text)))
                except (TypeError, ValueError): continue
            values.add(text)
        return sorted(values, key=int) if integer_only else sorted(values)

    def _set_candidates(self, combo, values, contains=True):
        current = combo.currentText().strip(); combo.blockSignals(True); combo.clear(); combo.addItems(values)
        combo.setCurrentText(current if current else (values[0] if values else '')); combo.blockSignals(False)
        cp = QCompleter(values, combo); cp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        cp.setFilterMode(Qt.MatchFlag.MatchContains if contains else Qt.MatchFlag.MatchStartsWith); combo.setCompleter(cp)

    def _bureau(self):
        return self._settings().value(SETTINGS_GROUP + '/bureau', office_codes.DEFAULT_BUREAU, type=str)

    def _is_default_office_field(self, tab):
        """「署情報フィールド」が既定の検索（OFFICE_FIELD_CANDIDATES）で見つかる名前かどうか。"""
        return tab.officeFieldCombo.currentField() in OFFICE_FIELD_CANDIDATES

    def _office_raw(self, tab):
        """署コード欄の表示・入力を、検索に使う値（署コード等）に直す。

        署名への置換表示は、署情報フィールドが既定の候補に該当する場合だけ行う。
        それ以外のフィールドでは、欄の文字をそのまま値として使う。
        """
        combo = tab.officeCodeCombo
        if not getattr(tab, 'office_display', False):
            return combo.currentText().strip()
        known = [combo.itemData(i) for i in range(combo.count())]
        return office_codes.to_raw(combo.currentText(), known, self._bureau())

    def _set_office_candidates(self, tab, raw_values):
        """署コード欄の候補を設定する。既定の署情報フィールドなら「石狩森林管理署（100）」の形で表示（内部の値は署コード等のまま）。"""
        combo = tab.officeCodeCombo
        bureau = self._bureau()
        current_raw = self._office_raw(tab)  # 切替前の表示形式で値に戻す
        tab.office_display = self._is_default_office_field(tab)
        combo.blockSignals(True); combo.clear()
        for raw in raw_values:
            text = office_codes.to_display(raw, bureau) if tab.office_display else str(raw)
            combo.addItem(text, raw)
        if current_raw:
            index = combo.findData(current_raw)
            if index >= 0: combo.setCurrentIndex(index)
            else: combo.setCurrentText(current_raw)
        elif raw_values:
            combo.setCurrentIndex(0)
        else:
            combo.setCurrentText('')
        combo.blockSignals(False)
        cp = QCompleter([combo.itemText(i) for i in range(combo.count())], combo)
        cp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive); cp.setFilterMode(Qt.MatchFlag.MatchContains)
        combo.setCompleter(cp)

    def _refresh_office_codes(self, tab):
        if not self.dlg or tab is None: return
        layer = tab.layerCombo.currentLayer(); field_name = tab.officeFieldCombo.currentField()
        integer_only = isinstance(layer, QgsVectorLayer) and self._field_is_numeric(layer, field_name)
        self._set_office_candidates(tab, self._unique_values(layer, field_name, integer_only))
        tab.values_loaded = True

    def _refresh_road_names(self, tab):
        if not self.dlg or tab is None: return
        self._set_candidates(tab.roadNameCombo, self._unique_values(tab.layerCombo.currentLayer(), tab.roadFieldCombo.currentField()), True)
        tab.values_loaded = True

    def _field_is_numeric(self, layer, field_name):
        idx = layer.fields().indexFromName(field_name)
        if idx < 0: return False
        try: return layer.fields().field(idx).isNumeric()
        except Exception: return 'int' in layer.fields().field(idx).typeName().lower()

    # --- zoom ------------------------------------------------------------
    def _features_extent(self, layer, features):
        rect = QgsRectangle(); rect.setNull(); found = False
        for f in features:
            g = f.geometry()
            if g and not g.isEmpty(): rect.combineExtentWith(g.boundingBox()); found = True
        if not found: return None
        canvas = self.iface.mapCanvas(); dest = canvas.mapSettings().destinationCrs()
        if layer.crs().isValid() and dest.isValid() and layer.crs() != dest:
            rect = QgsCoordinateTransform(layer.crs(), dest, QgsProject.instance()).transformBoundingBox(rect)
        return rect

    def _zoom(self, layer, features, lock_scale):
        rect = self._features_extent(layer, features)
        if rect is None: return False
        canvas = self.iface.mapCanvas()
        if lock_scale:
            current_scale = canvas.scale(); canvas.setCenter(rect.center()); canvas.zoomScale(current_scale)
        else:
            width = max(rect.width(), MIN_EXTENT_SIZE); height = max(rect.height(), MIN_EXTENT_SIZE)
            rect.grow(max(width, height) * ZOOM_MARGIN_RATIO); canvas.setExtent(rect)
        canvas.refresh(); return True

    def _jump_to_rindo(self, tab):
        mw = self.iface.mainWindow()
        if tab is None: QMessageBox.warning(mw, '林道Jump', 'タブがありません。'); return False
        layer = tab.layerCombo.currentLayer(); office_field = tab.officeFieldCombo.currentField(); road_field = tab.roadFieldCombo.currentField()
        office_text = self._office_raw(tab); road_name = tab.roadNameCombo.currentText().strip()
        if not isinstance(layer, QgsVectorLayer): QMessageBox.warning(mw, '林道Jump', '林道レイヤを選択してください。'); return False
        if not office_field or not road_field: QMessageBox.warning(mw, '林道Jump', '署情報フィールドと路線名フィールドを選択してください。'); return False
        if not office_text or not road_name: QMessageBox.warning(mw, '林道Jump', '署コードまたは署名称と路線名を入力してください。'); return False
        if self._field_is_numeric(layer, office_field):
            try:
                office_value = str(int(float(office_text)))
            except ValueError:
                QMessageBox.warning(mw, '林道Jump', '選択した署情報フィールドは数値型です。署コードを整数で入力してください。'); return False
        else:
            office_value = QgsExpression.quotedValue(office_text)
        exp = '"{}" = {} AND "{}" = {}'.format(office_field.replace('"', '""'), office_value, road_field.replace('"', '""'), QgsExpression.quotedValue(road_name))
        features = list(layer.getFeatures(QgsFeatureRequest().setFilterExpression(exp)))
        layer.removeSelection()
        if not features: QMessageBox.information(mw, '林道Jump', '「{}」に該当する林道が見つかりませんでした。'.format(layer.name())); return False
        ids = [f.id() for f in features]
        if self.dlg.selectFeaturesCheckBox.isChecked(): layer.selectByIds(ids)
        self.iface.setActiveLayer(layer)
        if not self._zoom(layer, features, self.dlg.lockScaleCheckBox.isChecked()): self.iface.mapCanvas().zoomToSelected(layer)
        if not self.dlg.selectFeaturesCheckBox.isChecked(): layer.removeSelection()
        self.iface.messageBar().pushMessage('林道Jump', '[{}] {} 件を検索しました。'.format(self._tab_title(tab), len(features)), level=Qgis.MessageLevel.Success, duration=4)
        return True
