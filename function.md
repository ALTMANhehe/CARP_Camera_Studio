# CARP Functions Reference

What CARP can do (user-facing functions) and the Python functions behind them.
For the file/ownership map, see [STRUCTURE.md](STRUCTURE.md).

---

## 1. User-facing functions (what the app does)

### Main window, preview & capture
| Function | What it does |
| --- | --- |
| **Start / Stop** | Opens the camera, starts the processing worker, and writes the output to the virtual camera. Stop closes the camera and releases effects. |
| **Preview** | Live scaled webcam feed with splash video (`ui/Preview1.mp4`) before start, draggable/resizable Add PNG overlays, and draggable Text Overlay. |
| **Flip preview** (`Ctrl+F`) | Mirrors the preview only (virtual camera output is unaffected). |
| **Screenshot** (`Ctrl+S`) | Saves the current processed frame to `screenshots/`. |
| **Refresh cameras** (`Ctrl+R`) | Re-scans available camera devices. |
| **Panic stop** (`Esc`) | Immediately stops the camera and releases all effects. |
| **Corner logo** | Small `assets/carp-white.png` mark floating over the bottom-right corner; click-through and follows window resizes. |

### Effects (Quick Toggles / Effects tab)
| Effect (`name`) | What it does |
| --- | --- |
| **Add PNG** (`add_png`) | Stack multiple PNGs on the preview; drag to move, corner handles to resize (10%–300%), per-PNG fade, anchor (auto/bottom/middle/off), and offset. |
| **Text Overlay** (`text_overlay`) | Draggable topmost text with font, size, color, bold/italic/shadow, alignment, and position. |
| **Disappear** (`disappear`) | Hides you from the feed using a captured background; has its own fade duration. |
| **ASCII** (`ascii`) | Full-frame brightness-based ASCII character rendering. |
| **Face Pixelate** (`face_pixelate`) | Detects faces and pixelates each face region. |
| **Face Overlay** (`face_overlay`) | Places an uploaded image on detected faces with fade in/out. |
| **Full Overlay** (`full_overlay`) | Fades an uploaded image over the whole frame. |
| **Glitch** (`glitch`) | Short burst of RGB split, horizontal tearing, and block displacement. |
| **Goku Teleport** (`goku_teleport`) | Burst of speed lines/streaks around the person. |
| **Watchdog (WIP)** (`watchdog-Ayelinn(WIP)`) | Experimental ring/glitch effect. |

### Hand Gestures tab
| Function | What it does |
| --- | --- |
| **Hand controls → Enable** | Master switch for gesture-triggered effects. |
| **Gesture bindings** | Assign an effect, a `+` "add another action to this gesture" multi-action menu, and trigger mode (**Hold** or **Toggle**) to each of the 7 gestures: two-finger seal, open palm, closed fist, pointing index, two hands at chest, joined palms, fingers on forehead. |
| **List / Grid view** | Switch between table rows and card grid; the grid scrolls vertically when the panel is short. |
| **Save Bindings / Reset to Defaults** | Persist or restore `config/gestures.json`. |
| **Air Draw tab** | Independent switch for drawing in the air: **Draw** (pinch thumb+index), **Erase** (closed fist), or **Auto** (both); stroke color, shared thickness/eraser size, and **Clear Drawing**. |

### Overlays, uploads & sound
| Function | What it does |
| --- | --- |
| **Uploaded** | Import images into the app and use them in overlays. |
| **Face / Full / Custom Overlay tabs** | Pick overlay images and preview them in a fixed box. |
| **Text Overlay tab** | Edit text, font, size, color (color picker), style, alignment, and position. |
| **Sounds / Assign** | Add sound files, play them from the soundboard, and bind a sound to an effect. |

### Settings, presets, themes & API
| Function | What it does |
| --- | --- |
| **Theme: Default / Rounded Edges** | `Default` is the sharp, dashed-border lo-fi look; `Rounded Edges` is the original rounded UI. |
| **Colors (5 slots)** | Background, Panel/Surface, Text, Accent/Selection, Border — shared overrides on top of the active theme, with **Reset to theme colors**. Each theme has its own default colors. |
| **Camera / Output** | Resolution, FPS, virtual camera device, preview vs greenscreen selector, chroma key similarity/color, and fade seconds. |
| **Presets** | Save, load, delete, import, and export complete app state. |
| **Extensions / Debug** | Import and reload Python extension scripts; view logs and API activity. |
| **Local HTTP API / Viewer** | `http://127.0.0.1:8765` — live MJPEG stream and simple control API (also usable as an OBS Browser Source at `/viewer`). |

---

## 2. Python functions (code-level reference)

### Entry & pipeline
| Function / class | What it does |
| --- | --- |
| `app/main.py:main()` | Creates the `QApplication`, starts `CarpQt`, and launches the Qt event loop. |
| `app/config.py` | Paths (`HERE`, model files, effects dir), `TRIGGER_MODES`, and hold/release timing constants. |
| `pipeline/worker.py:CarpWorker.run()` | Capture loop: reads camera frames, runs MediaPipe hands/segmentation/face detection, applies enabled effects, and writes to the virtual camera. |
| `pipeline/worker.py:CarpWorker._process_frame(frame, t0)` | Processes one frame: effects, air draw, PNG/text handles, and preview/status state. |
| `pipeline/worker.py:CarpWorker._person_mask(seg_result, frame_shape=None)` | Converts segmentation output to a person alpha mask. |
| `pipeline/worker.py:CarpWorker._try_open_vcam(st, width, height, fps)` | Opens the platform virtual camera device. |
| `pipeline/platform.py` | Camera/vcam device discovery and OS-specific quirks (Linux `v4l2loopback`, Windows OBS Virtual Camera). |

### Effects engine
| Function / class | What it does |
| --- | --- |
| `engine/loader.py:EffectLoader` | Discovers and instantiates every `Effect` subclass in `engine/effects/`, keyed by `name`. |
| `engine/effects/base.py:Effect.apply(frame, background, person_mask, active, dt, raw_frame=None)` | Base interface every effect implements; returns the modified frame. |
| `engine/effects/base.py:mask_alpha(mask)`, `person_bounds(alpha)`, `feet_in_frame(alpha, prev=None)` | Mask helpers: alpha extraction, bounding box, and foot-position detection. |
| `engine/effects/text_overlay.py:discover_fonts(force=False)`, `available_fonts()`, `_load_font(family, size_px, bold, italic)` | Finds system fonts and loads the requested PIL font. |
| `engine/effects/transform_png.py:AddPngEffect.add_png(path, img=None)`, `remove_png(item_id)`, `get_png(item_id)`, `clear_pngs()` | Manage the stack of PNG overlays, their placement, fade, and settings sync. |
| `engine/effects/disappear.py:DisappearEffect.set_fade_seconds(seconds)` | Sets the fade duration for the Disappear effect. |
| `engine/effects/glitch_effect.py:_burst_strength(elapsed)`, `_shift`, `_chroma_split`, `_tear_band` | Primitives used to render a glitch burst. |
| `engine/effects/goku_teleport.py:_burst_strength(elapsed)` | Envelope for the speed-line burst. |
| `engine/effects/watchdog_ayelinn.py:_render_rings`, `_apply_glitch` | Ring and glitch rendering for the WIP effect. |

### Gestures & air draw
| Function / class | What it does |
| --- | --- |
| `engine/gestures.py:classify_gesture(hand)` | Classifies a MediaPipe hand into one of the gesture names. |
| `engine/gestures.py:fingers_on_forehead(hands, faces, width, height)` | Detects the fingers-on-forehead gesture. |
| `engine/gestures.py:hands_touch_at_chest(hands, width, height, person_mask)` | Detects both hands touching at chest level. |
| `engine/gestures.py:joined_palms(hands, width, height)` | Detects joined palms. |
| `engine/gestures.py:_joint_angle_degrees(a, b, c)`, `_finger_extended(points, base)` | Geometry helpers for finger/angle checks. |
| `engine/gestures.py:load_bindings(path=GESTURES_FILE)`, `save_bindings(data, path=GESTURES_FILE)` | Load/save gesture → effect bindings. |
| `engine/gestures.py:_Gate` | Hold/toggle debounce gate for firing effects. |
| `engine/air_draw.py:update(state, hands, frame_shape)` | Updates air-draw strokes from pinch/erase hand positions. |
| `engine/air_draw.py:erase_at(state, point, radius)` | Erases strokes near a point. |
| `engine/air_draw.py:render(frame, state)` | Draws the current strokes and cursor onto a frame. |

### UI, themes & settings
| Function / class | What it does |
| --- | --- |
| `ui/window.py:CarpQt` | Main window; owns shared `state`, effects, splitters, shortcuts, drag/drop, and the UI composition. |
| `ui/window.py:CarpQt._og_build_ui()` | Builds the 3/4 preview + bottom tabs + right sidebar layout. |
| `ui/window.py:CarpQt._og_add_tab(widget, label, tabs=None)` | Wraps a tab in a vertical `QScrollArea` and adds it to the tab widget. |
| `ui/window.py:CarpQt._start()`, `_stop(*_, immediate=False)`, `_panic_stop()` | Start/stop capture and worker lifecycle. |
| `ui/window.py:CarpQt._toggle_effect(effect_name)`, `_release_all_effects()` | Toggle one effect or clear all active effects. |
| `ui/window.py:CarpQt._save_screenshot()`, `_save_settings()`, `_save_window_geometry()` | Screenshot capture and local persistence. |
| `ui/window.py:CarpQt.eventFilter(obj, event)` | Preview drag/resize for PNGs and text overlay, plus button tooltips. |
| `ui/window.py:_CornerLogo` | Transparent, click-through logo pinned to the bottom-right corner. |
| `ui/splash.py:SplashPreviewMixin` | Splash video playback, fade transition, and preview compositing. |
| `ui/themes.py:theme_qss(name, color_overrides=None)` | Builds the full QSS for `Default` or `Rounded Edges` with shared color overrides. |
| `ui/themes.py:_default_qss(c)`, `_rounded_edges_qss(c)`, `_panel_qss(c, rounded)`, `_extras_qss(c, rounded)` | Theme style generators. |
| `ui/themes.py:_palette(colors)`, `_mix_hex(a, b, t)`, `_contrast_text(color)`, `_normalize_hex_color(value, fallback)` | Color derivation helpers (hover, muted, borders, readable text). |
| `ui/settings_store.py:_load_settings()` | Loads `settings.json`, applies defaults, and migrates legacy theme names. |
| `ui/settings_store.py:_chromakey(frame_bgr, key_rgb, similarity)` | Preview-only greenscreen keying to a checkerboard. |
| `ui/tabs/settings.py:SettingsTabMixin._apply_theme(name)`, `_pick_theme_color(key)`, `_reset_theme_colors()` | Apply theme + font, set shared color override, and reset colors. |
| `ui/tabs/settings.py:SettingsTabMixin._build_presets_tab()`, `_save_preset()`, `_load_preset()`, `_import_presets()`, `_export_presets()` | Preset management. |
| `ui/tabs/gestures.py:GesturesTabMixin._og_build_gestures_tab()`, `_rebuild_gesture_rows()`, `_rebuild_gesture_cards()`, `_arrange_gesture_cards(width)` | Gesture UI, bindings list/grid, and responsive card layout. |
| `ui/tabs/gestures.py:GesturesTabMixin._save_bindings()`, `_reset_bindings()`, `_set_binding(gesture, effect=None, mode=None)` | Binding persistence and updates. |
| `ui/tabs/overlays.py:OverlaysTabMixin` | Uploaded images, face/full/custom overlay pickers, Add PNG list UI, and text overlay controls. |
| `ui/tabs/sounds.py:SoundsTabMixin` | Soundboard loading/playback and effect-to-sound assignment. |
| `ui/tabs/debug.py:DebugTabMixin` | Extension scripts and log/API viewer. |
| `ui/common.py:_widget_alive(widget)`, `_tint_pixmap(pix, color_hex, size=20)`, `SegSwitch` | Widget safety, icon tinting, and segmented switch helper. |
| `ui/multi_action.py:ActionSplit`, `GestureForcedEffects` | Effect combo + `+` multi-action menu, and gesture-forced effect overrides. |
| `ui/sound_player.py:_play_sound_file(path)`, `_stop_all_sounds()`, `_prune_sound_procs()` | Non-blocking sound playback and cleanup. |

### Local HTTP API (`ui/api_server.py:start_http_api_server(qt)`)
| Endpoint | What it does |
| --- | --- |
| `GET /` | Returns `CARP API OK`. |
| `GET /viewer` | Simple HTML viewer (OBS Browser Source). |
| `GET /video.mjpg` (aliases `/video.mjp`, `/video`, `/mjpg`) | Live MJPEG frame stream. |
| `GET /api/status` | JSON status: running, camera, vcam device, active/all effects, sounds. |
| `POST /api/effect` | JSON `{"name": ..., "action": "on"|"off"|"toggle"}` to control an effect. |
| `POST /api/sound` | JSON `{"name": ...}` to play a soundboard sound. |
