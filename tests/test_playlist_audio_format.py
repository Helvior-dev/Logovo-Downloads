import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QComboBox, QDialog, QLineEdit, QWidget

from core.playlists_manager import PlaylistsManager
from core.downloader import apply_cleanup_plan, postprocess_audio_file
from ui.main_window import MainWindow
from ui.workers import ApplyPlaylistSyncWorker, PlaylistSyncPlan, SyncPlaylistWorker, _analyze_playlist_sync


class PlaylistAudioFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_format_is_persisted_and_legacy_playlist_defaults_to_mp3(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("core.playlists_manager.get_app_data_dir", return_value=Path(temp_dir)):
                manager = PlaylistsManager()
                url = "https://example.org/playlist"
                playlist = manager.add_playlist(url, "Songs", temp_dir, audio_format="m4a")
                self.assertEqual(playlist["audio_format"], "m4a")
                self.assertEqual(PlaylistsManager().get_by_url(url)["audio_format"], "m4a")

                self.assertTrue(manager.set_audio_format(url, "mp3"))
                self.assertFalse(manager.set_audio_format(url, "unsupported"))
                self.assertEqual(PlaylistsManager().get_by_url(url)["audio_format"], "mp3")

                old_record = {"url": url, "folder_path": temp_dir, "media_type": "Audio"}
                manager.file_path.write_text(json.dumps([old_record]), encoding="utf-8")
                self.assertEqual(PlaylistsManager().get_by_url(url).get("audio_format", "mp3"), "mp3")

    def test_sync_entries_use_selected_format_without_changing_existing_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            old_file = Path(temp_dir) / "Old Song.mp3"
            old_file.write_bytes(b"m" * (600 * 1024))
            preview = {"count": 1, "entries": [{
                "id": "new-track", "title": "New Song", "uploader": "Artist",
                "url": "https://example.org/new-track",
            }]}
            playlist = {
                "folder_path": temp_dir, "media_type": "Audio", "audio_format": "m4a",
            }
            analysis = _analyze_playlist_sync(preview, playlist, None, None)
            self.assertEqual(analysis["entries"][0]["media_type"], "Audio (M4A)")
            self.assertEqual(analysis["missing_entries"][0]["media_type"], "Audio (M4A)")
            self.assertTrue(old_file.exists())
            self.assertEqual(preview["entries"][0].get("media_type"), None)

            playlist.pop("audio_format")
            legacy = _analyze_playlist_sync(preview, playlist, None, None)
            self.assertEqual(legacy["entries"][0]["media_type"], "Audio (Best)")

    def test_original_playlist_format_persists_and_sync_entries_keep_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            url = "https://example.org/playlist"
            with patch("core.playlists_manager.get_app_data_dir", return_value=root):
                manager = PlaylistsManager()
                manager.add_playlist(url, "Songs", folder, audio_format="original")
                playlist = PlaylistsManager().get_by_url(url)
            self.assertEqual(playlist["audio_format"], "original")
            analysis = _analyze_playlist_sync(
                {"entries": [{"id": "new", "url": "https://example.org/new", "title": "Song"}]},
                playlist, None, None,
            )
            self.assertEqual(analysis["entries"][0]["media_type"], "Audio (Original)")

    def test_original_sync_keeps_leftover_video_containers_without_mp3_conversion(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "leftover.webm"
            source.write_bytes(b"source audio" * 60000)
            playlist = {
                "url": "https://example.org/playlist", "folder_path": folder,
                "media_type": "Audio", "audio_format": "original",
            }
            plans = []
            planner = SyncPlaylistWorker(playlist, {})
            planner.finished_signal.connect(plans.append)
            with patch("ui.workers.get_video_preview", return_value={"is_playlist": True, "entries": [], "count": 0}):
                planner.run()
            self.assertEqual(len(plans), 1)
            self.assertFalse(any(action["action"] == "convert_to_audio" for action in plans[0].cleanup_actions))
            # An older/stale plan must not silently invoke the MP3 fallback either.
            plans[0].cleanup_actions = [{"path": source, "action": "convert_to_audio"}]
            worker = ApplyPlaylistSyncWorker(plans[0], [], {"playlist_cover_mode": "none"})
            results = []
            worker.finished_signal.connect(results.append)
            with patch("core.downloader.ensure_audio_format") as convert, patch(
                "ui.workers.restore_dates_from_order"
            ), patch("ui.workers.reindex_existing_playlist_files"):
                worker.run()
            self.assertEqual(len(results), 1)
            convert.assert_not_called()
            self.assertTrue(source.is_file())

    def test_new_playlist_dialog_saves_m4a_selection(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            from unittest.mock import Mock

            window = QWidget()
            window.settings = Mock()
            window.status_label = Mock()
            window.playlists_mgr = Mock()
            window.refresh_playlists_ui = Mock()
            window.get_cookies_config = Mock(return_value=None)
            window.settings.get.side_effect = lambda key, default=None: temp_dir if key in (
                "last_selected_folder", "download_path"
            ) else default
            selected = []

            def complete_dialog(dialog):
                edits = dialog.findChildren(QLineEdit)
                edits[0].setText("https://example.org/playlist")
                combos = dialog.findChildren(QComboBox)
                type_combo = next(combo for combo in combos if combo.findText("Audio") >= 0)
                audio_combo = next(combo for combo in combos if combo.findText("M4A") >= 0)
                type_combo.setCurrentText("Audio")
                self.assertTrue(audio_combo.isEnabled())
                audio_combo.setCurrentText("M4A")
                selected.append(audio_combo.currentText())
                return QDialog.DialogCode.Accepted

            with patch.object(QDialog, "exec", complete_dialog), patch(
                "ui.main_window.get_video_preview", return_value={"title": "Songs", "count": 1}
            ), patch("ui.main_window.apply_playlist_cover_settings"):
                MainWindow.track_new_playlist_dialog(window)

            self.assertEqual(selected, ["M4A"])
            self.assertEqual(window.playlists_mgr.add_playlist.call_args.kwargs["audio_format"], "m4a")

    def test_existing_playlist_format_change_uses_manager_and_waits_for_sync(self):
        from unittest.mock import Mock

        window = QWidget()
        window.playlists_mgr = Mock()
        window.status_label = Mock()
        window.refresh_playlists_ui = Mock()
        playlist = {"url": "https://example.org/playlist", "title": "Songs"}

        window._active_sync_urls = {playlist["url"]}
        MainWindow.set_tracked_playlist_audio_format(window, playlist, "m4a")
        window.playlists_mgr.set_audio_format.assert_not_called()

        window._active_sync_urls.clear()
        window.playlists_mgr.set_audio_format.return_value = True
        MainWindow.set_tracked_playlist_audio_format(window, playlist, "m4a")
        window.playlists_mgr.set_audio_format.assert_called_once_with(playlist["url"], "m4a")
        window.refresh_playlists_ui.assert_called_once()

    def test_cleanup_and_postprocess_use_selected_m4a_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "orphan.webm"
            source.write_bytes(b"media")
            source.with_suffix(".m4a").write_bytes(b"converted media")
            with patch("core.downloader.ensure_audio_format", return_value=source.with_suffix(".m4a")) as convert:
                apply_cleanup_plan([{"path": source, "action": "convert_to_audio"}], target_audio_ext=".m4a")
                convert.assert_called_once_with(source, ".m4a")

                postprocess_audio_file(source, target_audio_ext=".m4a")
                self.assertEqual(convert.call_args.args, (source, ".m4a"))

    def test_sync_apply_uses_m4a_path_for_confirmed_orphan_deletion(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "Old Track.webm"
            source.write_bytes(b"media")
            playlist = {
                "url": "https://example.org/playlist",
                "folder_path": temp_dir, "media_type": "Audio", "audio_format": "m4a",
            }
            plan = PlaylistSyncPlan(
                preview={"count": 0, "entries": []}, playlist=playlist, analysis={},
                cleanup_actions=[{"path": source, "action": "convert_to_audio"}],
                format_compat=None, playlist_format_update=None,
                redownload_from_scratch=False, redownload_files=[],
            )
            worker = ApplyPlaylistSyncWorker(
                plan, [source.name], {"playlist_cover_mode": "none", "create_nomedia_file": False}
            )
            results = []
            worker.finished_signal.connect(results.append)

            def convert(path, target_ext):
                self.assertEqual(target_ext, ".m4a")
                converted = path.with_suffix(target_ext)
                converted.write_bytes(b"m" * (600 * 1024))
                path.unlink()
                return converted

            with patch("core.downloader.ensure_audio_format", side_effect=convert), patch(
                "ui.workers.restore_dates_from_order"
            ), patch("ui.workers.reindex_existing_playlist_files"):
                worker.run()

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["deleted_files"], ["Old Track.m4a"])
            self.assertFalse(source.with_suffix(".m4a").exists())


if __name__ == "__main__":
    unittest.main()
