package net.prototux.aare;

import android.content.Context;

public final class Settings {
    public Settings(Context context) {
    }

    public final String getDashboardStyle() {
        return "vip_garage";
    }

    public final String getVipCarModel() {
        return "";
    }

    public final String getVipCarPaint() {
        return "original";
    }

    public final boolean getVietmapBubble() {
        return false;
    }

    public final boolean getVerboseProtocolLog() {
        return false;
    }
}
