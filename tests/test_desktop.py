"""Verify project switching and layout without opening the user's DAWs."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import time
import wave
import plistlib

from dawsync.package import create_revision, validate
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QApplication
    from dawsync import app
except ImportError:
    app = None


@unittest.skipIf(app is None, "Install the desktop extra to check the Qt interface")
class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])
        cls.application.setStyle("Fusion")

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.data = patch.object(app, "DATA", Path(self.temp.name))
        self.data.start()
        self.inspect = patch.object(app, "inspect_set", side_effect=lambda p: SimpleNamespace(
            name=p.stem, bpm=120, numerator=4, denominator=4, tracks=[{"transfer": True}]))
        self.inspect.start()
        self.window = app.Window()
        self.window.timer.stop()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.application.processEvents()
        self.inspect.stop()
        self.data.stop()
        self.temp.cleanup()

    def test_switch_restores_settings_and_survives_restart(self):
        w = self.window
        first = w.projects.add(Path(self.temp.name) / "First.als", "/first-drive")
        w.activate_project(first)
        w.tail.setValue(14)
        w.loop.setChecked(False)
        second = w.projects.add(Path(self.temp.name) / "Second.als", "/second-drive")
        w.activate_project(second)
        w.tail.setValue(8)
        w.projects_list.buttons[first].click()
        self.assertEqual(w.config["project_id"], first)
        self.assertEqual(w.tail.value(), 14)
        self.assertFalse(w.loop.isChecked())
        self.assertEqual(w.exchange.text(), "/first-drive")
        self.assertEqual(w.song_name.text(), "First")
        w.save_config()
        restored = app.Projects(w.config_path)
        self.assertEqual(len(restored.entries), 2)
        self.assertEqual(restored.entries[second]["tail"], 8)
        self.assertEqual(restored.active, first)
        # Native accessibility clients select a checkable button through its
        # toggle action; that must open the song just like a mouse press.
        w.projects_list.buttons[second].setChecked(True)
        self.assertEqual(w.config["project_id"], second)
        self.assertEqual(w.tail.value(), 8)

    def wait_for_jobs(self):
        deadline = time.monotonic() + 10
        while self.window.busy and time.monotonic() < deadline:
            self.application.processEvents()
            time.sleep(.005)
        self.assertFalse(self.window.busy)
        self.assertNotIn("Paused", self.window.status.text())

    def test_join_as_logic_user_and_publish_to_same_history(self):
        w = self.window
        root = Path(self.temp.name)
        stems = root / "export"
        stems.mkdir()
        audio = stems / "Drums.wav"
        with wave.open(str(audio), "wb") as stream:
            stream.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            stream.writeframes(bytes(400))
        rev = create_revision(root / "shared", project_id="band", project_name="Lights",
                              sources=[dict(id="drums", name="Drums", path=audio)])
        with patch.object(app.QFileDialog, "getOpenFileName", return_value=(str(rev / "manifest.json"), "")), \
             patch.object(app.QInputDialog, "getItem", return_value=("Logic Pro", True)), \
             patch.object(app.QMessageBox, "warning") as warning:
            w.join_project()
            self.wait_for_jobs()
            warning.assert_not_called()
        self.assertEqual(w.target, "logic")
        self.assertEqual(w.projects.active, "band")
        self.assertEqual(w.rows[0]["status"], "Imported")
        self.assertEqual(Path(w.config["latest_return"]).suffix, ".fcpxml")
        self.assertTrue(w.live_options.isHidden())
        self.assertFalse(w.manual_hint.isHidden())
        source = root / "Lights.logicx"
        alt = source / "Alternatives/000"
        alt.mkdir(parents=True)
        (alt / "ProjectData").write_bytes(b"dummy")
        (alt / "MetaData.plist").write_bytes(plistlib.dumps(dict(BeatsPerMinute=120, SampleRate=44100,
            SongSignatureNumerator=4, SongSignatureDenominator=4)))
        w.source.setText(str(source))
        w.source_edited()
        self.assertIn("44.1 kHz", w.summary.text())
        with patch.object(app.QFileDialog, "getExistingDirectory", return_value=str(stems)), \
             patch.object(app.QMessageBox, "warning") as warning:
            w.publish()
            self.wait_for_jobs()
            warning.assert_not_called()
        self.assertEqual({e["status"] for e in w.rows}, {"Imported", "Published"})
        published = validate(Path(w.config["latest_revision"]))
        self.assertEqual(published["parent_revision"], rev.name)
        self.assertEqual(published["source_daw"], "logic")
        self.assertEqual(w.source.text(), str(source))
        self.assertFalse(w.auto.isChecked())

    def test_manual_exports_outside_macos(self):
        w = self.window
        with patch.object(app.sys, "platform", "linux"):
            w.source.setText("Demo.als")
            w.source_edited()
            self.assertTrue(w.live_options.isHidden())
            self.assertIn("WAV", w.publish_button.text())
            self.assertIn("Show", w.open_button.text())

    def test_controls_do_not_overlap_when_window_is_smaller(self):
        w = self.window
        w.resize(1180, 720)
        w.show()
        self.application.processEvents()
        self.assertGreaterEqual(w.source.height(), 43)
        self.assertGreaterEqual(w.exchange.height(), 43)
        for field, button in zip((w.source, w.exchange), w.setup_buttons):
            self.assertGreater(button.width(), button.fontMetrics().horizontalAdvance(button.text()))
            self.assertFalse(field.geometry().intersects(button.geometry()))
        table_bottom = w.table.mapTo(w.centralWidget(), QPoint(0, w.table.height())).y()
        action_top = w.import_button.mapTo(w.centralWidget(), QPoint(0, 0)).y()
        self.assertLessEqual(table_bottom, action_top)


if __name__ == "__main__":
    unittest.main()
