import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL

from core.downloader import clean_media_url
from core.preview import get_video_preview


class PreviewYoutubeDL:
    options = []
    urls = []
    response = {}

    def __init__(self, options):
        type(self).options.append(options)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def extract_info(self, url, download=False):
        type(self).urls.append(url)
        return type(self).response


class MusicPreviewTests(unittest.TestCase):
    def setUp(self):
        PreviewYoutubeDL.options = []
        PreviewYoutubeDL.urls = []
        PreviewYoutubeDL.response = {}

    def test_music_album_preserves_music_hostname_and_track_links(self):
        url = "https://music.youtube.com/browse/MPREb_cLHyGXFKPKz?si=tracking"
        PreviewYoutubeDL.response = {
            "_type": "playlist", "title": "Album",
            "entries": [{"id": "t_-2FjNLzzM", "title": "Track", "duration": 180}],
        }
        with patch("core.preview.yt_dlp.YoutubeDL", PreviewYoutubeDL):
            result = get_video_preview(url)
        self.assertTrue(result["is_playlist"])
        self.assertEqual(result["count"], 1)
        self.assertTrue(PreviewYoutubeDL.urls[0].startswith("https://music.youtube.com/browse/MPRE"))
        self.assertEqual(result["entries"][0]["url"], "https://music.youtube.com/watch?v=t_-2FjNLzzM")
        self.assertNotIn("skip", PreviewYoutubeDL.options[0].get("extractor_args", {}).get("youtubetab", {}))

    def test_cookie_preview_keeps_authentication_and_requests_music_client(self):
        PreviewYoutubeDL.response = {
            "id": "t_-2FjNLzzM", "title": "Track",
            "formats": [{"format_id": "141", "vcodec": "none", "acodec": "mp4a.40.2"}],
        }
        with patch("core.preview.yt_dlp.YoutubeDL", PreviewYoutubeDL), patch(
            "core.preview.is_valid_netscape_cookies", return_value=True
        ):
            result = get_video_preview(
                "https://music.youtube.com/watch?v=t_-2FjNLzzM",
                {"use": True, "source": "file", "file": "local-cookies.txt"},
            )
        self.assertEqual(result["title"], "Track")
        options = PreviewYoutubeDL.options[0]
        self.assertEqual(options["cookiefile"], "local-cookies.txt")
        self.assertEqual(options["extractor_args"]["youtube"]["player_client"], ["default", "web_music"])
        self.assertEqual(PreviewYoutubeDL.urls, ["https://music.youtube.com/watch?v=t_-2FjNLzzM"])
        self.assertTrue(options["ignore_no_formats_error"])
        self.assertEqual(options["remote_components"], ["ejs:github"])
        self.assertEqual(len(PreviewYoutubeDL.options), 1)

    def test_preview_selector_handles_audio_only_and_video_only_metadata(self):
        PreviewYoutubeDL.response = {"title": "Track", "formats": [{"vcodec": "none", "acodec": "opus"}]}
        with patch("core.preview.yt_dlp.YoutubeDL", PreviewYoutubeDL):
            get_video_preview("https://music.youtube.com/watch?v=t_-2FjNLzzM")
        with YoutubeDL({"quiet": True}) as ydl:
            selector = ydl.build_format_selector(PreviewYoutubeDL.options[0]["format"])
            for vcodec, acodec in (("none", "opus"), ("avc1", "none"), ("avc1", "mp4a")):
                with self.subTest(vcodec=vcodec, acodec=acodec):
                    formats = [{
                        "format_id": "only", "url": "https://example.org/media",
                        "ext": "webm", "vcodec": vcodec, "acodec": acodec,
                    }]
                    selected = list(selector({
                        "formats": formats, "has_merged_format": False, "incomplete_formats": True,
                    }))
                    self.assertEqual(selected[0]["format_id"], "only")

    def test_image_only_response_is_not_reported_as_playable_preview(self):
        PreviewYoutubeDL.response = {"title": "Track", "formats": [
            {"format_id": "sb0", "vcodec": "images", "acodec": "none"},
        ]}
        with patch("core.preview.yt_dlp.YoutubeDL", PreviewYoutubeDL):
            self.assertIsNone(get_video_preview("https://music.youtube.com/watch?v=t_-2FjNLzzM"))

    def test_music_watch_cleaning_retains_host_but_drops_tracking(self):
        self.assertEqual(
            clean_media_url(
                "https://music.youtube.com/watch?v=t_-2FjNLzzM&list=PLalbum&si=tracking",
                keep_list=True, preserve_music=True,
            ),
            "https://music.youtube.com/watch?v=t_-2FjNLzzM&list=PLalbum",
        )

    def test_failed_authenticated_preview_does_not_retry_anonymously(self):
        with patch("core.preview.yt_dlp.YoutubeDL") as factory:
            factory.return_value.__enter__.return_value.extract_info.side_effect = RuntimeError("Authentication failed")
            result = get_video_preview(
                "https://music.youtube.com/watch?v=t_-2FjNLzzM",
                {"use": True, "source": "browser", "browser": "firefox"},
            )
        self.assertIsNone(result)
        self.assertEqual(factory.call_count, 1)
        self.assertEqual(factory.call_args.args[0]["cookiesfrombrowser"], ("firefox", None, None, None))


if __name__ == "__main__":
    unittest.main()
