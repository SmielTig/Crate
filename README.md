# Crate

A simple music player for Windows, Mac, Linux and Android. It searches YouTube, saves songs to your device with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and plays them.

## What it does
- Search for songs and download them
- Play, with shuffle, repeat and volume controls
- Make your own playlists
- Import a YouTube playlist and keep it in sync
- Share a playlist with a code
- Suggest songs for a playlist
- Keep playing in the background on Android, with lock screen controls

## How it works
A small Python server runs inside the app, only on your device. The screen you see is a web page talking to that server. The server asks yt-dlp to search and download, and keeps track of your library and playlists.

You need internet to search, download and sync. Downloaded songs play offline.

| File | What it is |
| --- | --- |
| `app.py` | Server, downloads and playlists |
| `static/index.html` | The interface |
| `android.py`, `android/` | Android version |
| `build.bat` | Builds the Windows app |
| `.github/workflows/apk.yml` | Builds the Android APK |

## Download for Android
[Download Crate.apk](https://github.com/SmielTig/Crate/releases/latest/download/Crate.apk), open it on your phone and allow the install.

## Dependencies
### Windows
Install yourself:
- [Python 3.12](https://python.org)
- Microsoft Edge WebView2 Runtime (already on most Windows 10 and 11 PCs)

Installed by `build.bat`:
- Flask, pywebview, PyInstaller and `yt-dlp[default]` (includes yt-dlp-ejs), listed in `requirements.txt`
- [Deno](https://deno.com), through winget, which yt-dlp needs for YouTube. If you copy `Crate.exe` to another PC, install Deno there too.

### Android
Nothing to install on your PC. The GitHub workflow fetches:
- Python 3.12, Java 17, Gradle 8.9, Android Gradle plugin 8.7.3 and the Android NDK
- Chaquopy 16.1.0, Flask, yt-dlp and yt-dlp-ejs
- QuickJS-NG 0.11.0, the JavaScript engine yt-dlp uses on Android

The phone needs Android 7 or later and a 64-bit ARM processor.

## Build for Windows
1. Install Python 3.12 and tick "Add python.exe to PATH".
2. Double-click `build.bat`.
3. Run `dist\Crate.exe`.

## Build for Mac
1. Install Python 3.12, plus Homebrew or Deno.
2. In Terminal, go to this folder and run `bash build-mac.sh`.
3. Drag `dist/Crate.app` into Applications.

The script installs Flask, yt-dlp, pywebview, PyInstaller and Pillow, and Deno through Homebrew if it is missing.

## Install on Linux (Ubuntu or Debian)
1. In a terminal, go to this folder and run `bash build-linux.sh`.
2. Install [Deno](https://deno.com) if the script asks.
3. Open **Crate** from your app menu. Keep this folder where it is.

The script installs Python, GTK, WebKit and GStreamer packages with apt, and the Python packages in `requirements.txt`.

## Build for Android
1. Push this folder to GitHub and add the `KEYSTORE_B64` and `KEYSTORE_PASS` repository secrets (your own signing key).
2. Open **Actions** and wait for **Build APK** to finish.
3. Download **Crate-apk**, unzip it and install `app-debug.apk`.

## Using it
- **Browse:** search, then press Download. You can also paste a YouTube playlist link or share code here.
- **Library:** play songs or add them to a playlist.
- **Playlists:** create, play, sync, share and get recommendations.

## Where songs are saved
On Windows, Mac and Linux, in `Music/Crate` in your home folder. On Android, inside the app, so uninstalling deletes them.

Only download music you have the right to save.

## Credits
This app was coded by Claude Sonnet 5.6, an AI model made by Anthropic.
