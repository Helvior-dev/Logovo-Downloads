import json
import os
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication
from yt_dlp import YoutubeDL

from core.media_options import compatible_video_codecs, media_defaults, video_format_selector
from core.queue_state import load_pending_queue
from core.settings import SettingsManager
from ui.main_window import MainWindow


@contextmanager
def isolated_window(values=None):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        with patch("core.settings.get_app_data_dir", return_value=root):
            settings = SettingsManager()
        settings.settings.update({
            "download_path": str(root),
            "check_ytdlp_updates_on_startup": False,
            "check_app_updates_on_startup": False,
            "check_playlists_on_startup": False,
            **(values or {}),
        })
        with patch("core.queue_state.queue_state_path", return_value=root / "pending_queue.json"), patch(
            "ui.main_window.SettingsManager", return_value=settings
        ), patch("ui.main_window.get_app_data_dir", return_value=root), patch(
            "core.history.get_app_data_dir", return_value=root
        ), patch("core.playlists_manager.get_app_data_dir", return_value=root), patch.object(
            MainWindow, "setup_tray"
        ), patch("ui.main_window.QTimer.singleShot"):
            window = MainWindow()
            try:
                yield window, settings
            finally:
                window.close()


class OutputProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_quality_page_uses_available_width_and_reflows_for_compact_windows(self):
        with isolated_window({"ui_theme": "blue"}) as (window, _settings):
            window.tabs.setCurrentWidget(window.settings_tab)
            window.settings_sections.setCurrentIndex(3)
            window.show()
            for width, height, columns, minimum_group_width in (
                (1920, 1080, 2, 400),
                (880, 640, 1, 700),
                (1150, 720, 2, 400),
            ):
                with self.subTest(width=width):
                    window.resize(width, height)
                    self.app.processEvents()
                    self.app.processEvents()
                    self.assertEqual(window._quality_columns, columns)
                    page = window.settings_sections.widget(3)
                    self.assertEqual(page.horizontalScrollBar().maximum(), 0)
                    for group in window._quality_groups:
                        self.assertGreaterEqual(group.width(), minimum_group_width)
                    for combo in (
                        window.default_audio_format_combo, window.default_audio_quality_combo,
                        window.v_container_combo, window.v_codec_combo, window.default_video_quality_combo,
                        *window.platform_quality_combos.values(),
                    ):
                        self.assertGreaterEqual(combo.width(), 140)
                        self.assertTrue(combo.parentWidget().rect().contains(combo.geometry()))

    def test_original_defaults_disable_bitrate_and_preserve_profile(self):
        with isolated_window({"audio_format": "original", "audio_quality": "64 kbps"}) as (window, settings):
            window.format_combo.setCurrentText("Audio")
            self.assertEqual(window.queue_audio_format_combo.currentText(), "Original")
            self.assertFalse(window.queue_audio_quality_combo.isEnabled())
            self.assertFalse(window.default_audio_quality_combo.isEnabled())
            self.assertEqual(window._queue_output_profile()["audio_quality"], "Best available")
            window._on_queue_preview_ready(
                {"title": "Song", "url": "https://example.org/song"},
                {"url": "https://example.org/song", "selected_type": "Audio",
                 "output_profile": window._queue_output_profile()},
            )
            record = load_pending_queue()[0]
            self.assertEqual(record["media_type"], "Audio (Original)")
            self.assertEqual(record["download_options"]["settings"]["audio_quality"], "Best available")
            self.assertEqual(settings.get("audio_quality"), "64 kbps")

    def test_type_specific_controls_and_defaults(self):
        with isolated_window({
            "audio_format": "opus", "audio_quality": "160 kbps",
            "video_container": "webm", "video_codec": "vp9", "video_quality": "720p",
        }) as (window, settings):
            self.assertTrue(window.queue_options_row.isHidden())
            window.format_combo.setCurrentText("Audio")
            self.assertFalse(window.queue_options_row.isHidden())
            self.assertFalse(window.queue_audio_format_combo.isHidden())
            self.assertTrue(window.queue_video_container_combo.isHidden())
            self.assertEqual(window.queue_audio_format_combo.currentText(), "Opus")
            self.assertEqual(window.queue_audio_quality_combo.currentText(), "160 kbps")
            window.queue_audio_format_combo.setCurrentText("FLAC")
            self.assertFalse(window.queue_audio_quality_combo.isEnabled())
            self.assertEqual(settings.get("audio_format"), "opus")

            window.format_combo.setCurrentText("Video")
            self.assertTrue(window.queue_audio_format_combo.isHidden())
            self.assertFalse(window.queue_video_container_combo.isHidden())
            self.assertEqual(window.queue_video_container_combo.currentText(), "WebM")
            self.assertEqual(window.queue_video_codec_combo.currentText(), "vp9")
            self.assertEqual(window.queue_video_quality_combo.currentText(), "720p")
            self.assertEqual(window.queue_video_codec_combo.findText("h264"), -1)
            window.queue_video_container_combo.setCurrentText("MP4")
            self.assertEqual(window.queue_video_codec_combo.currentText(), "auto")
            self.assertEqual(window.queue_video_codec_combo.findText("vp9"), -1)
            window.format_combo.setCurrentIndex(-1)
            self.assertTrue(window.queue_options_row.isHidden())

    def test_settings_quality_page_owns_defaults_and_platform_overrides(self):
        with isolated_window() as (window, settings):
            window.default_audio_format_combo.setCurrentText("Ogg")
            window.default_audio_quality_combo.setCurrentText("192 kbps")
            window.v_container_combo.setCurrentText("MKV")
            window.v_codec_combo.setCurrentText("av1")
            window.default_video_quality_combo.setCurrentText("1080p")
            window.platform_quality_combos[("Audio", "YouTube")].setCurrentText("128 kbps")
            window.platform_quality_combos[("Video", "YouTube")].setCurrentText("480p")
            window.url_input.setText("https://www.youtube.com/watch?v=example")
            window.format_combo.setCurrentText("Audio")
            self.assertEqual(window.queue_audio_format_combo.currentText(), "Ogg")
            self.assertEqual(window.queue_audio_quality_combo.currentText(), "128 kbps")
            window.format_combo.setCurrentText("Video")
            self.assertEqual(window.queue_video_codec_combo.currentText(), "av1")
            self.assertEqual(window.queue_video_quality_combo.currentText(), "480p")
            self.assertEqual(settings.get("video_quality"), "1080p")
            self.assertTrue(window.settings_sections.widget(3).isAncestorOf(window.v_container_combo))

    def test_pending_profiles_reach_worker_and_saved_queue(self):
        with isolated_window() as (window, settings):
            window.format_combo.setCurrentText("Video")
            window._add_single_item_to_queue({
                "url": "https://example.org/video", "title": "Video",
                "media_type": "Video (Best)", "media_type_category": "Video",
            })
            window.queue_video_container_combo.setCurrentText("WebM")
            window.queue_video_codec_combo.setCurrentText("av1")
            window.queue_video_quality_combo.setCurrentText("720p")
            record = load_pending_queue()[0]["download_options"]
            self.assertEqual(record["quality"], "720p")
            self.assertEqual(record["settings"]["video_container"], "webm")
            self.assertEqual(record["settings"]["video_codec"], "av1")

            with patch("ui.main_window.WorkerThread") as worker:
                window.start_worker_for_widget(window.download_queue[0])
                call = worker.call_args.kwargs
                self.assertEqual(call["quality"], "720p")
                self.assertEqual(call["settings"].get("video_container"), "webm")
                self.assertEqual(call["settings"].get("video_codec"), "av1")
            window.active_workers.clear()
            window.download_queue[0].set_status("Done", "Success")

    def test_audio_quality_snapshot_does_not_follow_later_global_changes(self):
        with isolated_window() as (window, settings):
            window.format_combo.setCurrentText("Audio")
            window.queue_audio_quality_combo.setCurrentText("128 kbps")
            window._on_queue_preview_ready(
                {"title": "Song", "url": "https://example.org/song"},
                {"url": "https://example.org/song", "selected_type": "Audio",
                 "output_profile": window._queue_output_profile("Audio")},
            )
            settings.set("audio_quality", "320 kbps")
            with patch("ui.main_window.WorkerThread") as worker:
                window.start_worker_for_widget(window.download_queue[0])
                self.assertEqual(worker.call_args.kwargs["settings"].get("audio_quality"), "128 kbps")
            window.active_workers.clear()
            window.download_queue[0].set_status("Done", "Success")

    def test_legacy_quality_migration_keeps_independent_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            legacy = {
                "quality_settings": {"YouTube": "720p (HD)", "SoundCloud": "Worst Audio"},
                "video_codec": "vp9_av1",
            }
            (root / "settings.json").write_text(json.dumps(legacy), encoding="utf-8")
            with patch("core.settings.get_app_data_dir", return_value=root):
                settings = SettingsManager()
            self.assertEqual(media_defaults(settings, "Video", "YouTube")["quality"], "720p")
            self.assertEqual(media_defaults(settings, "Audio", "SoundCloud")["quality"], "Worst available")
            self.assertEqual(settings.get_quality("YouTube"), "720p (HD)")
            self.assertEqual(settings.get("video_codec"), "vp9_av1")
            self.assertEqual(settings.default_settings["quality_settings"]["YouTube"], "Best video")

    def test_format_selectors_parse_and_do_not_escape_resolution_limit(self):
        with YoutubeDL({"quiet": True}) as ydl:
            for container in ("mp4", "mkv", "webm"):
                for codec in compatible_video_codecs(container):
                    selector = video_format_selector("720p", container, codec)
                    ydl.build_format_selector(selector)
                    self.assertEqual(selector.count("[height<=720]"), 2)
                    self.assertNotIn("/bestvideo", selector)
            selector = ydl.build_format_selector(video_format_selector("720p", "webm", "vp9"))
            formats = [
                {"format_id": "audio", "url": "https://example.org/audio", "ext": "webm",
                 "vcodec": "none", "acodec": "opus"},
                {"format_id": "high", "url": "https://example.org/high", "ext": "webm",
                 "vcodec": "vp9", "acodec": "none", "height": 1080},
            ]
            self.assertEqual(list(selector({
                "formats": formats, "has_merged_format": False, "incomplete_formats": False,
            })), [])
            formats.insert(1, {
                "format_id": "low", "url": "https://example.org/low", "ext": "webm",
                "vcodec": "vp9", "acodec": "none", "height": 480,
            })
            selected = list(selector({
                "formats": formats, "has_merged_format": False, "incomplete_formats": False,
            }))
            self.assertEqual(len(selected), 1)
            self.assertEqual([stream["format_id"] for stream in selected[0]["requested_formats"]], ["low", "audio"])


if __name__ == "__main__":
    unittest.main()
