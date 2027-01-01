package net.prototux.aare.vauplay;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;

public final class VauPlayPassengerAction implements Function0<Unit> {
    public static final VauPlayPassengerAction GREETING = new VauPlayPassengerAction(false);
    public static final VauPlayPassengerAction ARRIVAL = new VauPlayPassengerAction(true);

    private final boolean arrival;

    public VauPlayPassengerAction(boolean arrival) {
        this.arrival = arrival;
    }

    @Override
    public Unit invoke() {
        VauPlayPassengerVoice.playPassengerVoice(this.arrival);
        return Unit.INSTANCE;
    }
}
