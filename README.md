# Crate

A music player for Windows, Mac, Linux and Android. It searches YouTube, saves songs to your device with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and plays them.

## Features

### Finding and downloading
Search YouTube by song or artist and download the audio, preferably as M4A, so no conversion is needed. A progress bar shows each download.

### Playback
Play, pause, skip and seek. **Shuffle** mixes the current queue. **Repeat** cycles through off, all and one. With repeat off, playback stops after the last song. With repeat all and shuffle on, the order is remixed each time round.

### Library and playlists
Every downloaded song is in your Library. You can filter it by title or artist, rename songs and add them to playlists. Removing a song from a playlist keeps the file. Holding **Delete** in a song's ⋮ menu in the Library removes it from your device.

Playlists show as a grid of covers. Tap the song name in the player to open **Now playing**, with large art and the songs up next. Drag a song's handle to reorder them, or choose **Play next** from a song's ⋮ menu. Its **Lyrics** tab gets lyrics from [LRCLIB](https://lrclib.net) and lights up each line as it is sung; tap a line to jump there. Lyrics found once are saved for offline use.

### YouTube playlist sync
Paste a public or unlisted playlist link to import it. Crate checks it at startup, every 30 minutes while running, and when you press **Sync now**. New videos are downloaded and removed ones leave the playlist. A file is deleted only if syncing downloaded it and no other playlist uses it.

### Sharing
A share code holds the playlist name and YouTube video IDs, not the audio. The person who pastes it downloads the songs themselves. It is a one-time copy and does not update.

### Recommendations
Crate picks up to three songs from a playlist, reads YouTube's mix for each and suggests up to 15 songs that are not already in it.

### Settings and stats
The gear icon holds the volume, preset themes, a slider for your own color and your listening time. The bar race shows your top eight creators or songs, building up day by day.

### Recap
**Your recap** in settings shows time listened, top songs and top artists for a week, month or year, ranked by listening time.

### Android extras
Music keeps playing with the screen locked, with previous, play/pause and next controls. Downloads hold the phone awake until they finish. Swiping Crate away from recent apps stops both, and some phones need battery restrictions turned off.

## Download

**Android:** [Download Crate.apk](https://github.com/SmielTig/Crate/releases/latest/download/Crate.apk), open it on your phone and allow the install. You need Android 7 or later on a 64-bit ARM phone.

**Windows:** install [Python 3.12](https://python.org) (tick "Add python.exe to PATH"), download this project, double-click `build.bat`, then run `dist\Crate.exe`.

**Mac:** install Python 3.12, plus Homebrew or Deno. Download `install-mac.sh` and run `bash install-mac.sh`.

**Linux (Ubuntu or Debian):** download `install-linux.sh` and run `bash install-linux.sh`. Install [Deno](https://deno.com) if asked.

## How to use it
- **Browse:** search and download. You can also paste a YouTube playlist link or a share code.
- **Library:** play, rename and add songs to playlists. Tap a song to play it; its ⋮ menu has rename, add and delete (press and hold).
- **Playlists:** open one to see its songs, sync it, share it or get recommendations.
- **Gear icon:** volume, colors and listening time.

## How it works
The interface (`static/index.html`) runs in a window or Android WebView and talks to a Flask server on `127.0.0.1`, so other devices cannot reach it. The server:

1. Asks yt-dlp to search, read playlists or download audio. YouTube needs a JavaScript engine for this: Deno on desktop and QuickJS-NG on Android.
2. Saves song details, playlists, theme and listening time in `library.json`.
3. Streams the saved files back to the player.

On Android, Chaquopy runs the Python code, and two Java services handle background playback and downloads. Desktop builds use pywebview for the window.

Searching, downloading, syncing and recommendations need internet. Downloaded songs play offline, with their covers and any lyrics found. Crate saves those at download time and fills in missing ones when you are online. The font is built in (see `OFL.txt`).

| File | What it is |
| --- | --- |
| `app.py` | Server, downloads, playlists and stats |
| `static/index.html` | Interface |
| `android.py`, `android/` | Android version |
| `build.bat`, `build-mac.sh`, `build-linux.sh` | Desktop builds |
| `.github/workflows/apk.yml` | Android build and release |

## Dependencies
- **Desktop:** Python 3.12, Flask, pywebview, yt-dlp with yt-dlp-ejs, and Deno. PyInstaller builds the Windows and Mac apps. Windows also needs the WebView2 Runtime, and Linux needs GTK, WebKit and GStreamer.
- **Android (fetched by GitHub):** Java 17, Gradle 8.9, Android Gradle plugin 8.7.3, Chaquopy 16.1.0 and QuickJS-NG 0.12.0.

## Building your own APK
Push the project to GitHub and add your own signing key as the repository secrets `KEYSTORE_B64` and `KEYSTORE_PASS` (key alias `crate`). The **Build APK** action then publishes `Crate.apk` under **Releases**. Never commit the key.

## Where songs are saved
On desktop, in `Music/Crate` in your home folder. On Android, inside the app, so uninstalling deletes them.

Only download music you have the right to save.

## Credits
This app was coded by Claude Sonnet 5.6, an AI model made by Anthropic.

## License
Copyright © 2026 SmielTig

Crate is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License, version 3 or (at your option) any later version. It comes with no warranty. See [LICENSE](LICENSE) for the full text.

The built-in Bricolage Grotesque font is under the SIL Open Font License ([OFL.txt](OFL.txt)). Other libraries keep their own licenses. This license does not cover music, cover art or lyrics you download with Crate.
