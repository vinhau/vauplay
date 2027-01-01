package net.prototux.aare.vauplay;

import androidx.compose.runtime.MutableState;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;

public final class VauPlayGainCallback implements Function1<String, Unit> {
    private final MutableState<String> state;

    public VauPlayGainCallback(MutableState<String> state) {
        this.state = state;
    }

    @Override
    public Unit invoke(String key) {
        VauPlayAudioGain.setGainFromKey(key);
        if (this.state != null) {
            this.state.setValue(VauPlayAudioGain.getGainKey());
        }
        return Unit.INSTANCE;
    }
}
