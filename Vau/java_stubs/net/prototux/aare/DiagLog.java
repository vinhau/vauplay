package net.prototux.aare;

public final class DiagLog {
    public static final DiagLog INSTANCE = new DiagLog();

    private DiagLog() {
    }

    public synchronized void add(String line) {
    }
}
