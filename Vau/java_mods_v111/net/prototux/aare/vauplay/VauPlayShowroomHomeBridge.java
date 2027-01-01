package net.prototux.aare.vauplay;

import android.view.View;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;

/**
 * Tiny Compose bridge holder for VauPlayShowroomHomeView / VauPlayShowroomNavBar.
 * Actual Compose AndroidView hosts are emitted as clean smali in make_v162.py.
 */
public final class VauPlayShowroomHomeBridge {
    private VauPlayShowroomHomeBridge() {}

    public static Function1<android.content.Context, View> homeFactory() {
        return VauPlayShowroomHomeView.factory();
    }

    public static Function1<View, Unit> homeUpdater(Function0<Unit> onSetup, Object projState) {
        return VauPlayShowroomHomeView.updaterFor(onSetup, projState);
    }

    public static Function1<android.content.Context, View> navFactory() {
        return VauPlayShowroomNavBar.factory();
    }

    public static Function1<View, Unit> navUpdater(Object tabEnum, Function1<Object, Unit> onTab) {
        return VauPlayShowroomNavBar.updaterFor(tabEnum, onTab);
    }
}
