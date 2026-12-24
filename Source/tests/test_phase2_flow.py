import tempfile,unittest
from pathlib import Path
from PySide6 import QtWidgets
import app_data,babel_paths
from babel_gui import MainWindow
from babel_phase2.engine import generate
ROOT=Path(__file__).resolve().parents[1]
class Server:
 process=None
 def close(self):pass
 def chat(self,*a,**kw):return {'text':'Edit Image 1 using < IMAGE 2 >.','finish_reason':'stop'}
class Flow(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_result_recent_copy_and_new_library_record(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
   a,b=app_data.DATA,babel_paths.DATA;app_data.DATA=babel_paths.DATA=Path(tmp);w=None
   try:
    w=MainWindow(root=ROOT,server=Server());w.generator.setCurrentIndex(w.generator.findData('qwen_image'));w.source.setPlainText('참조 이미지 편집');value=generate(w.server,ROOT/'generators','qwen_image','참조 이미지 편집',options={'qwen_mode':'edit'});w.display_kind='normal';w.output.setPlainText(value['prompt']);w._add_recent('normal',value['prompt']);w.copy_result();self.assertEqual(self.app.clipboard().text(),'Edit <image1> using <image2>.');self.assertEqual(w.recent_preview.toPlainText(),value['prompt']);w.library.pending=w.library.capture_pending();w.library.complete(value);saved=w.library.save_current('정규화 검사');self.assertEqual(w.library.store.get(saved['id'])['english'],value['prompt'])
   finally:
    if w:w.resource_monitor.shutdown();w.cleaned=True;w.close();self.app.processEvents()
    app_data.DATA,babel_paths.DATA=a,b
if __name__=='__main__':unittest.main()
