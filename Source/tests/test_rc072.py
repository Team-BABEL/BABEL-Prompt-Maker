import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtWidgets
from model_combo import ModelCombo
from startup_check import run_checks

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_search_and_invalid_restore(self):
  c=ModelCombo();c.addItem('Qwen3-4B-Q8_0',1);c.addItem('Llama-7B-Q4_K_M',2);c.setCurrentIndex(0);c.completer().setCompletionPrefix('q4_k');self.assertEqual(c.completer().completionCount(),1);c.setEditText('not registered');c._restore();self.assertEqual(c.currentData(),1);self.assertEqual(c.currentText(),'Qwen3-4B-Q8_0');c.close()
 def test_checks_progress_and_fatal(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);events=[]
   with self.assertRaises(FileNotFoundError):run_checks(root,lambda *args:events.append(args))
   self.assertEqual(events,[])
 def test_normal_preflight_and_ci(self):
  from PySide6 import QtGui
  from babel_paths import ROOT
  events=[];warnings=run_checks(ROOT,lambda *args:events.append(args));self.assertEqual(events,[(i,8) for i in range(1,9)]);self.assertIsInstance(warnings,list);image=QtGui.QImage(str(ROOT/'resources'/'BABEL-CI-09-geometric.png'));self.assertFalse(image.isNull());self.assertTrue(image.hasAlphaChannel())
 def test_persistent_log(self):
  from session_log import Session
  with tempfile.TemporaryDirectory() as d,patch('babel_paths.ROOT',Path(d)):
   s=Session();path=s.path;print('mock log');s.close();self.assertTrue(path.exists());self.assertEqual(path.parent.name,'Logs')
 def test_save_collision_and_data_preserved(self):
  from babel_gui import MainWindow
  with tempfile.TemporaryDirectory() as d:
   w=MainWindow();w.root=Path(d);b=w._benchmark;r={'type':'single','created_at':'test','status':'complete','profile':{},'prompt':'x','environment':{},'settings':{},'errors':[],'models':[]};b.results['single'].append(r)
   try:
    with patch('benchmark_ui.notify_saved') as notify:
     b.save('single');self.assertEqual(notify.call_count,1);b.save('single');self.assertEqual(notify.call_count,1)
     r2=dict(r);b.results['single'].append(r2);b.save('single');self.assertEqual(notify.call_count,2)
    folder=Path(d)/'Benchmarks'/'Single';self.assertEqual(len(list(folder.glob('*.json'))),2);self.assertEqual(len(list(folder.glob('*.md'))),2);b.clear('single');self.assertEqual(len(list(folder.glob('*.json'))),2)
   finally:w.cleaned=True;w.close();self.app.processEvents()
 def test_save_failure_keeps_results(self):
  from babel_gui import MainWindow
  with tempfile.TemporaryDirectory() as d:
   w=MainWindow();w.root=Path(d);b=w._benchmark;result={'type':'single','created_at':'test','status':'complete','profile':{},'prompt':'x','environment':{},'settings':{},'errors':[],'models':[]};b.results['single'].append(result)
   try:
    with patch('benchmark_ui.save_pair',side_effect=OSError('mock disk error')),patch('benchmark_ui.QtWidgets.QMessageBox.warning') as warning,patch('benchmark_ui.notify_saved') as success:
     b.save('single');warning.assert_called_once();success.assert_not_called();self.assertEqual(b.results['single'],[result]);self.assertEqual(b.saved_ids,set())
   finally:w.cleaned=True;w.close();self.app.processEvents()
 def test_completed_benchmark_waits_for_user_save(self):
  from babel_gui import MainWindow
  with tempfile.TemporaryDirectory() as d:
   w=MainWindow();w.root=Path(d);b=w._benchmark;run={'round':1,'status':'success','generation_seconds':1.,'first_token_seconds':.1,'prompt_tps':2.,'output_tps':4.,'validation':'structural_only','raw':'sample','resources':{}};result={'type':'single','created_at':'test','status':'complete','profile':{},'prompt':'x','environment':{},'settings':{},'errors':[],'models':[{'model':{'name':'test.gguf'},'runs':[run]}]}
   try:
    with patch('benchmark_ui.notify_saved') as notify:
     b.finished('single',result);self.assertFalse((Path(d)/'Benchmarks').exists());notify.assert_not_called();b.save('single');notify.assert_called_once();self.assertEqual(len(list((Path(d)/'Benchmarks'/'Single').glob('*.json'))),1)
   finally:w.cleaned=True;w.close();self.app.processEvents()
 def test_metric_card_grid_and_theme(self):
  from benchmark_ui import PerformanceCard
  from theme_manager import stylesheet
  row={'model':{'name':'long-model-name.gguf'},'runs':[{'status':'success','generation_seconds':71.62,'first_token_seconds':23.73,'output_tps':4.89,'prompt_tps':21.37,'resources':{'server_memory':{'max':8.3*1024**3},'cpu_percent':{'mean':41.96}}}]}
  for theme in ('light','dark'):
   card=PerformanceCard(0);card.setStyleSheet(stylesheet('Obsidian',mode=theme));card.resize(780,250);card.set_result(row);card.show();self.app.processEvents();self.assertEqual([v.text() for v,u in card.values],['71.62','23.73','4.89','21.37','8.30','41.96']);self.assertEqual(card.name.toolTip(),'long-model-name.gguf');self.assertEqual(card.success.text(),'성공 1/1');card.close()
