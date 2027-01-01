package net.prototux.aare.ui.car;

import androidx.compose.runtime.snapshots.SnapshotStateList;

public final class CarUiState {
    public final String getVipCarModel() {
        return "";
    }

    public final String getVipCarPaint() {
        return "original";
    }

    public final SnapshotStateList<CarAppEntry> getApps() {
        return new SnapshotStateList<>();
    }

    public final String getDashboardNavPkg() {
        return "";
    }
}
