package net.prototux.aare.car;

public final class VietmapSpeed {
    public enum Status {
        OFF,
        NOT_INSTALLED,
        NO_WIDGET,
        NO_PERMISSION,
        READY
    }

    public static final VietmapSpeed INSTANCE = new VietmapSpeed();

    public final Integer parseNumber$app(CharSequence text) {
        return null;
    }

    public static void publishReading(Integer speed, Integer limit) {
    }

    public static void publishStatus(int code) {
    }
}
