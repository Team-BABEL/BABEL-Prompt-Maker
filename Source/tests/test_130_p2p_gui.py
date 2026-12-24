import json,tempfile,unittest
from pathlib import Path
from PySide6 import QtCore,QtTest,QtWidgets
import app_data,babel_paths
from babel_gui import MainWindow

ROOT=Path(__file__).resolve().parents[1]
class Server:
    process=None
    def __init__(self):self.calls=[]
    def close(self):pass
    def chat(self,system,user):
        self.calls.append((system,user))
        return {'text':'A woman standing on the left holding a red book.','finish_reason':'stop'}

class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT);self.old=(app_data.DATA,babel_paths.DATA)
        app_data.DATA=babel_paths.DATA=Path(self.tmp.name);self.server=Server();self.w=MainWindow(root=ROOT,server=self.server)
        self.w._generation_engine_ready=lambda: True
        self.w._ensure_server=lambda: None
    def tearDown(self):
        self.w.resource_monitor.shutdown();self.w.cleaned=True;self.w.close();self.app.processEvents()
        app_data.DATA,babel_paths.DATA=self.old;self.tmp.cleanup()
    def test_p2p_conversion_and_result_copy(self):
        w=self.w;w.task_mode.setCurrentIndex(w.task_mode.findData('p2p'))
        w.source.setPlainText('woman on left, red book');w.p2p_source_model.setCurrentIndex(w.p2p_source_model.findData('pony'))
        captured=[]
        def run(kind,fn):captured.append(fn());return False
        w._run=run;w._start_p2p();self.assertEqual(len(self.server.calls),1);self.assertEqual(captured[0]['task'],'p2p');self.assertEqual(captured[0]['semantic_review'],'required')
        self.assertIn('Source model: pony',self.server.calls[0][1]);w.display_kind='normal';w.output.setPlainText(captured[0]['prompt']);w.copy_result();self.assertEqual(self.app.clipboard().text(),captured[0]['prompt'])
        w.library.pending=w.library.capture_pending();w.library.complete(captured[0]);saved=w.library.save_current('P2P 저장 검사');self.assertEqual(w.library.store.get(saved['id'])['english'],captured[0]['prompt'])
        w.task_mode.setCurrentIndex(w.task_mode.findData('n2p'));self.assertTrue(w.p2p_inputs.isHidden());self.assertEqual(w.source.toPlainText(),'woman on left, red book')
    def test_cross_media_preflight_and_edit_guard(self):
        w=self.w;w.task_mode.setCurrentIndex(w.task_mode.findData('p2p'));w.source.setPlainText('A woman walking')
        w.p2p_modality.setCurrentIndex(w.p2p_modality.findData('video'));w._start_p2p();self.assertEqual(self.server.calls,[]);self.assertIn('교차',w.info.text())
        w.p2p_modality.setCurrentIndex(w.p2p_modality.findData('image_edit'));w._start_p2p();self.assertEqual(self.server.calls,[]);self.assertIn('편집',w.info.text())
    def test_no_thinking_controls_or_option(self):
        w=self.w;self.assertFalse(any('thinking' in x.objectName().lower() for x in w.findChildren(QtWidgets.QWidget)))
        w.task_mode.setCurrentIndex(w.task_mode.findData('p2p'));w.source.setPlainText('A dog');w.options.setPlainText(json.dumps({'thinking':True}));w._start_p2p();self.assertEqual(self.server.calls,[]);self.assertIn('Thinking',w.info.text())
    def test_selection_and_light_dark(self):
        w=self.w;w.show();self.app.processEvents()
        for mode in ('light','dark'):
            w.appearance_mode.setCurrentIndex(w.appearance_mode.findData(mode));self.app.processEvents()
            for widget in (w.output,w.recent_preview):
                widget.setPlainText('alpha beta gamma');widget.show();widget.setFocus();self.app.processEvents()
                self.assertTrue(widget.isReadOnly());QtTest.QTest.keyClick(widget,QtCore.Qt.Key.Key_A,QtCore.Qt.KeyboardModifier.ControlModifier)
                self.assertEqual(widget.textCursor().selectedText(),'alpha beta gamma')
                QtTest.QTest.keyClick(widget,QtCore.Qt.Key.Key_C,QtCore.Qt.KeyboardModifier.ControlModifier);self.assertEqual(self.app.clipboard().text(),'alpha beta gamma')

if __name__=='__main__':unittest.main()
