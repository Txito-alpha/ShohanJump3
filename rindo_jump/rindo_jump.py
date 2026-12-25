# -*- coding: utf-8 -*-
"""Rindo Jump 1.1.2"""
import os
from qgis.PyQt.QtCore import Qt,QSettings
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction,QMessageBox,QCompleter,QToolBar,QDialog
from qgis.core import (QgsProject,QgsVectorLayer,QgsFeatureRequest,QgsExpression,
                       Qgis,QgsRectangle,QgsCoordinateTransform)
from .rindo_jump_dialog import RindoJumpDialog

SETTINGS_GROUP='HokkaidoITTeam/RindoJump'
TOOLBAR_TITLE='国有林ツールバー'; TOOLBAR_OBJECT_NAME='NationalForestToolbar'
ZOOM_MARGIN_RATIO=0.10; MIN_EXTENT_SIZE=1.0

class RindoJump:
    def __init__(self,iface):
        self.iface=iface; self.plugin_dir=os.path.dirname(__file__)
        self.action=None; self.toolbar=None; self.dlg=None; self._is_dialog_open=False
    def initGui(self):
        self.action=QAction(QIcon(os.path.join(self.plugin_dir,'icon.png')),'林道Jump',self.iface.mainWindow())
        self.action.setObjectName('RindoJumpAction'); self.action.triggered.connect(self.run)
        self.toolbar=self._get_toolbar(); self.toolbar.addAction(self.action)
        self.iface.addPluginToMenu('国有林ツール',self.action)
    def unload(self):
        if self.action:
            self.iface.removePluginMenu('国有林ツール',self.action)
            if self.toolbar: self.toolbar.removeAction(self.action)
    def _get_toolbar(self):
        mw=self.iface.mainWindow(); tb=mw.findChild(QToolBar,TOOLBAR_OBJECT_NAME)
        if tb is None:
            for x in mw.findChildren(QToolBar):
                if x.windowTitle()==TOOLBAR_TITLE or x.objectName()==TOOLBAR_TITLE: tb=x; break
        if tb is None: tb=self.iface.addToolBar(TOOLBAR_TITLE)
        tb.setObjectName(TOOLBAR_OBJECT_NAME); tb.setWindowTitle(TOOLBAR_TITLE); return tb
    def run(self):
        if self._is_dialog_open:
            self.dlg.raise_(); self.dlg.activateWindow(); return
        self.dlg=RindoJumpDialog(self.iface.mainWindow()); self._is_dialog_open=True
        try:
            self.dlg.layerCombo.layerChanged.connect(self._on_layer_changed)
            self.dlg.officeFieldCombo.fieldChanged.connect(self._refresh_office_codes)
            self.dlg.roadFieldCombo.fieldChanged.connect(self._refresh_road_names)
            self._restore_ui_state()
            while True:
                result=self.dlg.exec()
                self._save_dialog_geometry()
                if result!=QDialog.DialogCode.Accepted: break
                self._save_ui_state()
                if not self._jump_to_rindo():
                    continue
                if self.dlg.closeAfterZoomCheckBox.isChecked(): break
        finally:
            self._is_dialog_open=False; self.dlg=None
    def _settings(self): return QSettings()
    def _restore_ui_state(self):
        s=self._settings(); geometry=s.value(SETTINGS_GROUP+'/dialog_geometry')
        if geometry: self.dlg.restoreGeometry(geometry)
        layer=None; layer_id=s.value(SETTINGS_GROUP+'/layer_id','',type=str)
        if layer_id:
            candidate=QgsProject.instance().mapLayer(layer_id)
            if isinstance(candidate,QgsVectorLayer): layer=candidate
        if layer is None:
            layer_name=s.value(SETTINGS_GROUP+'/layer_name','',type=str)
            for candidate in QgsProject.instance().mapLayers().values():
                if isinstance(candidate,QgsVectorLayer) and candidate.name()==layer_name: layer=candidate; break
        if layer is None: layer=self._find_default_rindo_layer()
        if layer: self.dlg.layerCombo.setLayer(layer); self._on_layer_changed(layer)
        office_field=s.value(SETTINGS_GROUP+'/office_field','',type=str)
        road_field=s.value(SETTINGS_GROUP+'/road_field','',type=str)
        if layer and layer.fields().indexFromName(office_field)>=0: self.dlg.officeFieldCombo.setField(office_field)
        if layer and layer.fields().indexFromName(road_field)>=0: self.dlg.roadFieldCombo.setField(road_field)
        self._refresh_office_codes(); self._refresh_road_names()
        self.dlg.officeCodeCombo.setCurrentText(s.value(SETTINGS_GROUP+'/office_code','',type=str))
        self.dlg.roadNameCombo.setCurrentText(s.value(SETTINGS_GROUP+'/road_name','',type=str))
        self.dlg.selectFeaturesCheckBox.setChecked(s.value(SETTINGS_GROUP+'/select_features',False,type=bool))
        self.dlg.closeAfterZoomCheckBox.setChecked(s.value(SETTINGS_GROUP+'/close_after_zoom',True,type=bool))
        self.dlg.lockScaleCheckBox.setChecked(s.value(SETTINGS_GROUP+'/lock_scale',False,type=bool))
    def _save_ui_state(self):
        s=self._settings(); layer=self.dlg.layerCombo.currentLayer()
        if isinstance(layer,QgsVectorLayer): s.setValue(SETTINGS_GROUP+'/layer_id',layer.id()); s.setValue(SETTINGS_GROUP+'/layer_name',layer.name())
        s.setValue(SETTINGS_GROUP+'/office_field',self.dlg.officeFieldCombo.currentField())
        s.setValue(SETTINGS_GROUP+'/office_code',self.dlg.officeCodeCombo.currentText().strip())
        s.setValue(SETTINGS_GROUP+'/road_field',self.dlg.roadFieldCombo.currentField())
        s.setValue(SETTINGS_GROUP+'/road_name',self.dlg.roadNameCombo.currentText().strip())
        s.setValue(SETTINGS_GROUP+'/select_features',self.dlg.selectFeaturesCheckBox.isChecked())
        s.setValue(SETTINGS_GROUP+'/close_after_zoom',self.dlg.closeAfterZoomCheckBox.isChecked())
        s.setValue(SETTINGS_GROUP+'/lock_scale',self.dlg.lockScaleCheckBox.isChecked())
        s.setValue(SETTINGS_GROUP+'/dialog_geometry',self.dlg.saveGeometry()); s.sync()
    def _save_dialog_geometry(self):
        s=self._settings(); s.setValue(SETTINGS_GROUP+'/dialog_geometry',self.dlg.saveGeometry()); s.sync()
    def _vector_layers(self): return [x for x in QgsProject.instance().mapLayers().values() if isinstance(x,QgsVectorLayer)]
    def _find_default_rindo_layer(self):
        layers=self._vector_layers()
        for x in layers:
            if x.name().strip()=='林道': return x
        for x in layers:
            if '林道' in x.name(): return x
        return layers[0] if layers else None
    def _on_layer_changed(self,layer):
        if not isinstance(layer,QgsVectorLayer): return
        self.dlg.officeFieldCombo.setLayer(layer); self.dlg.roadFieldCombo.setLayer(layer)
        self._set_field(self.dlg.officeFieldCombo,layer,['署コード','署名称','森林管理署','署CD','署コード番号'])
        self._set_field(self.dlg.roadFieldCombo,layer,['林道名','路線名','名称','name','Name'])
        self._refresh_office_codes(); self._refresh_road_names()
    def _set_field(self,combo,layer,names):
        available=[f.name() for f in layer.fields()]
        for name in names:
            if name in available: combo.setField(name); return
    def _unique_values(self,layer,field_name,integer_only=False):
        if not isinstance(layer,QgsVectorLayer) or not field_name: return []
        idx=layer.fields().indexFromName(field_name)
        if idx<0: return []
        req=QgsFeatureRequest().setFlags(QgsFeatureRequest.Flag.NoGeometry); req.setSubsetOfAttributes([idx]); values=set()
        for f in layer.getFeatures(req):
            value=f[field_name]
            if value is None: continue
            text=str(value).strip()
            if not text or text.upper()=='NULL': continue
            if integer_only:
                try: text=str(int(float(text)))
                except (TypeError,ValueError): continue
            values.add(text)
        return sorted(values,key=int) if integer_only else sorted(values)
    def _set_candidates(self,combo,values,contains=True):
        current=combo.currentText().strip(); combo.blockSignals(True); combo.clear(); combo.addItems(values)
        combo.setCurrentText(current if current else (values[0] if values else '')); combo.blockSignals(False)
        cp=QCompleter(values,combo); cp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        cp.setFilterMode(Qt.MatchFlag.MatchContains if contains else Qt.MatchFlag.MatchStartsWith); combo.setCompleter(cp)
    def _refresh_office_codes(self):
        if not self.dlg:
            return
        layer=self.dlg.layerCombo.currentLayer(); field_name=self.dlg.officeFieldCombo.currentField()
        integer_only=isinstance(layer,QgsVectorLayer) and self._field_is_numeric(layer,field_name)
        self._set_candidates(self.dlg.officeCodeCombo,self._unique_values(layer,field_name,integer_only),False)
    def _refresh_road_names(self):
        if self.dlg: self._set_candidates(self.dlg.roadNameCombo,self._unique_values(self.dlg.layerCombo.currentLayer(),self.dlg.roadFieldCombo.currentField()),True)
    def _field_is_numeric(self,layer,field_name):
        idx=layer.fields().indexFromName(field_name)
        if idx<0:return False
        try:return layer.fields().field(idx).isNumeric()
        except Exception:return 'int' in layer.fields().field(idx).typeName().lower()
    def _features_extent(self,layer,features):
        rect=QgsRectangle(); rect.setMinimal(); found=False
        for f in features:
            g=f.geometry()
            if g and not g.isEmpty(): rect.combineExtentWith(g.boundingBox()); found=True
        if not found:return None
        canvas=self.iface.mapCanvas(); dest=canvas.mapSettings().destinationCrs()
        if layer.crs().isValid() and dest.isValid() and layer.crs()!=dest:
            rect=QgsCoordinateTransform(layer.crs(),dest,QgsProject.instance()).transformBoundingBox(rect)
        return rect
    def _zoom(self,layer,features,lock_scale):
        rect=self._features_extent(layer,features)
        if rect is None:return False
        canvas=self.iface.mapCanvas()
        if lock_scale:
            current_scale=canvas.scale(); canvas.setCenter(rect.center()); canvas.zoomScale(current_scale)
        else:
            width=max(rect.width(),MIN_EXTENT_SIZE); height=max(rect.height(),MIN_EXTENT_SIZE)
            rect.grow(max(width,height)*ZOOM_MARGIN_RATIO); canvas.setExtent(rect)
        canvas.refresh(); return True
    def _jump_to_rindo(self):
        layer=self.dlg.layerCombo.currentLayer(); office_field=self.dlg.officeFieldCombo.currentField(); road_field=self.dlg.roadFieldCombo.currentField()
        office_text=self.dlg.officeCodeCombo.currentText().strip(); road_name=self.dlg.roadNameCombo.currentText().strip()
        if not isinstance(layer,QgsVectorLayer): QMessageBox.warning(self.iface.mainWindow(),'林道Jump','林道レイヤを選択してください。'); return False
        if not office_text or not road_name: QMessageBox.warning(self.iface.mainWindow(),'林道Jump','署コードまたは署名称と林道名を入力してください。'); return False
        if self._field_is_numeric(layer,office_field):
            try:
                office_value=str(int(float(office_text)))
            except ValueError:
                QMessageBox.warning(self.iface.mainWindow(),'林道Jump','選択した署情報フィールドは数値型です。署コードを整数で入力してください。'); return False
        else:
            office_value=QgsExpression.quotedValue(office_text)
        exp='"{}" = {} AND "{}" = {}'.format(office_field.replace('"','""'),office_value,road_field.replace('"','""'),QgsExpression.quotedValue(road_name))
        features=list(layer.getFeatures(QgsFeatureRequest().setFilterExpression(exp)))
        layer.removeSelection()
        if not features: QMessageBox.information(self.iface.mainWindow(),'林道Jump','該当する林道が見つかりませんでした。'); return False
        ids=[f.id() for f in features]
        if self.dlg.selectFeaturesCheckBox.isChecked(): layer.selectByIds(ids)
        self.iface.setActiveLayer(layer)
        if not self._zoom(layer,features,self.dlg.lockScaleCheckBox.isChecked()): self.iface.mapCanvas().zoomToSelected(layer)
        if not self.dlg.selectFeaturesCheckBox.isChecked(): layer.removeSelection()
        self.iface.messageBar().pushMessage('林道Jump','{} 件を検索しました。'.format(len(features)),level=Qgis.MessageLevel.Success,duration=4)
        return True
