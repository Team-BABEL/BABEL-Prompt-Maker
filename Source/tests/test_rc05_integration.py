import json,os,tempfile,time,unittest
from pathlib import Path
from PySide6 import QtCore,QtGui,QtWidgets
from babel_gui import MainWindow
from beta2_widgets import VideoInputs
from wheel_guard import WheelGuard

class Proc:
 pid=os.getpid()
 def poll(self):return None
class Server:
 def __init__(self,path):self.model=path;self.verified_model=path;self.process=Proc();self.calls=[];self.fail=False
 def chat(self,system,user,*a,**kw):
  self.calls.append((system,user))
  if 'Translate each JSON value' in system:
   return {'text':'{}' if self.fail else json.dumps({'ambience':'rain sound'}),'finish_reason':'stop'}
  if 'Korean descriptions:' in user:return {'text':'["A woman walks."]','finish_reason':'stop'}
  return {'text':'integrated_multimodal_description: [Shot 1] A woman walks.\noverall_soundscape: N/A\nnon_diegetic_music: N/A','finish_reason':'stop'}
 def close(self):pass
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());p=Path(self.tmp.name)/'model.gguf';p.write_bytes(b'GGUF');self.server=Server(p);self.w=MainWindow(server=self.server);self.w.config['model_path']=str(p);self.w.started=True;self.w.generator.setCurrentIndex(self.w.generator.findData('minimax_h3'));self.w.source.setPlainText('여자가 걷는다');self.c=self.w.beta2_video.state['T2VA']
 def tearDown(self):self.w.cleaned=True;self.w.close();self.app.processEvents();self.tmp.cleanup()
 def run_job(self):
  self.w.start_generation();end=time.monotonic()+5
  while self.w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
  self.app.processEvents();self.assertFalse(self.w.busy)
 def audio(self):
  self.c['audio_enabled'].setChecked(True);self.c['audio_enabled_ambience'].setChecked(True);self.c['audio_ambience'].setText('빗소리')
 def test_normal_and_prior_result_on_failure(self):
  self.audio();self.run_job();old=self.w.output.toPlainText();self.assertIn('Ambience: rain sound',old);self.assertIn('Ambience: rain sound',self.w.beta2_audio_output.toPlainText());self.server.fail=True;self.run_job();self.assertEqual(self.w.output.toPlainText(),old);self.assertIn('A3109',self.w.info.text())
 def test_timeline_uses_identical_audio(self):
  self.audio();self.c['timeline_toggle'].setChecked(True);self.c['timeline_text'].setPlainText('0~2초: 여자가 걷는다.');self.run_job();self.assertIn('Ambience: rain sound',self.w.output.toPlainText());self.assertIn('Ambience: rain sound',self.w.beta2_audio_output.toPlainText());self.assertEqual(len(self.server.calls),2)
 def test_off_no_audio_call(self):
  self.c['audio_enabled'].setChecked(False);self.run_job();self.assertEqual(len(self.server.calls),1);self.assertIn('overall_soundscape: N/A',self.w.output.toPlainText())
 def test_legacy_value_remains_unclassified(self):
  self.w.beta2_video.restore({'mode':'T2VA','audio_enabled':True,'audio':{'dialogue':'여성이 말한다'},'audio_items_enabled':{'dialogue':True}})
  self.assertEqual(self.c['audio_dialogue'].text(),'여성이 말한다');self.assertEqual(self.c['audio_voice'].text(),'');self.assertEqual(self.c['audio_dialogue_text'].text(),'')
 def test_wheel_closed_forwarded(self):
  guard=WheelGuard(self.app);self.app.installEventFilter(guard);area=QtWidgets.QScrollArea();body=QtWidgets.QWidget();layout=QtWidgets.QVBoxLayout(body);combo=QtWidgets.QComboBox();combo.addItems(['one','two']);spin=QtWidgets.QSpinBox();spin.setValue(5);layout.addWidget(combo);layout.addWidget(spin)
  for _ in range(30):layout.addWidget(QtWidgets.QLabel('filler'))
  area.setWidget(body);area.setWidgetResizable(True);area.resize(240,140);area.show();self.app.processEvents()
  def wheel(widget):
   p=widget.mapToGlobal(QtCore.QPoint(5,5));event=QtGui.QWheelEvent(QtCore.QPointF(5,5),QtCore.QPointF(p),QtCore.QPoint(),QtCore.QPoint(0,-120),QtCore.Qt.MouseButton.NoButton,QtCore.Qt.KeyboardModifier.NoModifier,QtCore.Qt.ScrollPhase.NoScrollPhase,False);QtWidgets.QApplication.sendEvent(widget,event)
  wheel(combo);wheel(spin);self.app.processEvents();self.assertEqual(combo.currentIndex(),0);self.assertEqual(spin.value(),5);self.assertGreater(area.verticalScrollBar().value(),0);self.app.removeEventFilter(guard);area.close()
if __name__=='__main__':unittest.main()
