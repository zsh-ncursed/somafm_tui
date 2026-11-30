"""State manager module.

Manages application state including navigation, search, sleep timer, and UI state.
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional, Set, Callable

from ..models import Channel
from ..timer import SleepTimer
from ..themes import get_theme_names, get_color_themes
from ..config import save_config
from ..channels import (
    filter_channels_by_query,
    load_favorites,
    sort_channels_by_usage,
    clean_channel_usage,
    load_channel_usage,
)
from ..constants import (
    MAX_SEARCH_QUERY_LENGTH,
    MAX_SLEEP_TIMER_MINUTES,
    MIN_SLEEP_TIMER_MINUTES,
    MAX_SLEEP_INPUT_DIGITS,
    SLEEP_FIRST_DIGIT_MAX,
    SLEEP_SECOND_DIGIT_AFTER_4_MAX,
    TIMER_DISPLAY_UPDATE_INTERVAL,
)


class StateManager:
    """Manager for application state.
    
    Responsibilities:
    - Application lifecycle (running flag)
    - Navigation state (current_index, scroll_offset)
    - Search state (is_searching, search_query, filtered_channels)
    - Sleep timer state
    - Help overlay state
    - Theme management
    - Channel list management
    """

    def __init__(
        self,
        config: Dict[str, Any],
        channels: List[Channel],
        cache_dir: str,
        config_file: str,
    ):
        self.config = config
        self.channels = channels
        self.cache_dir = cache_dir
        self.config_file = config_file

        # Application state
        self.running = True
        self.current_index = 0
        self.scroll_offset = 0

        # Search state
        self.is_searching = False
        self.search_query = ""
        self.filtered_channels: List[Channel] = []

        # Help state
        self.show_help = False
        self.help_scroll = 0

        # Sleep timer state
        self.sleep_timer = SleepTimer()
        self.sleep_overlay_active = False
        self.sleep_input = ""
        self._last_timer_display = 0.0

        # Theme state
        self._current_theme = config.get("theme", "default")

        # Favorites filter state
        self.show_only_favorites = config.get("show_only_favorites", False)
        self._favorites_file = os.path.join(
            os.path.dirname(config_file), "channel_favorites.json"
        )
        self._favorites_cache: Optional[Set[str]] = None
        self._favorites_cache_mtime: Optional[float] = None
        self._favorites_cache_path: Optional[str] = None

        # Footer visibility state
        self.show_footer = config.get("show_footer", True)

        # Callbacks
        self._on_state_change: Optional[Callable] = None
        self._on_theme_change: Optional[Callable] = None

    def set_on_state_change(self, callback: Callable) -> None:
        """Set callback for state changes."""
        self._on_state_change = callback

    def set_on_theme_change(self, callback: Callable) -> None:
        """Set callback for theme changes."""
        self._on_theme_change = callback

    def get_channels_to_display(self) -> List[Channel]:
        """Get list of channels to display based on current state.
        
        Returns filtered channels if searching, otherwise all channels.
        """
        channels = self.channels
        
        # Filter by search query
        if self.is_searching:
            if self.search_query:
                channels = filter_channels_by_query(channels, self.search_query)
            return channels
        
        # Filter by favorites if enabled. An empty favorites set means an
        # empty list, not "show everything".
        if self.show_only_favorites:
            favorites = self.get_channel_favorites(self._favorites_file)
            channels = [ch for ch in channels if ch.id in favorites]

        return channels

    def navigate_up(self, step: int = 1) -> None:
        """Navigate up in channel list."""
        channels = self.get_channels_to_display()
        if channels:
            self.current_index = max(0, self.current_index - step)
            self._notify_state_change()

    def navigate_down(self, step: int = 1) -> None:
        """Navigate down in channel list."""
        channels = self.get_channels_to_display()
        if channels:
            self.current_index = min(len(channels) - 1, self.current_index + step)
            self._notify_state_change()

    def set_current_index(self, index: int) -> None:
        """Select an index in the current display list and redraw."""
        channels = self.get_channels_to_display()
        if channels:
            self.current_index = max(0, min(len(channels) - 1, index))
        else:
            self.current_index = 0
        self._notify_state_change()

    def navigate_page_up(self, page_size: int = 10) -> None:
        """Navigate page up."""
        self.navigate_up(page_size)

    def navigate_page_down(self, page_size: int = 10) -> None:
        """Navigate page down."""
        self.navigate_down(page_size)

    def update_scroll_offset(self, panel_height: int) -> None:
        """Update scroll offset to keep current selection visible.
        
        Args:
            panel_height: Height of the channel panel in rows
        """
        channels = self.get_channels_to_display()
        visible_channels = panel_height - 3
        max_scroll = max(0, len(channels) - visible_channels)

        if self.current_index < self.scroll_offset:
            self.scroll_offset = self.current_index
        elif self.current_index >= self.scroll_offset + visible_channels:
            self.scroll_offset = min(max_scroll, self.current_index - visible_channels + 1)

        self.scroll_offset = max(0, min(max_scroll, self.scroll_offset))

        # Ensure current selection is visible
        if self.current_index >= len(channels):
            self.current_index = max(0, len(channels) - 1)

    def start_search(self) -> None:
        """Enter search mode."""
        self.is_searching = True
        self.search_query = ""
        self.current_index = 0
        self._notify_state_change()

    def exit_search(self) -> None:
        """Exit search mode."""
        self.is_searching = False
        self.search_query = ""
        self._notify_state_change()

    def add_search_char(self, char: str) -> None:
        """Add character to search query.

        Limits search query length to prevent overflow and filters out
        potentially problematic characters.
        """
        if isinstance(char, str) and len(char) == 1 and char.isprintable():
            # Limit search query length to MAX_SEARCH_QUERY_LENGTH characters
            if len(self.search_query) >= MAX_SEARCH_QUERY_LENGTH:
                return
            # Filter out control characters (except basic printable ASCII)
            if ord(char) < 32 or ord(char) > 126:
                return
            self.search_query += char
            self.current_index = 0
            self._notify_state_change()

    def remove_search_char(self) -> None:
        """Remove last character from search query."""
        if self.search_query:
            self.search_query = self.search_query[:-1]
            self.current_index = 0
            self._notify_state_change()

    def toggle_help(self) -> None:
        """Toggle help overlay."""
        self.show_help = not self.show_help
        self.help_scroll = 0
        self._notify_state_change()

    def scroll_help(self, delta: int, max_scroll: int) -> None:
        """Scroll the help overlay within its available content height."""
        self.help_scroll = max(0, min(max_scroll, self.help_scroll + delta))
        self._notify_state_change()

    def toggle_show_only_favorites(self) -> None:
        """Toggle show only favorites mode."""
        self.show_only_favorites = not self.show_only_favorites
        self.config["show_only_favorites"] = self.show_only_favorites
        save_config(self.config, self.config_file)
        self.current_index = 0
        self._notify_state_change()

    def toggle_show_footer(self) -> None:
        """Toggle footer visibility."""
        self.show_footer = not self.show_footer
        self.config["show_footer"] = self.show_footer
        save_config(self.config, self.config_file)
        self._notify_state_change()

    def hide_help(self) -> None:
        """Hide help overlay."""
        self.show_help = False
        self.help_scroll = 0
        self._notify_state_change()

    def show_sleep_overlay(self) -> None:
        """Show sleep timer input overlay."""
        self.sleep_overlay_active = True
        self.sleep_input = ""

    def hide_sleep_overlay(self) -> None:
        """Hide sleep timer input overlay."""
        self.sleep_overlay_active = False
        self.sleep_input = ""

    def add_sleep_input(self, digit: str) -> None:
        """Add digit to sleep timer input.

        Args:
            digit: Digit character (0-9)

        Note:
            Maximum sleep timer is MAX_SLEEP_TIMER_MINUTES minutes (8 hours).
            Input validation prevents entering values > MAX_SLEEP_TIMER_MINUTES.
        """
        if isinstance(digit, str) and digit.isdigit():
            if len(self.sleep_input) >= MAX_SLEEP_INPUT_DIGITS:
                return  # Max length reached

            # Calculate potential new value
            potential_value = int(self.sleep_input + digit) if self.sleep_input else int(digit)

            # Reject if exceeds maximum
            if potential_value > MAX_SLEEP_TIMER_MINUTES:
                return

            # Additional validation: prevent entering invalid intermediate values
            # that could lead to confusion (e.g., 47 is OK, but user can't reach 480 from there)
            if len(self.sleep_input) == 0:
                # First digit: 1-4 only
                if digit in '1234':
                    self.sleep_input += digit
            elif len(self.sleep_input) == 1:
                # Second digit: depends on first
                first_digit = int(self.sleep_input)
                if first_digit < SLEEP_FIRST_DIGIT_MAX:
                    # 1-3: any digit OK (10-399 range)
                    self.sleep_input += digit
                else:
                    # 4: only 0-8 OK (40-48 range)
                    if int(digit) <= SLEEP_SECOND_DIGIT_AFTER_4_MAX:
                        self.sleep_input += digit
            else:
                # Third digit: already validated by potential_value <= MAX_SLEEP_TIMER_MINUTES
                self.sleep_input += digit

    def remove_sleep_input(self) -> None:
        """Remove last digit from sleep timer input."""
        if self.sleep_input:
            self.sleep_input = self.sleep_input[:-1]

    def set_sleep_timer(self, minutes: int) -> bool:
        """Set sleep timer.

        Args:
            minutes: Minutes until shutdown (MIN_SLEEP_TIMER_MINUTES-MAX_SLEEP_TIMER_MINUTES)

        Returns:
            True if timer was set successfully, False if invalid

        Note:
            Maximum sleep timer is MAX_SLEEP_TIMER_MINUTES minutes (8 hours).
        """
        if MIN_SLEEP_TIMER_MINUTES <= minutes <= MAX_SLEEP_TIMER_MINUTES:
            self.sleep_timer.set(minutes)
            self.sleep_overlay_active = False
            self.sleep_input = ""
            return True
        return False

    def cancel_sleep_timer(self) -> None:
        """Cancel sleep timer."""
        self.sleep_timer.cancel()
        self.sleep_overlay_active = False
        self.sleep_input = ""

    def check_sleep_timer(self) -> bool:
        """Check if sleep timer has expired.

        Returns:
            True if timer has expired and app should shut down
        """
        current_time = time.time()
        end_time = self.sleep_timer.end_time
        if end_time is not None and current_time >= end_time:
            logging.info("Sleep timer expired, shutting down")
            self.cancel_sleep_timer()
            return True

        return False

    def should_update_timer_display(self) -> bool:
        """Check if timer display should be updated.

        Returns:
            True if display should be updated (every second)
        """
        current_time = time.time()
        if self.sleep_timer.is_active():
            if current_time - self._last_timer_display >= TIMER_DISPLAY_UPDATE_INTERVAL:
                self._last_timer_display = current_time
                return True
        return False

    def get_timer_remaining(self) -> str:
        """Get formatted remaining time.
        
        Returns:
            Formatted time string (MM:SS) or empty string if timer not active
        """
        if self.sleep_timer.is_active():
            return self.sleep_timer.format_remaining()
        return ""

    def cycle_theme(self) -> str:
        """Cycle to next theme.

        Returns:
            Name of the new theme
        """
        themes = get_theme_names()
        try:
            current_index = themes.index(self._current_theme)
            next_index = (current_index + 1) % len(themes)
        except ValueError:
            next_index = 0

        self._current_theme = themes[next_index]
        self.config["theme"] = self._current_theme
        save_config(self.config)

        if self._on_theme_change:
            self._on_theme_change(self._current_theme)

        return self._current_theme

    def cycle_theme_reverse(self) -> str:
        """Cycle to previous theme (in reverse order).

        Returns:
            Name of the new theme
        """
        themes = get_theme_names()
        try:
            current_index = themes.index(self._current_theme)
            prev_index = (current_index - 1) % len(themes)
        except ValueError:
            prev_index = 0

        self._current_theme = themes[prev_index]
        self.config["theme"] = self._current_theme
        save_config(self.config)

        if self._on_theme_change:
            self._on_theme_change(self._current_theme)

        return self._current_theme

    def get_theme_info(self) -> Dict[str, Any]:
        """Get current theme information.
        
        Returns:
            Theme dictionary with colors and settings
        """
        themes = get_color_themes()
        return themes.get(self._current_theme, themes.get("default", {}))

    def get_current_theme_name(self) -> str:
        """Get current theme name."""
        return self._current_theme

    def get_channel_favorites(self, favorites_file: Optional[str] = None) -> Set[str]:
        """Load favorite channel IDs, using a small mtime-based cache."""
        path = os.path.abspath(favorites_file or self._favorites_file)
        try:
            mtime: Optional[float] = os.path.getmtime(path)
        except OSError:
            mtime = None

        if (
            self._favorites_cache is not None
            and self._favorites_cache_path == path
            and self._favorites_cache_mtime == mtime
        ):
            return set(self._favorites_cache)

        favorites = load_favorites(path)
        self._favorites_cache = favorites
        self._favorites_cache_mtime = mtime
        self._favorites_cache_path = path
        return set(favorites)

    def invalidate_favorites_cache(self) -> None:
        """Drop the favorites cache after a write."""
        self._favorites_cache = None
        self._favorites_cache_mtime = None
        self._favorites_cache_path = None

    def get_selected_channel(self) -> Optional[Channel]:
        """Get currently selected channel.
        
        Returns:
            Selected channel or None if no channels
        """
        channels = self.get_channels_to_display()
        if channels and 0 <= self.current_index < len(channels):
            return channels[self.current_index]
        return None

    def get_all_channels(self) -> List[Channel]:
        """Get all channels.
        
        Returns:
            List of all channels
        """
        return self.channels

    def stop(self) -> None:
        """Stop the application."""
        self.running = False

    def is_running(self) -> bool:
        """Check if application is running.
        
        Returns:
            True if application should continue running
        """
        return self.running and not getattr(self, '_signal_received', False)

    def set_signal_received(self) -> None:
        """Mark that a termination signal was received."""
        self._signal_received = True

    def _notify_state_change(self) -> None:
        """Notify callbacks of state change."""
        if self._on_state_change:
            self._on_state_change()

    def reload_channels(self, usage_file: str) -> None:
        """Reload and sort channels by usage.
        
        Args:
            usage_file: Path to channel usage file
        """
        usage = load_channel_usage(usage_file)
        valid_ids = {ch.id for ch in self.channels}
        usage = clean_channel_usage(usage, valid_ids)
        self.channels = sort_channels_by_usage(self.channels, usage)
