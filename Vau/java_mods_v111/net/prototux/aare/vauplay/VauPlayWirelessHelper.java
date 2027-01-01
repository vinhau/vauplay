package net.prototux.aare.vauplay;

import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothSocket;
import android.os.ParcelUuid;
import android.util.Log;

import java.io.IOException;
import java.util.UUID;

import net.prototux.aare.DiagLog;

/**
 * Diagnostic & Android 15 compatibility helpers for wireless Android Auto:
 * - Writes lifecycle/error/cancellation/fatal details to DiagLog (connection.log)
 *   so silent coroutine/service teardowns never disappear.
 * - Ports TPlayAuto 2.0.7 AA_UUID_REVERSED + insecure RFCOMM fallback.
 */
public final class VauPlayWirelessHelper {
    private static final String TAG = "VauPlayWireless";
    private static volatile boolean sLastInsecure = false;

    private VauPlayWirelessHelper() {
    }

    public static void logStage(String msg) {
        if (msg == null) return;
        try {
            Log.i(TAG, msg);
        } catch (Throwable ignored) {
        }
        try {
            DiagLog.INSTANCE.add(msg);
        } catch (Throwable ignored) {
        }
    }

    public static void logThrowable(String prefix, Throwable t) {
        StringBuilder sb = new StringBuilder();
        if (prefix != null) sb.append(prefix);
        if (t == null) {
            sb.append("null");
        } else {
            sb.append(t.getClass().getSimpleName());
            String msg = t.getMessage();
            if (msg != null && !msg.isEmpty()) {
                sb.append(": ").append(msg);
            }
            Throwable cause = t.getCause();
            int depth = 0;
            while (cause != null && depth < 2) {
                sb.append(" | cause=").append(cause.getClass().getSimpleName());
                String cm = cause.getMessage();
                if (cm != null && !cm.isEmpty()) {
                    sb.append(": ").append(cm);
                }
                cause = cause.getCause();
                depth++;
            }
        }
        String line = sb.toString();
        try {
            Log.w(TAG, line, t);
        } catch (Throwable ignored) {
        }
        try {
            DiagLog.INSTANCE.add(line);
        } catch (Throwable ignored) {
        }
    }

    public static void logServiceDestroyed(boolean wirelessActive, boolean hasSession) {
        logStage("service: ProjectionService destroyed (wirelessActive=" + wirelessActive + ", hasSession=" + hasSession + ")");
    }

    public static void logStopEverything(boolean wirelessActive, boolean hasSession) {
        logStage("service: stopEverything (wirelessActive=" + wirelessActive + ", hasSession=" + hasSession + ")");
    }

    public static void logCancelled(Throwable t) {
        logThrowable("wireless: cancelled (", t);
    }

    public static boolean wasLastInsecure() {
        return sLastInsecure;
    }

    public static BluetoothSocket createRfcommSocket(
            BluetoothDevice device,
            UUID primaryUuid,
            UUID reversedUuid,
            int attempt
    ) throws IOException {
        UUID chosen = primaryUuid;
        try {
            ParcelUuid[] uuids = device.getUuids();
            if (uuids != null && reversedUuid != null) {
                boolean hasPrimary = false;
                boolean hasReversed = false;
                for (ParcelUuid pu : uuids) {
                    if (pu == null) continue;
                    UUID u = pu.getUuid();
                    if (primaryUuid.equals(u)) hasPrimary = true;
                    if (reversedUuid.equals(u)) hasReversed = true;
                }
                if (hasReversed && !hasPrimary) {
                    chosen = reversedUuid;
                }
            }
        } catch (Throwable ignored) {
        }
        // Attempt 1: secure RFCOMM; Attempt >= 2: insecure RFCOMM fallback (matches & improves TPlayAuto 2.0.7)
        boolean insecure = attempt >= 2;
        sLastInsecure = insecure;
        logStage("wireless: RFCOMM dial #" + attempt + " to " + device.getAddress() + " (insecure=" + insecure + ", uuid=" + chosen + ")");
        if (insecure) {
            return device.createInsecureRfcommSocketToServiceRecord(chosen);
        }
        return device.createRfcommSocketToServiceRecord(chosen);
    }
}
