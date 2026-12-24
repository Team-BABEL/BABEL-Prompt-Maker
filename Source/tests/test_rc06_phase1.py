import os, unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6 import QtWidgets
from babel_gui import MainWindow

class Server:
    process = None
    def close(self): pass

class Phase1(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    def setUp(self):
        self.w=MainWindow(server=Server());self.w.show();self.app.processEvents()
    def tearDown(self):
        self.w.cleaned=True;self.w.close();self.app.processEvents()
    def test_navigation_and_retained_video(self):
        w=self.w;w.navigate('video');self.assertEqual(w.generator.currentData(),'minimax_h3');self.assertTrue(w.beta2_video.isVisible());self.assertTrue(w.generate_splitter.isAncestorOf(w.output));self.assertTrue(w.generate_splitter.isAncestorOf(w.source))
        w.navigate('image');self.assertNotEqual(w.generator.currentData(),'minimax_h3');self.assertFalse(w.beta2_video.isVisible())
    def test_settings_fixed_and_navigation_position(self):
        w=self.w;w.navigate('settings');self.assertTrue(w.settings_scroll.isAncestorOf(w.settings_save));w.settings_scroll.ensureWidgetVisible(w.settings_save);self.app.processEvents();self.assertTrue(w.settings_save.isVisible());self.assertTrue(w.settings_scroll.viewport().rect().contains(w.settings_save.mapTo(w.settings_scroll.viewport(),w.settings_save.rect().center())))
        w.nav_position.setCurrentIndex(w.nav_position.findData('right'));self.assertEqual(w.main_layout.indexOf(w.sidebar),w.main_layout.count()-1)
        w.nav_position.setCurrentIndex(w.nav_position.findData('left'));self.assertEqual(w.main_layout.indexOf(w.sidebar),0)
    def test_long_options_and_small_window(self):
        w=self.w;w.resize(760,560);self.app.processEvents();self.assertEqual(w.generate_splitter.count(),2);self.assertGreater(w.mode.width(),0)
        w.settings_default.addItem('매우 긴 모델 이름 '*40);w._resize_combos();self.assertLessEqual(w.settings_default.width(),round(400*w._ui_scale/100));self.assertGreater(w.settings_default.view().minimumWidth(),w.settings_default.width())

    def test_responsive_scales_and_video_inputs(self):
        w=self.w
        for scale in (100,125,150):
            w.scale_combo.setCurrentIndex(w.scale_combo.findData(scale))
            for width,height in ((760,560),(1200,800),(1540,970)):
                w.resize(width,height);self.app.processEvents()
                for page in ('image','video'):
                    w.navigate(page);self.app.processEvents()
                    self.assertEqual(w.nav_scroll.horizontalScrollBar().maximum(),0,(scale,width,page,'navigation'))
                    self.assertEqual(w.input_scroll.horizontalScrollBar().maximum(),0,(scale,width,page,'input'))
                    self.assertEqual(w.result_scroll.horizontalScrollBar().maximum(),0,(scale,width,page,'result'))
                for index in range(w.mode.count()):
                    w.mode.setCurrentIndex(index);c=w.beta2_video.state[w.mode.currentText()]
                    c['audio_enabled'].setChecked(True);c['timeline_toggle'].setChecked(True);self.app.processEvents()
                    self.assertEqual(w.input_scroll.horizontalScrollBar().maximum(),0,(scale,width,w.mode.currentText()))
                    self.assertEqual(w.result_scroll.horizontalScrollBar().maximum(),0,(scale,width,w.mode.currentText(),'result'))
                    c['audio_enabled'].setChecked(False);c['timeline_toggle'].setChecked(False)
        w.scale_combo.setCurrentIndex(w.scale_combo.findData(150));w.resize(760,560);w.navigate('video');w.mode.setCurrentIndex(0)
        c=w.beta2_video.state['T2VA'];c['audio_enabled'].setChecked(True);c['audio_dialogue'].setText('이전 대사')
        for key in ('environment','composition','movement'):
            combo=c[key+'_preset'];combo.setCurrentIndex(combo.count()-1)
        self.app.processEvents()
        for key in ('environment','composition','movement'):self.assertGreaterEqual(c[key+'_custom'].width(),150)
        self.assertGreaterEqual(c['audio_dialogue'].width(),150)
        self.assertGreaterEqual(w.input_scroll.height(),200);self.assertGreaterEqual(w.result_scroll.height(),200)

if __name__=='__main__': unittest.main()
