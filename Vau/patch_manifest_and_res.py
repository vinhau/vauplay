import os
import re
import xml.etree.ElementTree as ET


NEW_PKG = "com.vauplay.auto"
OLD_PKG = "com.trungplay.auto"

# Firebase / C2DM / DataTransport component names to strip from AndroidManifest.xml
STRIP_COMPONENT_NAMES = {
    "net.prototux.aare.push.TPlayMessagingService",
    "com.google.firebase.iid.FirebaseInstanceIdReceiver",
    "com.google.firebase.messaging.FirebaseMessagingService",
    "com.google.firebase.components.ComponentDiscoveryService",
    "com.google.firebase.provider.FirebaseInitProvider",
    "com.google.android.datatransport.runtime.backends.TransportBackendDiscovery",
    "com.google.android.datatransport.runtime.scheduling.jobscheduling.JobInfoSchedulerService",
    "com.google.android.datatransport.runtime.scheduling.jobscheduling.AlarmManagerSchedulerBroadcastReceiver",
}

STRIP_PERMISSIONS = {
    "com.google.android.c2dm.permission.RECEIVE",
}

# System/shared permissions that must NOT be re-declared as <permission>
# (otherwise Android blocks side-by-side install with TPlay Auto via INSTALL_FAILED_DUPLICATE_PERMISSION)
STRIP_PERMISSION_DECLARATIONS = {
    "android.car.permission.TEMPLATE_RENDERER",
}


def patch_manifest(manifest_path: str) -> dict:
    ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
    ns_android = "{http://schemas.android.com/apk/res/android}"

    tree = ET.parse(manifest_path)
    root = tree.getroot()

    assert root.attrib.get("package") == OLD_PKG, f"Unexpected package: {root.attrib.get('package')}"
    root.attrib["package"] = NEW_PKG

    removed_perms = 0
    renamed_perms = 0
    for child in list(root):
        if child.tag in ("uses-permission", "permission"):
            pname = child.attrib.get(f"{ns_android}name", "")
            if pname in STRIP_PERMISSIONS or (child.tag == "permission" and pname in STRIP_PERMISSION_DECLARATIONS):
                root.remove(child)
                removed_perms += 1
            elif OLD_PKG in pname:
                child.attrib[f"{ns_android}name"] = pname.replace(OLD_PKG, NEW_PKG)
                renamed_perms += 1

    app = root.find("application")
    assert app is not None, "<application> missing in AndroidManifest.xml"

    # Ensure <queries> declares Waze Mod packages (com.chisadin.linhtinh, com.waze, com.chisadin.wazemod)
    queries = root.find("queries")
    if queries is None:
        queries = ET.Element("queries")
        root.insert(0, queries)
    existing_query_pkgs = {
        el.attrib.get(f"{ns_android}name", "")
        for el in queries.findall("package")
    }
    added_query_pkgs = []
    for wpkg in (
        "com.chisadin.linhtinh",
        "com.waze",
        "com.chisadin.wazemod",
        "com.google.android.apps.maps1",
        "app.morphe.android.youtube",
        "app.morphe.android.apps.youtube.music",
    ):
        if wpkg not in existing_query_pkgs:
            pkg_el = ET.Element("package")
            pkg_el.attrib[f"{ns_android}name"] = wpkg
            queries.append(pkg_el)
            added_query_pkgs.append(wpkg)

    removed_components = []
    updated_authorities = []
    for comp in list(app):
        cname = comp.attrib.get(f"{ns_android}name", "")
        if cname in STRIP_COMPONENT_NAMES:
            app.remove(comp)
            removed_components.append(cname)
            continue
        auth = comp.attrib.get(f"{ns_android}authorities", "")
        if OLD_PKG in auth:
            new_auth = auth.replace(OLD_PKG, NEW_PKG)
            comp.attrib[f"{ns_android}authorities"] = new_auth
            updated_authorities.append((auth, new_auth))

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with open(manifest_path, "wb") as f:
        f.write(xml_bytes)

    return {
        "new_package": NEW_PKG,
        "added_query_packages": added_query_pkgs,
        "removed_permissions": removed_perms,
        "renamed_permissions": renamed_perms,
        "removed_components": removed_components,
        "updated_authorities": updated_authorities,
    }


EN_OVERRIDES = {
    "app_name": "VauPlay Auto",
    "about_section_what_title": "What VauPlay Auto is",
    "about_text": (
        "VauPlay Auto projects your phone onto your car’s Android Auto screen: maps, music, "
        "video, messages and full phone apps in multi-tile split screen, with Vietnamese voice "
        "commands, customizable speed alerts (Waze Mod or any installed app), 40 offline car "
        "models, VIP 1 &amp; VIP 3 dashboards, local error log export, and shell-server trusted "
        "virtual display phone screen-off. Built on open-source AARE under GPL-3.0-or-later."
    ),
    "setup_about_text": (
        "VauPlay Auto %1$s · Unlocked VIP Edition · Based on AARE (GPL-3.0-or-later) · "
        "Not affiliated with Google. Android Auto is a trademark of Google LLC."
    ),
    "ref_share": "VauPlay Auto puts your phone apps and VIP dashboards on the car screen.",
    # 1. Log recording & export (replaces Support / Zalo / Facebook / remote upload)
    "support_title": "Log Recording &amp; Export",
    "about_section_links_title": "Log Recording &amp; Export",
    "setup_section_connection_log": "Log Recording &amp; Export",
    "setup_log_save": "Export log file",
    "setup_toggle_verbose_log_title": "Detailed log recording",
    "setup_toggle_verbose_log_subtitle": (
        "Record detailed connection &amp; error traces so you can diagnose and export the log "
        "file locally whenever an error occurs."
    ),
    "about_link_zalo": "Open AARE Discussions",
    "about_link_facebook": "Open AARE Repository",
    "audio_policy_info_support": "Export local log",
    "audio_policy_info": (
        "This is only for rooted phones: VauPlay Auto runs as a system app with a Magisk module, "
        "separating music and navigation voice channels. Most users do not need it because the "
        "ADB bridge already plays both channels."
    ),
    "cert_download_unavailable": (
        "The certificate repository is unavailable: %1$s. Extract the certificate from Android "
        "Auto locally instead."
    ),
    "setup_hint_allowlist": (
        "\"Apps built with recent versions of Google's car library only accept hosts in their "
        "allow-list. Export the diagnostic log locally if needed.\""
    ),
    "gu_am_4": "Still nothing: VauPlay Auto → Home → Log Recording &amp; Export → Export log file.",
    "log_send": "Export log",
    "log_send_title": "Export error log file",
    "log_send_desc": "Save the local diagnostic &amp; error log file to your device.",
    "log_sent": "Exported local diagnostic log (%1$s).",
    "acc_err_disabled": "Offline VIP account.",
    "acc_reset_phone": "Offline VIP Edition — no sign-in or password reset required.",
    "acc_reset_phone_button": "Offline VIP",
    "acc_reset_phone_copied": "Diagnostic info copied locally.",
    "setup_page_about_subtitle": "What VauPlay Auto is, log recording &amp; export, contributors",
    # 4. Waze Mod speed warning (com.chisadin.linhtinh, com.waze)
    "vietmap_title": "Waze Mod speed alerts",
    "vietmap_install_title": "Install Waze Mod for device",
    "vietmap_install_subtitle": (
        "Supports com.chisadin.linhtinh &amp; com.waze. Tap to install or open Waze Mod on this device."
    ),
    "vietmap_ready_subtitle": (
        "Speed bubble is active with Waze Mod (com.chisadin.linhtinh / com.waze)"
    ),
    "vietmap_allow_title": "Allow reading Waze Mod widget",
    "vietmap_allow_subtitle": "Android asks once whether VauPlay Auto may host the speed widget",
    "vietmap_no_widget": "Waze Mod uses live notification &amp; GPS speed reading automatically",
    "vietmap_toggle_subtitle": (
        "Your live speed and Waze Mod speed limits (com.chisadin.linhtinh / com.waze) floating "
        "on the car screen; turns red when speeding"
    ),
    "ds_nav_big_desc": "Google Maps or Waze Mod moves to the largest tile.",
}

VI_OVERRIDES = {
    "app_name": "VauPlay Auto",
    "about_section_what_title": "VauPlay Auto là gì",
    "about_text": (
        "VauPlay Auto đưa điện thoại lên màn hình Android Auto của xe: bản đồ, nhạc, video, tin "
        "nhắn và ứng dụng chia nhiều ô, kèm lệnh giọng nói tiếng Việt, cảnh báo tốc độ tùy chọn "
        "ứng dụng (mặc định Waze Mod com.chisadin.linhtinh / com.waze), 40 mẫu xe offline, bảng "
        "lái VIP 1 &amp; VIP 3, ghi/xuất nhật ký lỗi và chế độ shell-server màn hình ảo tin cậy "
        "tắt màn hình điện thoại khi lên xe. Xây dựng dựa trên mã nguồn mở AARE (GPL-3.0-or-later)."
    ),
    "setup_about_text": (
        "VauPlay Auto %1$s · Bản VIP Mở Khóa · Waze Mod &amp; Log Cục Bộ · "
        "Dựa trên AARE (GPL-3.0-or-later)."
    ),
    "ref_share": "VauPlay Auto đưa ứng dụng điện thoại và bảng lái VIP lên màn hình xe.",
    # 1. Ghi log & Xuất log (thay cho Hỗ trợ / nhóm Zalo / Facebook / gửi nhật ký)
    "support_title": "Ghi log &amp; Xuất log",
    "about_section_links_title": "Ghi log &amp; Xuất log",
    "setup_section_connection_log": "Ghi log &amp; Xuất log",
    "setup_log_save": "Xuất file log",
    "setup_toggle_verbose_log_title": "Ghi log chi tiết",
    "setup_toggle_verbose_log_subtitle": (
        "Ghi lại toàn bộ nhật ký kết nối &amp; lỗi chi tiết để tự kiểm tra và xuất file log ra "
        "máy nếu phát sinh lỗi."
    ),
    "about_link_zalo": "Mã nguồn AARE (Discussions)",
    "about_link_facebook": "Mã nguồn AARE (GitHub)",
    "audio_policy_info_support": "Xuất file log cục bộ",
    "audio_policy_info": (
        "Chỉ dành cho máy đã root: cài VauPlay Auto thành app hệ thống qua Magisk để tách riêng "
        "kênh nhạc và chỉ đường. Đa số không cần vì cầu nối ADB đã phát đủ cả hai kênh."
    ),
    "cert_download_unavailable": (
        "Kho chứng chỉ không khả dụng: %1$s. Hãy trích xuất chứng chỉ trực tiếp trên máy."
    ),
    "setup_hint_allowlist": (
        "Các ứng dụng dùng thư viện xe Google đời mới chỉ nhận danh sách host được phép. Hãy "
        "kiểm tra hoặc xuất file log cục bộ nếu gặp lỗi."
    ),
    "gu_am_4": "Vẫn không được: VauPlay Auto → Trang chủ → Ghi log &amp; Xuất log → Xuất file log.",
    "log_send": "Xuất file log",
    "log_send_title": "Xuất file log lỗi cục bộ",
    "log_send_desc": "Lưu file nhật ký chẩn đoán &amp; lỗi trực tiếp về máy để kiểm tra.",
    "log_sent": "Đã xuất file log cục bộ (%1$s).",
    "acc_err_disabled": "Tài khoản VIP ngoại tuyến.",
    "acc_reset_phone": "Bản VIP Mở Khóa ngoại tuyến — không cần đăng nhập hay đặt lại mật khẩu.",
    "acc_reset_phone_button": "Bản VIP ngoại tuyến",
    "acc_reset_phone_copied": "Đã sao chép thông tin chẩn đoán cục bộ.",
    "setup_page_about_subtitle": "VauPlay Auto là gì, ghi log &amp; xuất log, và đóng góp",
    # 4. Cảnh báo tốc độ Waze Mod (com.chisadin.linhtinh, com.waze)
    "vietmap_title": "Cảnh báo tốc độ Waze Mod",
    "vietmap_install_title": "Cài Waze Mod cho thiết bị",
    "vietmap_install_subtitle": (
        "Hỗ trợ gói com.chisadin.linhtinh và com.waze. Chạm để tải / cài Waze Mod cho thiết bị "
        "hoặc mở ứng dụng."
    ),
    "vietmap_ready_subtitle": (
        "Bong bóng tốc độ hoạt động cùng Waze Mod (com.chisadin.linhtinh / com.waze)"
    ),
    "vietmap_allow_title": "Cho phép đọc widget Waze Mod",
    "vietmap_allow_subtitle": "Android hỏi một lần xem VauPlay Auto có được gắn widget tốc độ không",
    "vietmap_no_widget": "Waze Mod tự đồng bộ tốc độ qua thông báo &amp; GPS khi chạy",
    "vietmap_toggle_subtitle": (
        "Vận tốc hiện tại và biển giới hạn tốc độ từ Waze Mod (com.chisadin.linhtinh / com.waze) "
        "nổi trên màn hình xe; chuyển đỏ khi quá tốc độ"
    ),
    "ds_nav_big_desc": "Google Maps hoặc Waze Mod tự chuyển sang ô to nhất.",
}


def rebrand_text_en(val: str, name: str) -> str:
    if name in EN_OVERRIDES:
        return EN_OVERRIDES[name]

    out = val.replace("TPlay Auto", "VauPlay Auto")
    out = out.replace("https://tplay.io.vn", "https://github.com/prototux/AARE")
    out = re.sub(r"\bTPlay\b", "VauPlay", out)
    out = out.replace("Pictures/TPlay", "Pictures/VauPlay")
    return out


def rebrand_text_vi(val: str, name: str) -> str:
    if name in VI_OVERRIDES:
        return VI_OVERRIDES[name]

    out = val.replace("TPlay Auto", "VauPlay Auto")
    out = out.replace("https://tplay.io.vn", "https://github.com/prototux/AARE")
    out = re.sub(r"\bTPlay\b", "VauPlay", out)
    out = out.replace("Pictures/TPlay", "Pictures/VauPlay")
    return out


def patch_strings_xml(strings_path: str, is_vi: bool) -> int:
    with open(strings_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(r'(<string\s+name="([^"]+)"[^>]*>)(.*?)(</string>)', re.DOTALL)
    changed = 0

    def repl(m: re.Match) -> str:
        nonlocal changed
        prefix, name, body, suffix = m.group(1), m.group(2), m.group(3), m.group(4)
        new_body = rebrand_text_vi(body, name) if is_vi else rebrand_text_en(body, name)
        if new_body != body:
            changed += 1
        return prefix + new_body + suffix

    updated = pattern.sub(repl, content)
    with open(strings_path, "w", encoding="utf-8") as f:
        f.write(updated)
    return changed


def patch_launcher_vectors(res_dir: str) -> None:
    bg_xml = os.path.join(res_dir, "drawable", "ic_launcher_background.xml")
    fg_xml = os.path.join(res_dir, "drawable", "ic_launcher_foreground.xml")

    with open(bg_xml, "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp"\n'
            '    android:height="108dp"\n'
            '    android:viewportWidth="108"\n'
            '    android:viewportHeight="108">\n'
            '    <path android:fillColor="#0B2246" android:pathData="M0,0h108v108h-108z" />\n'
            '</vector>\n'
        )

    with open(fg_xml, "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp"\n'
            '    android:height="108dp"\n'
            '    android:viewportWidth="108"\n'
            '    android:viewportHeight="108">\n'
            '    <path\n'
            '        android:fillColor="#00000000"\n'
            '        android:pathData="M31,37L47.5,72L62,44"\n'
            '        android:strokeColor="#FFFFFF"\n'
            '        android:strokeLineCap="round"\n'
            '        android:strokeLineJoin="round"\n'
            '        android:strokeWidth="12" />\n'
            '    <path\n'
            '        android:fillColor="#00E5BE"\n'
            '        android:pathData="M59,43L59,69L80,56Z"\n'
            '        android:strokeColor="#00E5BE"\n'
            '        android:strokeLineJoin="round"\n'
            '        android:strokeWidth="6" />\n'
            '</vector>\n'
        )


def patch_apktool_yml(yml_path: str) -> None:
    from version_config import get_version
    ver_name, ver_code = get_version()
    txt = open(yml_path, "r", encoding="utf-8").read()
    txt = re.sub(r"versionCode:\s*'?\d+'?", f"versionCode: {ver_code}", txt, count=1)
    txt = re.sub(r"versionName:\s*['\"]?[^\r\n'\"]+['\"]?", f"versionName: {ver_name}", txt, count=1)
    open(yml_path, "w", encoding="utf-8").write(txt)


def slim_unused_preview_drawables(res_dir: str) -> int:
    """
    Replaces unused dashboard preview WebPs (for dashboards removed in 3-VIP slimming)
    with a valid 1x1 transparent WebP stub (44 bytes) so R.drawable IDs stay valid at tiny size.
    """
    stub_webp = bytes.fromhex(
        "5249464624000000574542505650384c180000002f0000001088880800100000000000000000000000000000"
    )
    # Double check: 44-byte RIFF WEBP VP8L valid 1x1 lossless RGBA
    # Wait: let's stick with exact valid 1x1 lossless WebP encoded directly if needed, or 46 bytes standard:
    # Let's check: len above is 44 bytes (RIFF size=36=0x24 -> total 44 bytes)
    unused_names = (
        "preview_dash_aurora.webp",
        "preview_dash_cyber.webp",
        "preview_dash_garage.webp",
        "preview_dash_glass.webp",
        "preview_dash_jet_hud.webp",
        "preview_dash_liquid.webp",
        "preview_dash_map_hud.webp",
        "preview_dash_minimal.webp",
        "preview_dash_sky_zen.webp",
        "preview_dash_sport.webp",
        "preview_dash_vip_garage_2.webp",
    )
    replaced = 0
    nodpi = os.path.join(res_dir, "drawable-nodpi")
    if os.path.isdir(nodpi):
        for fn in unused_names:
            p = os.path.join(nodpi, fn)
            if os.path.isfile(p):
                with open(p, "wb") as f:
                    f.write(stub_webp)
                replaced += 1
    return replaced


def patch_all_resources(decoded_dir: str) -> dict:
    patch_apktool_yml(os.path.join(decoded_dir, "apktool.yml"))
    manifest_info = patch_manifest(os.path.join(decoded_dir, "AndroidManifest.xml"))
    res_dir = os.path.join(decoded_dir, "res")
    en_changed = patch_strings_xml(os.path.join(res_dir, "values", "strings.xml"), is_vi=False)
    vi_changed = patch_strings_xml(os.path.join(res_dir, "values-vi", "strings.xml"), is_vi=True)
    patch_launcher_vectors(res_dir)
    slimmed_previews = slim_unused_preview_drawables(res_dir)
    return {
        "manifest": manifest_info,
        "strings_en_updated": en_changed,
        "strings_vi_updated": vi_changed,
        "slimmed_previews": slimmed_previews,
    }
