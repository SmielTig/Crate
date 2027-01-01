package local.crate;

import android.app.*;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.MediaMetadata;
import android.media.session.*;
import android.os.*;
import java.io.*;
import java.net.*;

public class PlayerService extends Service {
    private MediaSession session;
    private PowerManager.WakeLock lock;

    @Override
    public void onCreate() {
        super.onCreate();
        lock = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "crate:play");
        lock.setReferenceCounted(false);
        session = new MediaSession(this, "Crate");
        session.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { MainActivity.js("audio.play()"); }
            @Override public void onPause() { MainActivity.js("audio.pause()"); }
            @Override public void onSkipToNext() { MainActivity.js("step(1)"); }
            @Override public void onSkipToPrevious() { MainActivity.js("$('prev').click()"); }
        });
        session.setActive(true);
        if (Build.VERSION.SDK_INT >= 26) {
            // Default importance so lock screens don't hide it as "silent", but with no sound
            NotificationChannel channel = new NotificationChannel("player", "Playback",
                NotificationManager.IMPORTANCE_DEFAULT);
            channel.setSound(null, null);
            channel.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            getSystemService(NotificationManager.class).createNotificationChannel(channel);
        }
    }

    private Notification.Action button(int icon, String name) {
        PendingIntent tap = PendingIntent.getService(this, name.hashCode(),
            new Intent(this, PlayerService.class).setAction(name), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Action.Builder(icon, name, tap).build();
    }

    private String title = "Crate", artist = "", songId = "";
    private Bitmap cover;
    private boolean closed;
    private boolean playing;

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        String action = intent == null ? null : intent.getAction();
        if ("Previous".equals(action)) MainActivity.js("$('prev').click()");
        else if ("Next".equals(action)) MainActivity.js("step(1)");
        else if ("Play".equals(action) || "Pause".equals(action)) MainActivity.js("$('play').click()");
        else if (intent != null) {
            title = intent.getStringExtra("title");
            artist = intent.getStringExtra("artist");
            playing = intent.getBooleanExtra("playing", false);
            String next = intent.getStringExtra("id");
            if (next != null && (!next.equals(songId) || cover == null)) {
                songId = next;
                cover = null;
                fetchCover(next);
            }
        }
        if (playing) lock.acquire(); else if (lock.isHeld()) lock.release();

        startForeground(1, build());
        return START_NOT_STICKY;
    }

    // Loads the song's cover away from the main thread and keeps a copy for offline use
    private void fetchCover(String id) {
        if (!id.matches("[\\w-]{11}")) return;
        new Thread(() -> {
            File saved = new File(getFilesDir(), "cover-" + id + ".jpg");
            Bitmap image = BitmapFactory.decodeFile(saved.getPath());
            if (image == null) {
                try {
                    URLConnection c = new URL("http://127.0.0.1:" + MainActivity.port + "/cover/" + id).openConnection();
                    c.setConnectTimeout(10000);
                    c.setReadTimeout(10000);
                    try (InputStream in = c.getInputStream()) { image = BitmapFactory.decodeStream(in); }
                    if (image == null) return;
                    // Thumbnails are wide, so keep the square middle
                    int side = Math.min(image.getWidth(), image.getHeight());
                    image = Bitmap.createBitmap(image, (image.getWidth() - side) / 2,
                        (image.getHeight() - side) / 2, side, side);
                    try (OutputStream out = new FileOutputStream(saved)) {
                        image.compress(Bitmap.CompressFormat.JPEG, 90, out);
                    }
                } catch (IOException e) {
                    android.util.Log.w("Crate", "Could not load the cover", e);
                }
            }
            Bitmap ready = image;
            if (ready != null) new Handler(Looper.getMainLooper()).post(() -> {
                if (closed || !id.equals(songId)) return;  // the song changed meanwhile
                cover = ready;
                getSystemService(NotificationManager.class).notify(1, build());
            });
        }).start();
    }

    private Notification build() {
        MediaMetadata.Builder about = new MediaMetadata.Builder()
            .putString(MediaMetadata.METADATA_KEY_TITLE, title)
            .putString(MediaMetadata.METADATA_KEY_ARTIST, artist);
        if (cover != null) about.putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, cover);
        session.setMetadata(about.build());
        session.setPlaybackState(new PlaybackState.Builder()
            .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS)
            .setState(playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED,
                PlaybackState.PLAYBACK_POSITION_UNKNOWN, 1f).build());

        Notification.Builder n = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, "player") : new Notification.Builder(this);
        n.setOnlyAlertOnce(true).setSmallIcon(R.drawable.ic_note)
            .setContentTitle(title)
            .setContentText(artist)
            .setLargeIcon(cover)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setContentIntent(PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
                PendingIntent.FLAG_IMMUTABLE))
            .addAction(button(android.R.drawable.ic_media_previous, "Previous"))
            .addAction(button(playing ? android.R.drawable.ic_media_pause : android.R.drawable.ic_media_play,
                playing ? "Pause" : "Play"))
            .addAction(button(android.R.drawable.ic_media_next, "Next"))
            .setStyle(new Notification.MediaStyle().setMediaSession(session.getSessionToken())
                .setShowActionsInCompactView(0, 1, 2));
        return n.build();
    }

    @Override
    public void onDestroy() {
        closed = true;
        if (lock.isHeld()) lock.release();
        session.release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }
}
