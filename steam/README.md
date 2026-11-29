# The Bear Must Eat on Steam

This folder has everything you need to put the desktop build on Steam.

| Path | What it is |
| --- | --- |
| `content/windows/` | Windows x64 depot. Run `TheBearMustEat.exe`. |
| `content/linux/` | Linux x64 depot. Run `TheBearMustEat.sh`. |
| `content/macos/` | macOS depot, Intel x64. It also runs on Apple Silicon through Rosetta. Run `TheBearMustEat.app`. |
| `content/macos-arm64/` | Native Apple Silicon build. It must be signed before you ship it (see macOS below). |
| `TheBearMustEat-<platform>-<version>.zip` | One zip of each content folder, for handing builds around. |
| `achievements/` | The 45 achievements: 256x256 icons, a summary CSV, and the Steamworks bulk-import CSVs. |
| `scripts/` | SteamPipe `app_build.vdf` and `depot_build_<platform>.vdf` templates. |
| `art/icon/` | The game icon. The desktop build copies it into the app. |

Git ignores `content/` and the zips. To rebuild them, run this from the repo root:

```sh
npm run desktop:install   # once: Electron, electron-builder and steamworks.js go into desktop/node_modules
npm run desktop:build     # builds the single-file game into desktop/app, then the Windows and Linux depots, then the zips
npm --prefix desktop run dist:mac   # optional: the macOS builds (unsigned when built on Linux or Windows)
npm run desktop           # runs the game in Electron
```

To regenerate the achievement icons and CSVs after you edit `src/data/achievements.js`, run
`node tools/steam-achievements.mjs` (it needs Playwright).

## 1. Set the AppID

- `desktop/main.js` has `const STEAM_APP_ID = 480;` at the top. Change it to the game's AppID.
  480 is Spacewar, Valve's public test app. With 480, achievement calls work against Spacewar's
  achievements, but our API names don't exist there, so nothing unlocks.
- `desktop/steam_appid.txt` holds the same number. It is only used when you start the exe yourself,
  outside the Steam client. The depot scripts exclude it, so it never ships.
- Once the real AppID is set, you can set `RESTART_VIA_STEAM = true` in `desktop/main.js` so that
  starting the exe directly relaunches the game through Steam.
- The game runs without Steam. If the Steam client isn't running, the AppID is wrong, or the native
  library is missing, `main.js` logs it and the game plays normally with no achievements.

Environment switches for testing:

| Variable | Effect |
| --- | --- |
| `TBME_STEAM_STUB=1` | Logs achievement calls instead of calling Steam. |
| `TBME_NO_STEAM=1` | Skips Steam entirely. |
| `TBME_WINDOWED=1` | Starts in a window instead of fullscreen. |
| `TBME_DEV=1` (or `--dev`) | Turns on DevTools (F12). |

## 2. Achievements

In Steamworks, open **Stats & Achievements > Achievements > Bulk Import/Export** and upload these
files from `achievements/`:

- `achievements-definitions.csv`: API names, Client permission, and the spoiler flag (spoiler is
  Steam's newer name for hidden).
- `achievements-localization.csv`: the English names and descriptions.
- Everything in `icons/`: `<api_name>_ACHIEVED.png` in colour and `<api_name>_UNACHIEVED.png` in
  greyscale. They are 256x256 PNG, the size Steam recommends, and Steam assigns them by file name.

`achievements.csv` is a single table of everything, for reading.

Each API name is the same as the game's own trophy id (`a_first`, `a_dex` and so on). Never rename
an id: saves keep their trophies by id. When the game unlocks a trophy (`Game.checkAchievements`
emits `achievement`), `src/game/ext/steam.js` passes it through the preload bridge
(`window.tbmeDesktop`) to `steamworks.js` in the main process. The game also re-sends every earned
trophy on load and every 30 seconds, so anything earned offline reaches Steam later.

## 3. Upload with SteamCMD

1. In Steamworks, create one depot for each platform: Windows 64-bit, Linux 64-bit and macOS.
   Then put the real IDs into `scripts/app_build.vdf` (`AppID` and the three depot IDs) and into
   each `scripts/depot_build_*.vdf` (`DepotID`). The IDs in the templates are placeholders
   (1000000 and up).
2. Install SteamCMD: https://developer.valvesoftware.com/wiki/SteamCMD
3. Upload:

   ```sh
   steamcmd +login <builder_account> +run_app_build "$(pwd)/steam/scripts/app_build.vdf" +quit
   ```

   Set `"Preview" "1"` first for a dry run. SteamCMD writes its logs to `steam/output/`.
4. In **Steamworks > SteamPipe > Builds**, set the new build live on a branch: `beta` first,
   then `default`.

## 4. Launch options

In Steamworks, go to **Installation > General Installation > Launch Options** and add one per OS:

| OS | Executable | Arguments | Notes |
| --- | --- | --- | --- |
| Windows | `TheBearMustEat.exe` | none | OS: Windows, CPU: 64-bit |
| Linux + SteamOS | `TheBearMustEat.sh` | none | The script runs the game with `--no-sandbox`. Chromium's setuid sandbox can't work from a depot or inside the Steam Linux Runtime. |
| macOS | `TheBearMustEat.app` | none | |

You can add an optional second launch option, "Windowed": the same executable with
`--windowed`.

On Linux, run it in the Steam Linux Runtime: in Steamworks, set **Installation > Linux > Steam Play
/ Runtime** to "Steam Linux Runtime 3.0 (sniper)". Also, under **Cloud**, turn on Steam Cloud for the
save folder if you want cloud saves (see the next section).

## 5. Desktop behaviour

- The window is 1280x720 at minimum and has no menu bar. On the first run it starts fullscreen.
- F11 or Alt+Enter toggles fullscreen, and so does the game's own Settings toggle. The choice is
  saved in `window.json` in the user data folder.
- Only one copy of the game can run at a time. Launching it again focuses the open window.
- The title screen has a QUIT plank, but only in the desktop build.
- There is no page zoom and no pinch zoom, so the game controls its own pixel scaling.
  Reload (Ctrl+R / F5) is blocked outside dev mode.
- Saves live in the game's `localStorage`, under the app's user data folder. They persist across
  restarts; this was tested on the Linux build.
  - Windows: `%APPDATA%\The Bear Must Eat\Local Storage\`
  - Linux: `~/.config/The Bear Must Eat/Local Storage/`
  - macOS: `~/Library/Application Support/The Bear Must Eat/Local Storage/`

  For Steam Auto-Cloud, add a root such as `WinAppDataRoaming` with the path
  `The Bear Must Eat/Local Storage` and the pattern `*`, plus the matching Linux and macOS roots.

## 6. macOS signing

These builds were made on Linux, so they are not signed.

- **Intel x64 (`content/macos`):** runs as is from Steam. Steam doesn't quarantine its downloads,
  and Apple Silicon Macs run it through Rosetta.
- **Apple Silicon (`content/macos-arm64`):** won't start until it is signed, because arm64 code must
  carry at least an ad-hoc signature. On a Mac, run:

  ```sh
  codesign --force --deep -s - "TheBearMustEat.app"   # ad-hoc
  # or, for a proper release: sign with a Developer ID, enable the hardened runtime, then notarize
  ```

  Once it's signed, you can upload it as the macOS depot instead of the x64 build.
