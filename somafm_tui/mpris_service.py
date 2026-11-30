"""MPRIS D-Bus service for media keys integration"""

import asyncio
import logging
import os
import hashlib
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Any, Dict

import requests
from dbus_next.aio.message_bus import MessageBus
from dbus_next.signature import Variant
from dbus_next.constants import BusType, PropertyAccess
from dbus_next.service import ServiceInterface, method, dbus_property

DBUS_NAME = "org.mpris.MediaPlayer2.somafm_tui"
DBUS_TITLE = "SomaFM TUI Player"
ARTWORKS_TIMEOUT = 10


class MediaPlayer2Interface(ServiceInterface):
    """MediaPlayer2 interface"""

    def __init__(self, player_instance):
        super().__init__("org.mpris.MediaPlayer2")
        self.player = player_instance

    @method()
    def Raise(self) -> None:
        pass

    @method()
    def Quit(self) -> None:
        request_stop = getattr(self.player, "request_stop", None)
        if callable(request_stop):
            request_stop()
            return
        state = getattr(self.player, "state", None)
        if state is not None:
            state.stop()
        self.player.running = False

    @dbus_property(access=PropertyAccess.READ)
    def CanQuit(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def CanRaise(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def HasTrackList(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def Identity(self) -> "s":
        return DBUS_TITLE

    @dbus_property(access=PropertyAccess.READ)
    def SupportedUriSchemes(self) -> "as":
        return ["http", "https"]

    @dbus_property(access=PropertyAccess.READ)
    def SupportedMimeTypes(self) -> "as":
        return ["audio/mpeg", "audio/mp3"]


class MediaPlayer2PlayerInterface(ServiceInterface):
    """MediaPlayer2.Player interface"""

    def __init__(self, player_instance, artworks_dir: Optional[str], with_artworks: bool):
        super().__init__("org.mpris.MediaPlayer2.Player")
        self.player = player_instance
        self.with_artworks = with_artworks
        self.artworks_dir = artworks_dir
        self._playback_status = "Stopped"
        self._metadata: Dict[str, Any] = {}
        self._playback_rate = 1.0
        self._position = 0  # microseconds
        # Thread pool for artwork caching (limited to 2 workers to prevent resource exhaustion)
        self._artwork_executor = ThreadPoolExecutor(max_workers=2)

    # The real player exposes controllers via player.playback/player.state.
    # Keep these lookups tolerant of lightweight test doubles.
    def _playback(self):
        return getattr(self.player, "playback", None)

    def _state(self):
        return getattr(self.player, "state", None)

    def _channels_for_display(self):
        state = self._state()
        if state is not None:
            try:
                channels = state.get_channels_to_display()
                if channels is not None:
                    return channels
            except (AttributeError, TypeError):
                pass
        return list(getattr(self.player, "channels", []) or [])

    def _selected_channel(self):
        state = self._state()
        if state is not None:
            try:
                channel = state.get_selected_channel()
                if channel is not None:
                    return channel
            except (AttributeError, TypeError):
                pass
        channels = self._channels_for_display()
        index = getattr(state, "current_index", 0) if state is not None else 0
        if 0 <= index < len(channels):
            return channels[index]
        return None

    def _run_on_main(self, callback) -> None:
        """Route a controller action to the curses thread when possible."""
        scheduler = getattr(self.player, "call_on_main_thread", None)
        if callable(scheduler):
            scheduler(callback)
        else:
            callback()

    def _toggle_pause(self) -> None:
        playback = self._playback()
        if playback is not None:
            self._run_on_main(playback.toggle_playback)

    def _play_selected(self) -> None:
        state = self._state()
        playback = self._playback()
        if state is None or playback is None:
            return
        channel = self._selected_channel()
        if channel is None:
            return
        index = getattr(state, "current_index", 0)

        def action() -> None:
            state.current_index = index
            playback.play_channel(channel, index)

        self._run_on_main(action)

    def _step_channel(self, delta: int) -> None:
        state = self._state()
        playback = self._playback()
        channels = self._channels_for_display()
        if state is None or playback is None or not channels:
            return
        index = (getattr(state, "current_index", 0) + delta) % len(channels)
        channel = channels[index]

        def action() -> None:
            state.current_index = index
            playback.play_channel(channel, index)

        self._run_on_main(action)

    @method()
    def Next(self) -> None:
        self._step_channel(1)

    @method()
    def Previous(self) -> None:
        self._step_channel(-1)

    @method()
    def Pause(self) -> None:
        playback = self._playback()
        if playback is not None and playback.is_playing and not playback.is_paused:
            self._toggle_pause()

    @method()
    def PlayPause(self) -> None:
        playback = self._playback()
        if playback is not None and playback.is_playing:
            self._toggle_pause()
        else:
            self._play_selected()

    @method()
    def Stop(self) -> None:
        playback = self._playback()
        if playback is not None and playback.is_playing:
            self._run_on_main(playback.stop_playback)

    @method()
    def Play(self) -> None:
        playback = self._playback()
        if playback is None:
            return
        if playback.is_playing and playback.is_paused:
            self._toggle_pause()
        elif not playback.is_playing:
            self._play_selected()

    @method()
    def Seek(self, offset: "x") -> None:
        """Seek by offset in microseconds"""
        # For live streams, seeking is not supported
        pass

    @method()
    def SetPosition(self, track_id: "o", position: "x") -> None:
        """Set position to position microseconds"""
        # For live streams, position setting is not supported
        pass

    @dbus_property(access=PropertyAccess.READ)
    def PlaybackStatus(self) -> "s":
        playback = self._playback()
        if playback is not None:
            try:
                return playback.get_playback_status()
            except (AttributeError, TypeError):
                pass
        return self._playback_status

    @dbus_property(access=PropertyAccess.READ)
    def Metadata(self) -> "a{sv}":
        return self._metadata

    @dbus_property()
    def Volume(self) -> "d":
        playback = self._playback()
        if playback is not None:
            try:
                return max(0.0, min(1.0, playback.get_volume() / 100.0))
            except (AttributeError, TypeError, ZeroDivisionError):
                pass
        return 1.0

    @Volume.setter
    def Volume(self, value: "d") -> None:
        """Set volume (0.0 - 1.0)"""
        playback = self._playback()
        if playback is not None:
            volume = round(max(0.0, min(1.0, float(value))) * 100)
            self._run_on_main(lambda: playback.set_volume(volume))

    @dbus_property(access=PropertyAccess.READ)
    def Position(self) -> "x":
        return self._position

    @dbus_property()
    def PlaybackRate(self) -> "d":
        return self._playback_rate

    @PlaybackRate.setter
    def PlaybackRate(self, value: "d") -> None:
        """Set playback rate"""
        # Clamp to valid range (0.1 - 10.0)
        self._playback_rate = max(0.1, min(10.0, value))

    @dbus_property(access=PropertyAccess.READ)
    def CanGoNext(self) -> "b":
        return bool(self._channels_for_display())

    @dbus_property(access=PropertyAccess.READ)
    def CanGoPrevious(self) -> "b":
        return bool(self._channels_for_display())

    @dbus_property(access=PropertyAccess.READ)
    def CanPlay(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def CanPause(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def CanSeek(self) -> "b":
        return False

    @dbus_property(access=PropertyAccess.READ)
    def CanControl(self) -> "b":
        return True

    def update_playback_status(self, status: str) -> None:
        """Update playback status"""
        if self._playback_status != status:
            self._playback_status = status
            self._emit_properties_changed({"PlaybackStatus": status})

    def update_metadata(self, metadata_dict: Dict[str, Any]) -> None:
        """Update track metadata"""
        mpris_metadata: Dict[str, Any] = {}

        if "artist" in metadata_dict and metadata_dict["artist"] != "Loading...":
            mpris_metadata["xesam:artist"] = Variant("as", [metadata_dict["artist"]])

        if "title" in metadata_dict and metadata_dict["title"] != "Loading...":
            mpris_metadata["xesam:title"] = Variant("s", metadata_dict["title"])

        channel = None
        playback = self._playback()
        if playback is not None:
            channel = getattr(playback, "current_channel", None)
        if channel is None:
            channel = self._selected_channel()

        if channel is not None:
            mpris_metadata["xesam:album"] = Variant("s", channel.title)
            mpris_metadata["mpris:trackid"] = Variant(
                "o", f"/org/somafm/track/{channel.id}"
            )

            if channel.description:
                mpris_metadata["xesam:comment"] = Variant(
                    "s", channel.description
                )

            if self.with_artworks:
                artwork_url = None
                if channel.largeimage:
                    artwork_url = channel.largeimage
                elif channel.image:
                    artwork_url = channel.image

                if artwork_url:
                    local_img_or_url = self._cache_artwork(artwork_url)
                    mpris_metadata["mpris:artUrl"] = Variant("s", local_img_or_url)

        self._metadata = mpris_metadata
        self._emit_properties_changed({"Metadata": mpris_metadata})

    def _cache_artwork(self, artwork_url: str) -> str:
        """Cache artwork image"""
        if not self.artworks_dir:
            return artwork_url

        ext = os.path.splitext(artwork_url)[1] or ".jpg"
        filename = hashlib.sha256(artwork_url.encode()).hexdigest() + ext
        filepath = os.path.join(self.artworks_dir, filename)

        if not os.path.exists(filepath):
            # Try async cache in background using limited thread pool
            self._artwork_executor.submit(self._async_cache_artwork, artwork_url, filepath)
            return artwork_url

        return filepath

    def _async_cache_artwork(self, artwork_url: str, filepath: str) -> None:
        """Asynchronously cache artwork"""
        try:
            response = requests.get(artwork_url, timeout=ARTWORKS_TIMEOUT)
            response.raise_for_status()
            with open(filepath, "wb") as f:
                f.write(response.content)
            logging.debug(f"Artwork cached: {filepath}")
        except requests.RequestException as e:
            logging.error(f"Failed to cache artwork: {e}")
        except IOError as e:
            logging.error(f"Failed to save artwork: {e}")

    def _emit_properties_changed(self, changed_properties: Dict[str, Any]) -> None:
        """Emit properties changed signal"""
        try:
            self.emit_properties_changed(changed_properties, [])
        except (ConnectionError, TimeoutError) as e:
            logging.error(f"D-Bus emit properties failed: {e}")
        except (OSError, IOError) as e:
            logging.error(f"D-Bus I/O error: {e}")


class MPRISService:
    """MPRIS service"""

    def __init__(self, player_instance, cache_dir: str):
        self.player = player_instance
        self.bus: Optional[MessageBus] = None
        self.player_interface: Optional[MediaPlayer2PlayerInterface] = None
        self.root_interface: Optional[MediaPlayer2Interface] = None
        self.cache_dir = cache_dir
        self.dbus_send_metadata = player_instance.config.get("dbus_send_metadata", False)
        self.dbus_send_metadata_artworks = player_instance.config.get(
            "dbus_send_metadata_artworks", False
        )
        self.dbus_cache_metadata_artworks = player_instance.config.get(
            "dbus_cache_metadata_artworks", False
        )

        if self.dbus_send_metadata and self.dbus_send_metadata_artworks and self.dbus_cache_metadata_artworks:
            self.artworks_dir = os.path.join(self.cache_dir, "artworks")
            os.makedirs(self.artworks_dir, exist_ok=True)
        else:
            self.artworks_dir = None

    async def start(self) -> bool:
        """Start MPRIS service"""
        try:
            self.bus = await MessageBus(bus_type=BusType.SESSION).connect()
            self.root_interface = MediaPlayer2Interface(self.player)
            self.player_interface = MediaPlayer2PlayerInterface(
                self.player,
                artworks_dir=self.artworks_dir,
                with_artworks=self.dbus_send_metadata_artworks,
            )
            self.bus.export("/org/mpris/MediaPlayer2", self.root_interface)
            self.bus.export("/org/mpris/MediaPlayer2", self.player_interface)
            await self.bus.request_name(DBUS_NAME)
            logging.info("MPRIS service started")
            return True
        except (ConnectionError, TimeoutError) as e:
            logging.error(f"D-Bus connection failed: {e}")
            return False
        except (ValueError, TypeError) as e:
            logging.error(f"D-Bus configuration error: {e}")
            return False
        except (OSError, IOError) as e:
            logging.error(f"D-Bus I/O error: {e}")
            return False

    async def stop(self) -> None:
        """Stop MPRIS service"""
        if self.bus:
            try:
                await self.bus.release_name(DBUS_NAME)
                self.bus.disconnect()
            except (ConnectionError, TimeoutError) as e:
                logging.warning(f"D-Bus disconnection error: {e}")
            except (OSError, IOError) as e:
                logging.warning(f"D-Bus I/O error during stop: {e}")
        # Shutdown artwork executor
        if self.player_interface and hasattr(self.player_interface, '_artwork_executor'):
            self.player_interface._artwork_executor.shutdown(wait=False)

    def update_playback_status(self, status: str) -> None:
        """Update playback status"""
        if self.player_interface:
            self.player_interface.update_playback_status(status)

    def update_metadata(self, metadata: Dict[str, Any]) -> None:
        """Update metadata"""
        if self.player_interface:
            self.player_interface.update_metadata(metadata)


def run_mpris_loop(mpris_service: MPRISService) -> None:
    """Run MPRIS loop"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(mpris_service.start())
        loop.run_forever()
    except (KeyboardInterrupt, SystemExit):
        logging.info("MPRIS loop terminated by user")
    except (asyncio.CancelledError, asyncio.TimeoutError) as e:
        logging.error(f"MPRIS async error: {e}")
    except (OSError, IOError) as e:
        logging.error(f"MPRIS loop I/O error: {e}")
