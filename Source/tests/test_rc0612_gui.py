import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtWidgets
from babel_gui import MainWindow
from resource_widgets import ResourceChart
class Server:
 process=None
 def close(self):pass
class Gui(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.ps=[patch('babel_gui.data_root',return_value=self.root),patch('app_data.data_root',return_value=self.root),patch('prompt_library_ui.data_root',return_value=self.root)]
  for p in self.ps:p.start()
  self.w=MainWindow(server=Server());self.w.resize(1200,800);self.w.show();self.app.processEvents()
 def tearDown(self):
  self.w.resource_monitor.shutdown();self.w.cleaned=True;self.w.close();self.app.processEvents()
  for p in self.ps:p.stop()
  self.tmp.cleanup()
 def test_settings_and_sidebar_both_directions(self):
  w=self.w;self.assertTrue(w.settings_scroll.isAncestorOf(w.settings_save));w.sidebar_width.setValue(260)
  for pos,index in [('right',1),('left',0),('right',1)]:
   w.nav_position.setCurrentIndex(w.nav_position.findData(pos));self.app.processEvents();self.assertEqual(w.main_layout.indexOf(w.sidebar),index)
  self.assertEqual(w._sidebar_width,260);self.assertEqual(json.loads((self.root/'appearance.json').read_text(encoding='utf8'))['nav_position'],'right')
 def test_monitor_all_combinations(self):
  w=self.w;w.resource_check.setChecked(True);w.resource_monitor.stop();v={'cpu':82.,'ram':{'used':2**30,'total':4*2**30,'percent':25},'gui':200*2**20,'server':500*2**20,'active':True};w._resource_update(v)
  for i in range(4):
   w.resource_style.setCurrentIndex(i)
   for j in range(4):
    w.resource_color.setCurrentIndex(j);self.app.processEvents();w._resource_update(v);self.assertFalse(w.resource_status.grab().isNull());self.assertGreaterEqual(w.resource_status.height(),w.resource_status.chart.minimumHeight());self.assertIn('700 MiB',w.resource_status.toolTip())
  chart=w.resource_status.chart;chart.set_color_mode('usage');self.assertEqual(chart.color_for('CPU',59).name(),'#159447');self.assertEqual(chart.color_for('CPU',60).name(),'#d4a600');self.assertEqual(chart.color_for('CPU',80).name(),'#e17400');self.assertEqual(chart.color_for('CPU',90).name(),'#d32323')
 def test_state_notice_and_splitter(self):
  w=self.w;self.assertEqual(w.start_server_btn.objectName(),'serverOffline');size=w.generate_btn.size()
  w._set_generation_state('success');self.assertEqual(w.generate_btn.objectName(),'primary');w.source.setPlainText('수정');self.assertEqual(w._generation_state,'idle');w._set_generation_state('failed');self.assertEqual(w.generate_btn.objectName(),'primary');self.app.processEvents();self.assertEqual(w.generate_btn.size(),size)
  height=w.centralWidget().layout().sizeHint().height();w._show_notice('설정을 저장했습니다');self.app.processEvents();self.assertTrue(w.notice.isVisible());self.assertEqual(w.centralWidget().layout().sizeHint().height(),height)
  w.generate_splitter.setSizes([400,200]);w._save_generation_splitter();self.assertEqual(len(json.loads((self.root/'appearance.json').read_text(encoding='utf8'))['generation_splitter']),2)
 def test_saved_preferences_restore(self):
  w=self.w;w.nav_position.setCurrentIndex(w.nav_position.findData('right'));w.resource_color.setCurrentIndex(w.resource_color.findData('classic'));w.resource_style.setCurrentIndex(w.resource_style.findData('graph'));w.gradient_check.setChecked(True);w.generate_splitter.setSizes([450,250]);w._save_generation_splitter();before=w._appearance['generation_splitter']
  w.resource_monitor.shutdown();w.cleaned=True;w.close();self.app.processEvents();self.w=MainWindow(server=Server());self.w.resize(1200,800);self.w.show();self.app.processEvents();w=self.w
  self.assertEqual(w.main_layout.indexOf(w.sidebar),1);self.assertEqual(w.resource_color.currentData(),'classic');self.assertEqual(w.resource_style.currentData(),'graph');self.assertTrue(w.gradient_check.isChecked());self.assertEqual(w._appearance['generation_splitter'],before)
  actual=w.generate_splitter.sizes();self.assertAlmostEqual(actual[0]/sum(actual),before[0]/sum(before),delta=.08)
if __name__=='__main__':unittest.main()
