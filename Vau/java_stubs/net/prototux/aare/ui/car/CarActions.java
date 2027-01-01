package net.prototux.aare.ui.car;

public interface CarActions {
    void setVipGarage(String model, String paint, String plate, String plateStyle);
    void setDashboardNavPkg(String pkg);
    void openApp(CarAppEntry entry);
}
