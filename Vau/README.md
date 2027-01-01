# VauPlay Auto (`com.vauplay.auto`) — v1.6.7 (`10607`)

Mã nguồn tùy biến & script build **VauPlay Auto** (giao diện lái bản đồ dual-dial, tích hợp cảnh báo tốc độ / camera Waze Mod & Vietmap Live, trợ lý AI, bàn phím ảo tiếng Việt toàn cục và tự ghi log lỗi).

## Cấu trúc thư mục
- `java_mods_v111/` — Mã nguồn Java cốt lõi (`net.prototux.aare.vauplay.*`):
  - `VauPlayLeftDialAlertView.java` — Pill cảnh báo vector dưới giữa bên trong đồng hồ tốc độ trái (Camera tốc độ, Đèn đỏ, Cảnh sát, Nguy hiểm, Tai nạn, Kẹt xe, Làn bị chặn, Vùng giám sát, Quá tốc độ).
  - `VauPlayWazeSpeedBridge.java` — Cầu nối Binder/Broadcast/Widget/Notification cho Waze Mod (`com.chisadin.linhtinh`, `com.chisadin.wazemod`, `com.waze`) & Vietmap Live (`vn.vietmap.live`), tự chạy ẩn khi mất kết nối.
  - `VauPlayAutoBugReporter.java` — Ghi và gửi báo cáo lỗi nội bộ theo tên máy & ngày (token GitHub đã được gỡ bỏ khi đẩy lên repo công khai — cấu hình qua `configureGitHub()` hoặc `SharedPreferences`).
  - `VauPlayGreetingHeaderView.java`, `VauPlayShowroomNavBarView.java` — Header lời chào mặt trời/mặt trăng và thanh điều hướng nổi obsidian-blue.
  - `VauPlayGlobalKeyboard.java`, `VauPlayLuxAiOrb.java`, `VauPlayNavDataStore.java` — Bàn phím ảo tiếng Việt toàn cục, trợ lý AI nổi, đồng bộ dữ liệu dẫn đường Google Maps / microG / Waze.
- `java_mods/`, `java_stubs/`, `smali_mods/` — Stub compile & patch smali hỗ trợ.
- `assets_extra/`, `assets_generated/`, `assets_mods/`, `res_extras/` — Tài nguyên âm thanh, icon & giao diện bổ sung.
- `make_v167.py` (và các script `gen_make_*.py`, `build_clone.py`, `verify_clone.py`) — Pipeline build, patch DEX (`classes4.dex` + `classes6.dex`), zipalign & ký APK.

## Build (cần chuẩn bị cục bộ)
- Đặt APK nền (`dist/VauPlayAuto_v1.5.1_VIP.apk`) và keystore ký (`vauplay_release.jks`) cục bộ — **không đưa lên Git**.
- Truyền mật khẩu ký qua biến môi trường `VAUPLAY_KEY_PASS`:

```powershell
$env:VAUPLAY_KEY_PASS = "<your_keystore_password>"
python make_v167.py
```

## Bảo mật
- Đã loại bỏ khỏi bản đẩy công khai: `vauplay_release.jks`, toàn bộ `*.apk`, thư mục tạm `build_*`, ảnh/XML debug và khóa GitHub PAT (XOR-masked trong `VauPlayAutoBugReporter.java`).
