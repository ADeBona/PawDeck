"""Provider routing and local launcher discovery with simulated Windows apps."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import access
import sources
import windows_controls as wc


def session(app, playing=True):
    return SimpleNamespace(source_app_user_model_id=app,
                           get_playback_info=lambda: SimpleNamespace(playback_status=int(playing)))


class SourceTests(unittest.TestCase):
    def test_strict_player_and_active_home(self):
        backend = wc.Backend.__new__(wc.Backend)
        spotify = session("SpotifyAB.SpotifyMusic_123!Spotify")
        apple = session("AppleInc.AppleMusicWin_123!App", False)
        backend._manager = SimpleNamespace(get_sessions=lambda: [spotify, apple])
        backend._media_api = SimpleNamespace(
            GlobalSystemMediaTransportControlsSessionPlaybackStatus=SimpleNamespace(PLAYING=1))
        backend.config = {"prefer_player": "apple"}
        self.assertIs(backend._session(), spotify)
        self.assertIs(backend._session(True), apple)
        backend.config.update(homeMedia="preferred")
        self.assertIs(backend._session(), apple)
        backend.config.update(prefer_player="youtube")
        self.assertIsNone(backend._session())
        self.assertEqual(wc.pretty(apple.source_app_user_model_id), "Apple Music")

    def test_unknown_browser_media_requires_opt_in(self):
        tabs = [session("chrome.exe"), session("brave.exe")]
        no_match = lambda s, p: False
        for mode in ("browser", "named"):
            self.assertEqual(sources.match_sessions(tabs, "youtube", mode, no_match), [])
        self.assertEqual(sources.match_sessions(tabs[:1], "youtube", "named", no_match), [])
        self.assertEqual(sources.match_sessions(tabs[:1], "youtube", "browser", no_match), tabs[:1])
        self.assertEqual(sources.match_sessions(tabs[:1], "spotify", "browser", no_match), [])
        self.assertEqual(sources.match_sessions(tabs, "apple", "named", lambda s,p:s is tabs[1]), tabs[1:])
        yt = session("YouTube Music.exe")
        self.assertEqual(sources.match_sessions(tabs+[yt], "youtube", "browser", no_match), [yt])

    def test_does_not_skip_after_session_switch(self):
        backend = wc.Backend.__new__(wc.Backend)
        app = session("Spotify.exe")
        app.try_skip_next_async = Mock()
        backend._session = lambda _: app
        with self.assertRaises(RuntimeError):
            backend._transport("next", True, "Apple Music")
        app.try_skip_next_async.assert_not_called()

    def test_persisted_options_are_allowlisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            values = dict(musicStyle="vinyl", prefer_player="youtube", homeMedia="preferred",
                          webSession="named", truckGame="ats", mcLauncher="official")
            access.save(path, values)
            self.assertEqual(access.settings(path, sources.DEFAULTS), values)
            access.save(path, {key:"file://path" for key in values})
            self.assertEqual(access.settings(path, sources.DEFAULTS), sources.DEFAULTS)

    def test_catalog_only_exposes_recognized_launchers(self):
        apps = [dict(name="Minecraft Launcher", app="Store!App", exe=""),
                dict(name="Other", app="Other", exe="other"),
                dict(name="Modrinth App", app="https://example.com", exe="")]
        catalog = sources.Catalog()
        with patch.dict(sources.os.environ, {}, clear=True):
            catalog.targets = sources.discover(apps, Path("Prism")/"prismlauncher.exe")
        self.assertEqual([x["id"] for x in catalog.public()], ["prism","official"])
        self.assertNotIn("Store!", json.dumps(catalog.public()))
        with patch.object(sources.os, "startfile") as launch:
            with self.assertRaises(RuntimeError):
                catalog.open("Store!App")
            launch.assert_not_called()
            self.assertEqual(catalog.open("official"),"Minecraft Launcher")
            launch.assert_called_once_with(sources.start_menu.START+"Store!App")

    def test_web_fallback_is_fixed(self):
        catalog = sources.Catalog()
        with patch.object(sources.os, "startfile") as launch:
            catalog.music("youtube")
            launch.assert_called_once_with("https://music.youtube.com/")
            with self.assertRaises(KeyError):
                catalog.music("file:sample")
