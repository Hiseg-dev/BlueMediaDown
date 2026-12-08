# DESIGN.md — BlueMediaDowns (Android / Material Design 3)

## 1. Product & Aesthetic Direction
- **App Name:** BlueMediaDowns
- **Platform:** Android Mobile (Portrait, 360dp–412dp reference width)
- **Theme:** Dark Mode technical utility with high-contrast telemetry and clear action hierarchy.
- **Mood:** Crisp, reliable, engineering-focused media tool (inspired by modern dark media managers and CLI-to-GUI wrappers).

## 2. Color Palette
- **Background (Canvas):** `#0F172A` (Deep Slate/Charcoal)
- **Surface / Cards:** `#1E293B` (Elevated Slate)
- **Surface Variant / Input Fields / Chips:** `#334155`
- **Primary Accent (CTAs, Active Tabs, Progress):** `#3B82F6` (Electric Blue)
- **Primary Container / Soft Highlight:** `#1D4ED8` / `#1E3A8A`
- **Secondary / Success (Completed, Verified):** `#10B981`
- **Warning (Batch Conversion, Queued):** `#F59E0B`
- **Error / Cancel:** `#EF4444`
- **Text Primary:** `#F8FAFC`
- **Text Secondary / Metadata:** `#94A3B8`
- **Border / Divider:** `#334155` (1dp subtle hairline)

## 3. Typography & Hierarchy
- **Font Family:** Sans-serif system stack (`Inter`, `Roboto`, or Material 3 default).
- **Monospace:** Used strictly for technical specs, file sizes, bitrates, FPS, speeds, and CLI flags (`JetBrains Mono` / `Roboto Mono`).
- **Scale:**
  - App Title / Header: `20sp` SemiBold
  - Card Title / Media Title: `15sp–16sp` Medium (max 2 lines ellipsis)
  - Spec Badges / Metadata: `12sp` Medium (monospace for numbers/units like `1080p`, `60fps`, `320kbps`, `2.4 MB/s`)
  - Primary Button Label: `14sp` SemiBold

## 4. Layout & Spacing Rules
- **Screen Padding:** `16dp` horizontal margin.
- **Card Corner Radius:** `12dp`–`16dp` for media cards and grouped settings cards; `8dp` for chips/badges and input fields.
- **Spacing Between Cards:** `12dp`.
- **Touch Targets:** Minimum `48dp` height for buttons, toggles, and list actions.
- **Bottom Navigation:** 3 destinations (`Home`, `Queue`, `Settings`) with active indicator pill in Electric Blue (`#3B82F6`).

## 5. Key UI Components & States
- **URL Bar:** Rounded input field with leading link icon, trailing `Paste` chip, and high-visibility `Fetch` button.
- **Media Preview Card:** 16:9 thumbnail with duration pill overlay, title, source/playlist badge, format tabs (`Video`, `Audio`), and compact selector rows for Resolution, FPS, and Bitrate.
- **Queue / Batch Card:** Thumbnail, title, compact spec pills (`MP4`, `60fps`, `320kbps`), status label (`Downloading`, `Converting (FFmpeg)`, `Done`), linear progress bar, and action icons (Pause/Resume/Retry/Remove).
- **Batch Action Bar:** Appears when items are selected or in Batch Convert mode, offering `Select All`, target format/codec picker, and `Start Batch`.
- **Trim / Section Clipping Card (Collapsible):**
  - Toggle switch: `Trim Video / Audio` (Off by default; expands controls when enabled).
  - Dual-thumb range slider over a subtle timeline bar with total duration markers (`00:00` to `10:00`).
  - Two compact monospace time input boxes: `Start` (`03:00`) and `End` (`05:00`), plus a calculated duration pill (`Clip: 02:00` in Electric Blue `#3B82F6
`).