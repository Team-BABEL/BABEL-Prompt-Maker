import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtTest,QtWidgets
from babel_gui import MainWindow
from resource_monitor import ResourceMonitor
class Server:
 process=None
 def close(self):pass
class Phase2(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.patches=[patch('babel_gui.data_root',return_value=Path(self.tmp.name)),patch('app_data.data_root',return_value=Path(self.tmp.name)),patch('prompt_library_ui.data_root',return_value=Path(self.tmp.name))]
  for x in self.patches:x.start()
  self.w=MainWindow(server=Server());self.w.show();self.app.processEvents()
 def tearDown(self):
  self.w.resource_monitor.shutdown();self.w.cleaned=True;self.w.close();self.app.processEvents()
  for x in self.patches:x.stop()
  self.tmp.cleanup()
 def test_sidebar_width_mode_collapse_position_and_restore(self):
  w=self.w;w.sidebar_width.setValue(280);QtTest.QTest.qWait(350);self.assertGreaterEqual(w.sidebar.width(),260)
  w.nav_position.setCurrentIndex(w.nav_position.findData('right'));self.assertEqual(w.main_layout.indexOf(w.sidebar),1)
  w.sidebar_mode.setCurrentIndex(w.sidebar_mode.findData('icons'));self.assertEqual(w.nav_buttons['image'].text(),'');self.assertEqual(w.nav_buttons['image'].accessibleName(),'이미지 프롬프트');w.navigate('video');self.assertEqual(w.generator.currentData(),'minimax_h3')
  w.sidebar_collapse.setChecked(True);w.resource_monitor.shutdown();w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.w.show();self.app.processEvents()
  self.assertEqual(self.w.nav_position.currentData(),'right');self.assertEqual(self.w.sidebar_mode.currentData(),'icons');self.assertTrue(self.w.sidebar_collapse.isChecked());self.assertEqual(self.w.sidebar_width.value(),280)
  self.w.sidebar_collapse.setChecked(False);self.w.sidebar_mode.setCurrentIndex(self.w.sidebar_mode.findData('full'));self.app.processEvents();self.assertEqual(self.w.nav_buttons['image'].text(),'이미지 프롬프트')
 def test_monitor_styles_positions_history_and_restoration(self):
  w=self.w;self.assertEqual(w.resource_interval.currentData(),3);self.assertEqual(w.resource_style.currentData(),'box');w.resource_check.setChecked(True);w.resource_monitor.stop();values={'cpu':42.,'ram':{'used':2**30,'total':4*2**30,'percent':25},'gui':200*2**20,'server':500*2**20,'active':True}
  w.resource_status.chart.history.clear();w.resource_status.chart.history.append((time.monotonic()-61,20,30));w._resource_update(values);self.assertEqual(len(w.resource_status.chart.history),1);self.assertIn('700 MiB',w.resource_status.summary.text());self.assertIn('시스템 RAM',w.resource_status.summary.text())
  for index in range(w.resource_style.count()):w.resource_style.setCurrentIndex(index);self.app.processEvents();self.assertFalse(w.resource_status.grab().isNull())
  self.assertEqual([w.resource_style.itemData(i) for i in range(w.resource_style.count())],['box','graph']);self.assertEqual(w.resource_style.findData('circle'),-1);self.assertEqual(w.resource_style.findData('compact'),-1);w.resource_style.setCurrentIndex(w.resource_style.findData('graph'))
  for pos in ('top','bottom','side'):
   w.resource_position.setCurrentIndex(w.resource_position.findData(pos));self.assertFalse(w.resource_status.isHidden())
  w.resource_interval.setCurrentIndex(w.resource_interval.findData(5));w.resource_monitor.shutdown();w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.assertEqual(self.w.resource_position.currentData(),'side');self.assertEqual(self.w.resource_interval.currentData(),5);self.assertEqual(self.w.resource_style.currentData(),'graph')
 def test_small_window_full_and_collapsed(self):
  w=self.w;w.resize(760,560);w.scale_combo.setCurrentIndex(w.scale_combo.findData(150));w.navigate('video');self.app.processEvents()
  for collapsed in (False,True):
   w.sidebar_collapse.setChecked(collapsed);self.app.processEvents();self.assertEqual(w.nav_scroll.horizontalScrollBar().maximum(),0);self.assertEqual(w.input_scroll.horizontalScrollBar().maximum(),0);self.assertEqual(w.result_scroll.horizontalScrollBar().maximum(),0)
 def test_sampler_one_worker_disabled_and_interval(self):
  monitor=ResourceMonitor(Server());calls=[]
  with patch('resource_monitor._cpu_times',side_effect=lambda:(calls.append(time.monotonic()) or (1,2,3))),patch('resource_monitor._system_memory',return_value=None),patch('resource_monitor.memory_info',return_value=None):
   monitor.start();QtTest.QTest.qWait(100);thread=monitor._thread;self.assertEqual(len(calls),1);monitor.start();monitor.set_interval(2);QtTest.QTest.qWait(100);self.assertIs(monitor._thread,thread);monitor.stop();QtTest.QTest.qWait(100);n=len(calls);QtTest.QTest.qWait(150);self.assertEqual(len(calls),n);monitor.start();QtTest.QTest.qWait(100);self.assertIs(monitor._thread,thread);self.assertGreater(len(calls),n);monitor.shutdown();thread.join(1);self.assertFalse(thread.is_alive())
if __name__=='__main__':unittest.main()
