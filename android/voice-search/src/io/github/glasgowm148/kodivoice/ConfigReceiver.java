package io.github.glasgowm148.kodivoice;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/**
 * Stores Kodi Manager's port and token. Only the adb shell can send this broadcast (the manifest
 * requires the DUMP permission), e.g.
 * {@code am broadcast -n io.github.glasgowm148.kodivoice/.ConfigReceiver -a io.github.glasgowm148.kodivoice.CONFIGURE
 * --ei port 8765 --es token <token>}. The result reports whether the configuration was saved.
 */
public class ConfigReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (!"io.github.glasgowm148.kodivoice.CONFIGURE".equals(intent.getAction())) {
            return;
        }
        Integer port = intent.hasExtra("port") ? intent.getIntExtra("port", Config.DEFAULT_PORT) : null;
        if (!Config.save(context, port, intent.getStringExtra("token"))) {
            setResultCode(0);
            setResultData("save failed");
            return;
        }
        boolean ready = Config.load(context).ready();
        setResultCode(ready ? 1 : 0);
        setResultData(ready ? "saved" : "no token");
    }
}
