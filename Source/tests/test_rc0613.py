import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtGui,QtWidgets
from babel_gui import MainWindow
from version import VERSION
class Server:
 process=None
 def close(self):pass
class Gui(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.patches=[patch('babel_gui.data_root',return_value=self.root),patch('app_data.data_root',return_value=self.root),patch('prompt_library_ui.data_root',return_value=self.root)]
  for p in self.patches:p.start()
  self.w=None
 def open(self):
  self.w=MainWindow(server=Server());self.w.resize(1200,800);self.w.show();self.app.processEvents()
 def close(self):
  if self.w:self.w.resource_monitor.shutdown();self.w.cleaned=True;self.w.close();self.app.processEvents();self.w=None
 def tearDown(self):
  self.close()
  for p in self.patches:p.stop()
  self.tmp.cleanup()
 def test_migration_geometry_tooltip_and_restore(self):
  path=self.root/'appearance.json';legacy={'resource_style':'compact','theme':'Jade','nav_position':'right','resource_color':'classic','user_field':'preserve'};path.write_text(json.dumps(legacy),encoding='utf8');self.open();w=self.w
  saved=json.loads(path.read_text(encoding='utf8'));self.assertEqual(saved['resource_style'],'box')
  for key in ('theme','nav_position','resource_color','user_field'):self.assertEqual(saved[key],legacy[key])
  self.assertEqual([w.resource_style.itemData(i) for i in range(w.resource_style.count())],['box','graph']);self.assertEqual(w.resource_style.findData('compact'),-1);self.assertEqual(w.resource_style.findData('circle'),-1);w.resource_check.setChecked(True);w.resource_monitor.stop();v={'cpu':23.,'ram':{'used':2**30,'total':4*2**30,'percent':25},'gui':200*2**20,'server':500*2**20,'active':True};w._resource_update(v);self.app.processEvents()
  pos=[]
  for kind in ('box','graph'):
   w.resource_style.setCurrentIndex(w.resource_style.findData(kind));self.app.processEvents();chart=w.resource_status.chart;self.assertEqual(chart.height(),51);self.assertEqual(w.resource_status.height(),51);self.assertEqual(chart.minimumHeight(),51);self.assertFalse(w.resource_status.grab().isNull());pos.append((w.generate_scroll.mapTo(w.centralWidget(),QtCore.QPoint()).y(),w.header_controls.mapTo(w.centralWidget(),QtCore.QPoint()).y()))
  self.assertEqual(len(set(pos)),1);w._resource_update(v);chart=w.resource_status.chart;self.assertIn('700 MiB',chart.toolTip());self.assertIn('200 MiB',chart.toolTip());self.assertIn('500 MiB',chart.toolTip());point=QtCore.QPoint(chart.width()-10,25);QtWidgets.QApplication.sendEvent(chart,QtGui.QHelpEvent(QtCore.QEvent.Type.ToolTip,point,chart.mapToGlobal(point)));self.assertIn('700 MiB',QtWidgets.QToolTip.text())
  for position in ('top','bottom','side'):
   w.resource_position.setCurrentIndex(w.resource_position.findData(position));self.app.processEvents();locations=[]
   for kind in ('box','graph'):
    w.resource_style.setCurrentIndex(w.resource_style.findData(kind));self.app.processEvents()
    for color in ('usage','system','classic','theme'):
     w.resource_color.setCurrentIndex(w.resource_color.findData(color));self.app.processEvents();locations.append((w.generate_scroll.mapTo(w.centralWidget(),QtCore.QPoint()).y(),w.header_controls.mapTo(w.centralWidget(),QtCore.QPoint()).y(),w.resource_status.height()));self.assertEqual(w.resource_status.height(),51)
   self.assertEqual(len(set(locations)),1,position)
  w.resource_color.setCurrentIndex(w.resource_color.findData('classic'))
  self.assertEqual(w.sidebar_subtitle.text(),VERSION);labels=[x.text() for x in w.settings_scroll.findChildren(QtWidgets.QLabel)];self.assertIn('사이드 패널 위치',labels);self.assertIn('사이드 패널 표시 방식',labels)
  self.close();self.open();self.assertEqual(self.w.resource_style.currentData(),'graph');self.assertEqual(self.w.resource_color.currentData(),'classic');self.assertEqual(self.w._appearance['user_field'],'preserve')
if __name__=='__main__':unittest.main()
