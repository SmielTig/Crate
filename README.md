# Crate

A music player for Windows, Mac, Linux and Android. It searches YouTube, saves songs to your device with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and plays them.

## Features
- Search and download songs, with a progress bar
- Play, pause, skip, shuffle and repeat
- Playlists: create, play, delete and search them, and rename songs
- Import a YouTube playlist and keep it in sync
- Share playlists with a code
- Recommended songs for each playlist
- Color themes, or make your own
- Listening stats shown as a bar race
- On Android: background playback, lock screen controls and screen-off downloads
- Android if you delete the app and reinstall it at a later time the music is gone. Just download it and update it normally
- ALL music is stored locally
- Most songs are .5kb-9mb depending on how long the song is

## Download

**Android:** [Download Crate.apk](https://github.com/SmielTig/Crate/releases/latest/download/Crate.apk), open it on your phone and allow the install. You need Android 7 or later on a 64-bit ARM phone.

**Windows:** install [Python 3.12](https://python.org) (tick "Add python.exe to PATH"), download this project, double-click `build.bat`, then run `dist\Crate.exe`.

**Mac:** install Python 3.12, plus Homebrew or Deno. Download `install-mac.sh` and run `bash install-mac.sh`.

**Linux (Ubuntu or Debian):** download `install-linux.sh` and run `bash install-linux.sh`. Install [Deno](https://deno.com) if asked.

## How to use it
- **Browse:** search and download. You can also paste a YouTube playlist link or a share code.
- **Library:** play, rename and add songs to playlists. Press and hold **Delete** to remove one.
- **Playlists:** open one to see its songs, sync it, share it or get recommendations.
- **Gear icon:** volume, colors and listening time.

## How it works
A small Python server runs inside the app, only on your device. The interface is a web page that talks to it. Searching, downloading and syncing need internet. Downloaded songs play offline.

| File | What it is |
| --- | --- |
| `app.py` | Server, downloads, playlists and stats |
| `static/index.html` | Interface |
| `android.py`, `android/` | Android version |
| `build.bat`, `build-mac.sh`, `build-linux.sh` | Desktop builds |
| `.github/workflows/apk.yml` | Android build and release |

## Dependencies
- **Desktop:** Python 3.12, Flask, pywebview, yt-dlp with yt-dlp-ejs, and Deno. PyInstaller builds the Windows and Mac apps. Windows also needs the WebView2 Runtime, and Linux needs GTK, WebKit and GStreamer.
- **Android (fetched by GitHub):** Java 17, Gradle 8.9, Android Gradle plugin 8.7.3, Chaquopy 16.1.0 and QuickJS-NG 0.12.0. (Honestly just download it and hope it works)

## Building your own APK
Push the project to GitHub and add your own signing key as the repository secrets `KEYSTORE_B64` and `KEYSTORE_PASS` (key alias `crate`). The **Build APK** action then publishes `Crate.apk` under **Releases**. Never commit the key.

## Where songs are saved
On desktop, in `Music/Crate` in your home folder. On Android, inside the app, so uninstalling deletes them.

## Credits
This app was coded by Claude Sonnet 5.6, an AI model made by Anthropic.
