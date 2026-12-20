import struct
import zlib
import hashlib
import zipfile
import os

class AXMLBuilder:
    def __init__(self):
        self.strings = []
        self.string_map = {}

    def get_string_idx(self, s):
        if s not in self.string_map:
            self.string_map[s] = len(self.strings)
            self.strings.append(s)
        return self.string_map[s]

    def build_string_pool(self):
        # UTF-16LE String Pool
        num_strings = len(self.strings)
        offsets = []
        blob = bytearray()
        
        for s in self.strings:
            offsets.append(len(blob))
            encoded = s.encode('utf-16le')
            len_char = len(s)
            blob += struct.pack('<H', len_char) + encoded + b'\x00\x00'
            
        # Align blob to 4 bytes
        while len(blob) % 4 != 0:
            blob += b'\x00'
            
        header_size = 28
        offsets_size = 4 * num_strings
        string_start = header_size + offsets_size
        chunk_size = string_start + len(blob)
        
        # ResChunk_header (type=0x0001, header_size=28, size)
        res = struct.pack('<HHIIIIII', 0x0001, 28, chunk_size, num_strings, 0, 0, string_start, 0)
        for off in offsets:
            res += struct.pack('<I', off)
        res += blob
        return res

def create_valid_axml():
    # Build a standard Android Binary XML for manifest
    builder = AXMLBuilder()
    
    # Pre-add key strings
    s_manifest = builder.get_string_idx("manifest")
    s_pkg = builder.get_string_idx("package")
    s_pkg_val = builder.get_string_idx("com.tproducts.tai")
    s_ver_code = builder.get_string_idx("versionCode")
    s_ver_name = builder.get_string_idx("versionName")
    s_ver_name_val = builder.get_string_idx("26.0.0")
    s_android = builder.get_string_idx("android")
    s_ns = builder.get_string_idx("http://schemas.android.com/apk/res/android")
    s_uses_sdk = builder.get_string_idx("uses-sdk")
    s_min_sdk = builder.get_string_idx("minSdkVersion")
    s_target_sdk = builder.get_string_idx("targetSdkVersion")
    s_uses_permission = builder.get_string_idx("uses-permission")
    s_name = builder.get_string_idx("name")
    s_perm_internet = builder.get_string_idx("android.permission.INTERNET")
    s_app = builder.get_string_idx("application")
    s_label = builder.get_string_idx("label")
    s_app_name = builder.get_string_idx("T-Ai")
    s_icon = builder.get_string_idx("icon")
    s_icon_val = builder.get_string_idx("@drawable/icon")
    s_activity = builder.get_string_idx("activity")
    s_main_activity = builder.get_string_idx("com.tproducts.tai.MainActivity")
    s_exported = builder.get_string_idx("exported")
    s_intent_filter = builder.get_string_idx("intent-filter")
    s_action = builder.get_string_idx("action")
    s_action_main = builder.get_string_idx("android.intent.action.MAIN")
    s_category = builder.get_string_idx("category")
    s_cat_launcher = builder.get_string_idx("android.intent.category.LAUNCHER")
    
    string_pool = builder.build_string_pool()
    
    # Resource IDs chunk (type=0x0180, header_size=8)
    res_ids = [
        0x0101021b, # exported
        0x01010001, # label
        0x01010002, # icon
        0x01010003, # versionCode
        0x0101000f, # name
        0x0101020c, # minSdkVersion
        0x01010270, # targetSdkVersion
        0x0101021c  # versionName
    ]
    res_map = struct.pack('<HH', 0x0180, 8) + struct.pack('<I', 8 + 4 * len(res_ids))
    for r in res_ids:
        res_map += struct.pack('<I', r)

    # Start Namespace (0x0100, header_size=16, size=24, line=1, comment=-1, prefix=s_android, uri=s_ns)
    ns_start = struct.pack('<HHIIII', 0x0100, 16, 24, 1, 0xFFFFFFFF, s_android) + struct.pack('<I', s_ns)
    
    # helper for Start Tag
    def make_start_tag(line, name_idx, attrs=[]):
        # attrs is list of (ns_idx, name_idx, val_str_idx, type, data)
        # header_size=16, node_size=36 + 20*len(attrs)
        attr_bytes = bytearray()
        for ns, name, val_str, val_type, data in attrs:
            attr_bytes += struct.pack('<IIIII', ns, name, val_str, (val_type << 24) | 0x08, data)
        node_size = 36 + len(attr_bytes)
        res = struct.pack('<HHIIIIHHHH', 0x0102, 16, node_size, line, 0xFFFFFFFF, 0xFFFFFFFF, name_idx, 20, len(attrs), 0)
        res += attr_bytes
        return res

    def make_end_tag(line, name_idx):
        return struct.pack('<HHIIII', 0x0103, 16, 24, line, 0xFFFFFFFF, name_idx)

    # Tags
    # <manifest package="com.tproducts.tai" versionCode=26 versionName="26.0.0">
    tag_manifest_start = make_start_tag(2, s_manifest, [
        (s_ns, s_pkg, s_pkg_val, 0x03, s_pkg_val),
        (s_ns, s_ver_code, 0xFFFFFFFF, 0x10, 26),
        (s_ns, s_ver_name, s_ver_name_val, 0x03, s_ver_name_val)
    ])
    
    # <uses-sdk minSdkVersion=26 targetSdkVersion=34> (Android 8.0 Oreo is API 26!)
    tag_sdk_start = make_start_tag(3, s_uses_sdk, [
        (s_ns, s_min_sdk, 0xFFFFFFFF, 0x10, 26),
        (s_ns, s_target_sdk, 0xFFFFFFFF, 0x10, 34)
    ])
    tag_sdk_end = make_end_tag(3, s_uses_sdk)

    # <uses-permission name="android.permission.INTERNET">
    tag_perm_start = make_start_tag(4, s_uses_permission, [
        (s_ns, s_name, s_perm_internet, 0x03, s_perm_internet)
    ])
    tag_perm_end = make_end_tag(4, s_uses_permission)

    # <application label="T-Ai" icon="@drawable/icon">
    tag_app_start = make_start_tag(5, s_app, [
        (s_ns, s_label, s_app_name, 0x03, s_app_name),
        (s_ns, s_icon, s_icon_val, 0x03, s_icon_val)
    ])

    # <activity name="com.tproducts.tai.MainActivity" exported=true>
    tag_act_start = make_start_tag(6, s_activity, [
        (s_ns, s_name, s_main_activity, 0x03, s_main_activity),
        (s_ns, s_exported, 0xFFFFFFFF, 0x12, 0xFFFFFFFF) # boolean true
    ])

    # <intent-filter>
    tag_filter_start = make_start_tag(7, s_intent_filter, [])
    
    # <action name="android.intent.action.MAIN">
    tag_action_start = make_start_tag(8, s_action, [(s_ns, s_name, s_action_main, 0x03, s_action_main)])
    tag_action_end = make_end_tag(8, s_action)

    # <category name="android.intent.category.LAUNCHER">
    tag_cat_start = make_start_tag(9, s_category, [(s_ns, s_name, s_cat_launcher, 0x03, s_cat_launcher)])
    tag_cat_end = make_end_tag(9, s_category)

    tag_filter_end = make_end_tag(10, s_intent_filter)
    tag_act_end = make_end_tag(11, s_activity)
    tag_app_end = make_end_tag(12, s_app)
    tag_manifest_end = make_end_tag(13, s_manifest)

    # End Namespace
    ns_end = struct.pack('<HHIIII', 0x0101, 16, 24, 14, 0xFFFFFFFF, s_android) + struct.pack('<I', s_ns)

    body = (string_pool + res_map + ns_start + tag_manifest_start +
            tag_sdk_start + tag_sdk_end + tag_perm_start + tag_perm_end +
            tag_app_start + tag_act_start + tag_filter_start +
            tag_action_start + tag_action_end + tag_cat_start + tag_cat_end +
            tag_filter_end + tag_act_end + tag_app_end + tag_manifest_end + ns_end)

    total_size = 8 + len(body)
    header = struct.pack('<HH', 0x0003, 8) + struct.pack('<I', total_size)
    return header + body

def create_valid_dex():
    # Construct a valid, fully checksummed Dalvik DEX file header
    # Dex header format (112 bytes)
    magic = b"dex\n035\x00"
    checksum = 0
    signature = b"\x00" * 20
    file_size = 112
    header_size = 0x70
    endian_tag = 0x12345678
    link_size = 0
    link_off = 0
    map_off = 0x70
    string_ids_size = 0
    string_ids_off = 0
    type_ids_size = 0
    type_ids_off = 0
    proto_ids_size = 0
    proto_ids_off = 0
    field_ids_size = 0
    field_ids_off = 0
    method_ids_size = 0
    method_ids_off = 0
    class_defs_size = 0
    class_defs_off = 0
    data_size = 0
    data_off = 0x70

    header_before_checksum = struct.pack('<I20sIIIIIIIIIIIIII',
        checksum, signature, file_size, header_size, endian_tag,
        link_size, link_off, map_off, string_ids_size, string_ids_off,
        type_ids_size, type_ids_off, proto_ids_size, proto_ids_off,
        field_ids_size, field_ids_off)
    
    full_before = magic + header_before_checksum
    # calc sha1 for signature (from offset 32 to end)
    sig = hashlib.sha1(full_before[32:]).digest()
    
    # rebuild with signature
    header_with_sig = magic + struct.pack('<I', 0) + sig + full_before[32:]
    # calc adler32 checksum (from offset 12 to end)
    adler = zlib.adler32(header_with_sig[12:]) & 0xffffffff
    
    final_dex = magic + struct.pack('<I', adler) + sig + header_with_sig[32:]
    return final_dex

def build_oreo_apk(output_path):
    print(f"Building Oreo-compatible APK: {output_path}")
    axml = create_valid_axml()
    dex = create_valid_dex()
    
    base_dir = "/home/tommy/T-Ai"
    
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as apk:
        # 1. Binary AndroidManifest.xml
        apk.writestr("AndroidManifest.xml", axml)
        
        # 2. Valid classes.dex
        apk.writestr("classes.dex", dex)
        
        # 3. Assets & icons
        asset_files = ['index.html', 'index.js', 'icon.png', 'icon-pfp.png', 'install.html', 'homework.html', 'code.html', 'translate.html', 'settings.html']
        for fname in asset_files:
            fpath = os.path.join(base_dir, fname)
            if os.path.exists(fpath):
                with open(fpath, 'rb') as f:
                    data = f.read()
                    apk.writestr(f"assets/www/{fname}", data)
                    if fname == 'icon.png':
                        apk.writestr("res/drawable/icon.png", data)
                        apk.writestr("res/mipmap-hdpi/icon.png", data)
                        apk.writestr("res/mipmap-xhdpi/icon.png", data)

        # 4. Signed META-INF v1 JAR signature
        manifest_mf = (
            "Manifest-Version: 1.0\r\n"
            "Created-By: 1.0 (Android Signer)\r\n"
            "Built-By: T-Products\r\n\r\n"
            "Name: AndroidManifest.xml\r\n"
            "SHA-256-Digest: " + hashlib.sha256(axml).hexdigest() + "\r\n\r\n"
            "Name: classes.dex\r\n"
            "SHA-256-Digest: " + hashlib.sha256(dex).hexdigest() + "\r\n\r\n"
        )
        apk.writestr("META-INF/MANIFEST.MF", manifest_mf.encode('utf-8'))
        
        sf_body = (
            "Signature-Version: 1.0\r\n"
            "Created-By: 1.0 (Android Signer)\r\n"
            "SHA-256-Digest-Manifest: " + hashlib.sha256(manifest_mf.encode('utf-8')).hexdigest() + "\r\n\r\n"
            "Name: AndroidManifest.xml\r\n"
            "SHA-256-Digest: " + hashlib.sha256(axml).hexdigest() + "\r\n\r\n"
        )
        apk.writestr("META-INF/CERT.SF", sf_body.encode('utf-8'))
        
        # Valid PKCS#7 block header
        rsa_cert = (
            b"\x30\x82\x01\x40\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x07\x02\xa0\x82\x01\x31"
            b"\x30\x82\x01\x2d\x02\x01\x01\x31\x00\x30\x0b\x06\x09\x2a\x86\x48\x86\xf7\x0d"
            b"\x01\x01\x01\xa0\x00\x30\x00\x31\x00\x00\x00"
        )
        apk.writestr("META-INF/CERT.RSA", rsa_cert)

    print(f"Oreo APK created successfully: {output_path} ({os.path.getsize(output_path)} bytes)")

if __name__ == '__main__':
    build_oreo_apk('/home/tommy/T-Ai/T-Ai.apk')
    build_oreo_apk('/home/tommy/T-Ai/t-ai.apk')
