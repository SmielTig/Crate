package local.crate;

import android.app.*;
import android.content.Intent;
import android.media.MediaMetadata;
import android.media.session.*;
import android.os.*;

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

    private String title = "Crate";
    private boolean playing;

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        String action = intent == null ? null : intent.getAction();
        if ("Previous".equals(action)) MainActivity.js("$('prev').click()");
        else if ("Next".equals(action)) MainActivity.js("step(1)");
        else if ("Play".equals(action) || "Pause".equals(action)) MainActivity.js("$('play').click()");
        else if (intent != null) {
            title = intent.getStringExtra("title");
            playing = intent.getBooleanExtra("playing", false);
        }
        if (playing) lock.acquire(); else if (lock.isHeld()) lock.release();

        session.setMetadata(new MediaMetadata.Builder()
            .putString(MediaMetadata.METADATA_KEY_TITLE, title).build());
        session.setPlaybackState(new PlaybackState.Builder()
            .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS)
            .setState(playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED,
                PlaybackState.PLAYBACK_POSITION_UNKNOWN, 1f).build());

        Notification.Builder n = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, "player") : new Notification.Builder(this);
        n.setOnlyAlertOnce(true).setSmallIcon(android.R.drawable.ic_media_play)
            .setContentTitle(title)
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
        startForeground(1, n.build());
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        if (lock.isHeld()) lock.release();
        session.release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }
}
