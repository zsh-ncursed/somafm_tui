"""Tests for mpris_service module."""

import pytest
from unittest.mock import Mock, patch, AsyncMock

from somafm_tui.mpris_service import (
    MPRISService,
    MediaPlayer2Interface,
    MediaPlayer2PlayerInterface,
    DBUS_NAME,
)
from somafm_tui.models import Channel


class FakePlayback:
    def __init__(self, channel: Channel):
        self.current_channel = channel
        self.is_playing = True
        self.is_paused = False
        self.volume = 40
        self.toggled = 0
        self.stopped = 0
        self.played = []

    def toggle_playback(self):
        self.toggled += 1

    def stop_playback(self):
        self.stopped += 1

    def play_channel(self, channel, index=0):
        self.played.append((channel, index))

    def get_volume(self):
        return self.volume

    def set_volume(self, volume):
        self.volume = volume

    def get_playback_status(self):
        return "Playing"


class FakeState:
    def __init__(self, channels):
        self.channels = channels
        self.current_index = 0

    def get_channels_to_display(self):
        return self.channels

    def get_selected_channel(self):
        return self.channels[self.current_index]


class FakePlayer:
    def __init__(self):
        self.channels = [Channel(id="a", title="A"), Channel(id="b", title="B")]
        self.state = FakeState(self.channels)
        self.playback = FakePlayback(self.channels[0])
        self.stop_requested = 0

    def call_on_main_thread(self, callback):
        callback()

    def request_stop(self):
        self.stop_requested += 1


def make_interface(player):
    interface = MediaPlayer2PlayerInterface(
        player, artworks_dir=None, with_artworks=False
    )
    return interface


class TestMPRISPlayerInterface:
    """Player-control methods must use PlaybackController/StateManager."""

    def test_next_uses_displayed_channels(self):
        player = FakePlayer()
        interface = make_interface(player)
        try:
            interface.Next()
            assert player.state.current_index == 1
            assert player.playback.played == [(player.channels[1], 1)]
        finally:
            interface._artwork_executor.shutdown(wait=False)

    def test_pause_delegates_to_playback(self):
        player = FakePlayer()
        interface = make_interface(player)
        try:
            interface.Pause()
            assert player.playback.toggled == 1
        finally:
            interface._artwork_executor.shutdown(wait=False)

    def test_volume_round_trips_through_playback(self):
        player = FakePlayer()
        interface = make_interface(player)
        try:
            assert interface.Volume == pytest.approx(0.4)
            interface.Volume = 0.75
            assert player.playback.volume == 75
        finally:
            interface._artwork_executor.shutdown(wait=False)

    def test_metadata_uses_playback_current_channel(self):
        player = FakePlayer()
        interface = make_interface(player)
        try:
            interface.update_metadata({"artist": "Artist", "title": "Title"})
            assert interface.Metadata["xesam:album"].value == "A"
        finally:
            interface._artwork_executor.shutdown(wait=False)

    def test_seek_is_not_advertised_for_live_streams(self):
        player = FakePlayer()
        interface = make_interface(player)
        try:
            assert interface.CanSeek is False
        finally:
            interface._artwork_executor.shutdown(wait=False)

    def test_quit_requests_graceful_stop(self):
        player = FakePlayer()
        interface = MediaPlayer2Interface(player)

        interface.Quit()

        assert player.stop_requested == 1

# Note: MediaPlayer2Interface and MediaPlayer2PlayerInterface tests are skipped
# because dbus_next properties require a real D-Bus connection to test properly.
# These interfaces are tested indirectly through MPRISService tests.


class TestMPRISService:
    """Tests for MPRISService class."""

    def test_init(self):
        """Should initialize service."""
        player = Mock()
        player.config = {
            "dbus_send_metadata": True,
            "dbus_send_metadata_artworks": True,
            "dbus_cache_metadata_artworks": True,
        }

        with patch('os.makedirs'):
            service = MPRISService(player, cache_dir="/tmp/cache")

            assert service.player is player
            assert service.bus is None
            assert service.artworks_dir is not None

    def test_init_without_artworks(self):
        """Should not create artworks dir when disabled."""
        player = Mock()
        player.config = {
            "dbus_send_metadata": False,
            "dbus_send_metadata_artworks": False,
            "dbus_cache_metadata_artworks": False,
        }

        service = MPRISService(player, cache_dir="/tmp/cache")

        assert service.artworks_dir is None

    def test_update_playback_status(self):
        """Should update playback status via interface."""
        player = Mock()
        player.config = {"dbus_send_metadata": False}
        service = MPRISService(player, cache_dir="/tmp/cache")
        service.player_interface = Mock()
        service.player_interface.update_playback_status = Mock()

        service.update_playback_status("Playing")

        service.player_interface.update_playback_status.assert_called_once()

    def test_update_playback_status_no_interface(self):
        """Should handle missing interface."""
        player = Mock()
        player.config = {"dbus_send_metadata": False}
        service = MPRISService(player, cache_dir="/tmp/cache")
        service.player_interface = None

        # Should not raise
        service.update_playback_status("Playing")

    def test_update_metadata(self):
        """Should update metadata via interface."""
        player = Mock()
        player.config = {"dbus_send_metadata": False}
        service = MPRISService(player, cache_dir="/tmp/cache")
        service.player_interface = Mock()
        service.player_interface.update_metadata = Mock()

        service.update_metadata({"artist": "Artist"})

        service.player_interface.update_metadata.assert_called_once()

    def test_update_metadata_no_interface(self):
        """Should handle missing interface."""
        player = Mock()
        player.config = {"dbus_send_metadata": False}
        service = MPRISService(player, cache_dir="/tmp/cache")
        service.player_interface = None

        # Should not raise
        service.update_metadata({"artist": "Artist"})

    def test_start_connection_error(self):
        """Should handle connection error on start."""
        player = Mock()
        player.config = {"dbus_send_metadata": False}
        service = MPRISService(player, cache_dir="/tmp/cache")

        with patch('somafm_tui.mpris_service.MessageBus', side_effect=ConnectionError("error")):
            import asyncio
            loop = asyncio.new_event_loop()
            try:
                result = loop.run_until_complete(service.start())
                assert result is False
            finally:
                loop.close()

    def test_stop_with_bus(self):
        """Should stop service when bus exists."""
        player = Mock()
        player.config = {"dbus_send_metadata": False}
        service = MPRISService(player, cache_dir="/tmp/cache")

        mock_bus = Mock()
        mock_bus.release_name = AsyncMock()
        mock_bus.disconnect = Mock()
        service.bus = mock_bus

        import asyncio
        asyncio.run(service.stop())

        mock_bus.release_name.assert_awaited_once_with(DBUS_NAME)
        mock_bus.disconnect.assert_called_once()
