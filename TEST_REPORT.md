# Tests

19/19 player tests passed in the Linux environment with Qt offscreen. This is a source-only candidate. The Windows installer tested by the user is separate; no Windows-native build or release compliance clearance is claimed here.

```text
test_clock (test_core.CoreTests.test_clock) ... ok
test_copy (test_core.CoreTests.test_copy) ... ok
test_history (test_core.CoreTests.test_history) ... ok
test_interval (test_core.CoreTests.test_interval) ... ok
test_reject_output (test_core.CoreTests.test_reject_output) ... ok
test_screen (test_core.CoreTests.test_screen) ... ok
test_super (test_core.CoreTests.test_super) ... ok
test_original_export (test_core.FFmpegTests.test_original_export) ... ok
test_super_export (test_core.FFmpegTests.test_super_export) ... ok
test_click_timeline (test_gui.GuiTests.test_click_timeline) ... ok
test_compact_controls (test_gui.GuiTests.test_compact_controls) ... ok
test_filled_play_pause_stop (test_gui.GuiTests.test_filled_play_pause_stop) ... ok
test_filled_transport_icons (test_gui.GuiTests.test_filled_transport_icons) ... ok
test_fullscreen_auto_hide (test_gui.GuiTests.test_fullscreen_auto_hide) ... ok
test_layout_modes (test_gui.GuiTests.test_layout_modes) ... This plugin does not support propagateSizeHints()
This plugin does not support propagateSizeHints()
ok
test_playlist (test_gui.GuiTests.test_playlist) ... ok
test_volume_engine_and_native_fallback (test_gui.GuiTests.test_volume_engine_and_native_fallback) ... ok
test_volume_keyboard_and_mute (test_gui.GuiTests.test_volume_keyboard_and_mute) ... ok
test_windows_icon_sizes (test_gui.GuiTests.test_windows_icon_sizes) ... ok

----------------------------------------------------------------------
Ran 19 tests in 1.560s

OK

```
