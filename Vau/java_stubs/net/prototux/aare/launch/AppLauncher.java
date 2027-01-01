package net.prototux.aare.launch;

import android.content.Context;
import android.view.Surface;

/**
 * Compile-time stub matching runtime net.prototux.aare.launch.AppLauncher in classes4.dex.
 */
public final class AppLauncher {
    public static final Companion Companion = new Companion();

    public AppLauncher(Context context) {
        throw new RuntimeException("stub");
    }

    public final boolean connect() {
        throw new RuntimeException("stub");
    }

    public final int start(Surface surface, int width, int height, int dpi, String pkg, boolean keepAwake, int slot) {
        throw new RuntimeException("stub");
    }

    public final void resize(Surface surface, int width, int height, int dpi, int slot) {
        throw new RuntimeException("stub");
    }

    public final void touch(long downTime, long eventTime, int action, float x, float y, int metaState, int slot) {
        throw new RuntimeException("stub");
    }

    public final void stopSlot(int slot) {
        throw new RuntimeException("stub");
    }

    public final void detach(int slot) {
        throw new RuntimeException("stub");
    }

    public final void key(long downTime, int action, int code, int slot) {
        throw new RuntimeException("stub");
    }

    public final void release() {
        throw new RuntimeException("stub");
    }

    public static final class Companion {
        public final boolean available(Context context) {
            throw new RuntimeException("stub");
        }
    }
}
