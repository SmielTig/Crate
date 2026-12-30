package local.crate;

import android.app.*;
import android.content.Intent;
import android.net.wifi.WifiManager;
import android.os.*;

// Keeps the processor and Wi-Fi awake while songs download
public class DownloadService extends Service {
    private PowerManager.WakeLock cpu;
    private WifiManager.WifiLock wifi;

    @Override
    public void onCreate() {
        super.onCreate();
        cpu = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "crate:download");
        cpu.setReferenceCounted(false);
        wifi = ((WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE))
            .createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "crate:download");
        wifi.setReferenceCounted(false);
        if (Build.VERSION.SDK_INT >= 26) getSystemService(NotificationManager.class).createNotificationChannel(
            new NotificationChannel("download", "Downloads", NotificationManager.IMPORTANCE_LOW));
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        Notification.Builder n = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, "download") : new Notification.Builder(this);
        startForeground(2, n.setSmallIcon(android.R.drawable.stat_sys_download)
            .setContentTitle("Crate is downloading").build());
        if (intent != null && intent.getBooleanExtra("busy", false)) {
            cpu.acquire();
            wifi.acquire();
        } else {
            stopForeground(true);
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        if (cpu.isHeld()) cpu.release();
        if (wifi.isHeld()) wifi.release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }
}
