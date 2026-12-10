import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QMessageBox

from core.queue_state import load_pending_queue
from core.settings import SettingsManager
from ui.main_window import MainWindow


class PlaylistDestinationStub:
    ButtonRole = QMessageBox.ButtonRole

    def __init__(self, _parent):
        self.buttons = []

    def setWindowTitle(self, _title):
        pass

    def setText(self, _text):
        pass

    def addButton(self, label, _role):
        button = object()
        self.buttons.append((label, button))
        return button

    def setDefaultButton(self, _button):
        pass

    def exec(self):
        pass

    def clickedButton(self):
        return self.buttons[0][1]


class QueuePlaylistFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_playlist_batch_format_and_existing_pending_cards(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch("core.settings.get_app_data_dir", return_value=root):
                settings = SettingsManager()
            settings.settings.update({
                "download_path": str(root),
                "check_ytdlp_updates_on_startup": False,
                "check_app_updates_on_startup": False,
                "check_playlists_on_startup": False,
            })
            with patch("core.queue_state.queue_state_path", return_value=root / "pending_queue.json"), patch(
                "ui.main_window.SettingsManager", return_value=settings
            ), patch("ui.main_window.get_app_data_dir", return_value=root), patch(
                "core.history.get_app_data_dir", return_value=root
            ), patch("core.playlists_manager.get_app_data_dir", return_value=root), patch.object(
                MainWindow, "setup_tray"
            ), patch("ui.main_window.QTimer.singleShot"):
                window = MainWindow()
                window.show()
                try:
                    window.format_combo.setCurrentText("Audio")
                    self.assertTrue(window.queue_audio_format_combo.isEnabled())
                    window.queue_audio_format_combo.setCurrentText("M4A")
                    preview = {
                        "is_playlist": True, "title": "Songs", "count": 2,
                        "entries": [
                            {"url": "https://example.org/one", "title": "One", "uploader": "Artist"},
                            {"url": "https://example.org/two", "title": "Two", "uploader": "Artist"},
                        ],
                    }
                    with patch("ui.main_window.QMessageBox", PlaylistDestinationStub), patch(
                        "ui.main_window.reindex_existing_playlist_files"
                    ), patch("ui.main_window.update_stem_vid_map"):
                        window._on_queue_preview_ready(preview, {
                            "url": "https://example.org/playlist",
                            "selected_type": "Audio",
                            "audio_media_type": "Audio (M4A)",
                        })
                    self.assertEqual(
                        [item.format_combo.currentText() for item in window.download_queue],
                        ["Audio (M4A)", "Audio (M4A)"],
                    )
                    self.assertEqual(
                        [item["media_type"] for item in load_pending_queue()],
                        ["Audio (M4A)", "Audio (M4A)"],
                    )

                    window.queue_audio_format_combo.setCurrentText("MP3")
                    self.assertEqual(
                        [item.format_combo.currentText() for item in window.download_queue],
                        ["Audio (MP3)", "Audio (MP3)"],
                    )
                    window.download_queue[0].set_status("Done", "Success")
                    window.queue_audio_format_combo.setCurrentText("M4A")
                    self.assertEqual(window.download_queue[0].format_combo.currentText(), "Audio (MP3)")
                    self.assertEqual(window.download_queue[1].format_combo.currentText(), "Audio (M4A)")
                finally:
                    window.close()


if __name__ == "__main__":
    unittest.main()
