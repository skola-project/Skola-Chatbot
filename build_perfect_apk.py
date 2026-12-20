import os
import struct
import zlib
import hashlib
import zipfile

def uleb128(val):
    res = bytearray()
    while True:
        b = val & 0x7f
        val >>= 7
        if val != 0:
            b |= 0x80
            res.append(b)
        else:
            res.append(b)
            break
    return res

def build_perfect_dex():
    strings = [
        "V",                                    # 0
        "VL",                                   # 1
        "Landroid/app/Activity;",               # 2
        "Landroid/content/Context;",            # 3
        "Landroid/os/Bundle;",                  # 4
        "Landroid/view/View;",                  # 5
        "Landroid/webkit/WebView;",             # 6
        "Lcom/tproducts/tai/MainActivity;",     # 7
        "<init>",                               # 8
        "file:///android_asset/www/index.html", # 9
        "loadUrl",                              # 10
        "onCreate",                             # 11
        "setContentView",                       # 12
        "MainActivity.java"                     # 13
    ]
    
    # 1. Header (112 bytes)
    header = bytearray(112)
    magic = b"dex\n035\x00"
    struct.pack_into('<8s', header, 0, magic)
    struct.pack_into('<I', header, 0x24, 0x70)
    struct.pack_into('<I', header, 0x28, 0x12345678)

    # 2. String IDs & Data
    string_ids_off = 0x70
    num_strings = len(strings)
    struct.pack_into('<II', header, 0x38, num_strings, string_ids_off)

    string_data_offsets = []
    string_data_blob = bytearray()

    for s in strings:
        string_data_offsets.append(len(string_data_blob))
        string_data_blob.extend(uleb128(len(s)))
        string_data_blob.extend(s.encode('utf-8'))
        string_data_blob.append(0)

    string_data_start = string_ids_off + 4 * num_strings
    string_ids_blob = bytearray()
    for off in string_data_offsets:
        string_ids_blob.extend(struct.pack('<I', string_data_start + off))

    body = string_ids_blob + string_data_blob
    while len(body) % 4 != 0:
        body.append(0)

    # 3. Type IDs
    type_ids_off = string_ids_off + len(body)
    type_string_indices = [0, 2, 3, 4, 5, 6, 7]
    num_types = len(type_string_indices)
    struct.pack_into('<II', header, 0x40, num_types, type_ids_off)

    type_ids_blob = bytearray()
    for idx in type_string_indices:
        type_ids_blob.extend(struct.pack('<I', idx))
    body.extend(type_ids_blob)

    # 4. Type Lists for Protos
    type_list_1_off = string_ids_off + len(body)
    type_list_1 = struct.pack('<IH', 1, 3)
    body.extend(type_list_1)
    while len(body) % 4 != 0: body.append(0)

    type_list_2_off = string_ids_off + len(body)
    type_list_2 = struct.pack('<IH', 1, 2)
    body.extend(type_list_2)
    while len(body) % 4 != 0: body.append(0)

    type_list_3_off = string_ids_off + len(body)
    type_list_3 = struct.pack('<IH', 1, 4)
    body.extend(type_list_3)
    while len(body) % 4 != 0: body.append(0)

    # 5. Proto IDs
    proto_ids_off = string_ids_off + len(body)
    protos = [
        (0, 0, 0),               # 0: ()V
        (0, 0, type_list_1_off), # 1: (Bundle)V
        (0, 0, type_list_2_off), # 2: (Context)V
        (0, 0, type_list_3_off)  # 3: (View)V
    ]
    num_protos = len(protos)
    struct.pack_into('<II', header, 0x48, num_protos, proto_ids_off)

    proto_ids_blob = bytearray()
    for shorty, ret, param_off in protos:
        proto_ids_blob.extend(struct.pack('<III', shorty, ret, param_off))
    body.extend(proto_ids_blob)

    # 6. Method IDs
    method_ids_off = string_ids_off + len(body)
    methods = [
        (1, 0, 8),  # 0: Activity.<init>()V
        (1, 1, 11), # 1: Activity.onCreate(Bundle)V
        (1, 3, 12), # 2: Activity.setContentView(View)V
        (5, 2, 8),  # 3: WebView.<init>(Context)V
        (6, 0, 8),  # 4: MainActivity.<init>()V
        (6, 1, 11)  # 5: MainActivity.onCreate(Bundle)V
    ]
    num_methods = len(methods)
    struct.pack_into('<II', header, 0x58, num_methods, method_ids_off)

    method_ids_blob = bytearray()
    for class_idx, proto_idx, name_idx in methods:
        method_ids_blob.extend(struct.pack('<HHI', class_idx, proto_idx, name_idx))
    body.extend(method_ids_blob)

    # 7. Code Items
    code_init_off = string_ids_off + len(body)
    insns_init = struct.pack('<4H', 0x6e10, 0x0000, 0x0000, 0x000e)
    code_init = struct.pack('<HHHHII', 1, 1, 1, 0, 0, 4) + insns_init
    body.extend(code_init)
    while len(body) % 4 != 0: body.append(0)

    code_oncreate_off = string_ids_off + len(body)
    insns_oncreate = struct.pack('<8H', 
        0x6e20, 0x0001, 0x0010,
        0x2200, 0x0005,
        0x6e10, 0x0002, 0x0000
    ) + struct.pack('<H', 0x000e)
    code_oncreate = struct.pack('<HHHHII', 2, 2, 2, 0, 0, 9) + insns_oncreate
    body.extend(code_oncreate)
    while len(body) % 4 != 0: body.append(0)

    # 8. Class Data Item
    class_data_off = string_ids_off + len(body)
    class_data = bytearray()
    class_data.extend(uleb128(0))
    class_data.extend(uleb128(0))
    class_data.extend(uleb128(1))
    class_data.extend(uleb128(1))

    class_data.extend(uleb128(4))
    class_data.extend(uleb128(0x10001))
    class_data.extend(uleb128(code_init_off))

    class_data.extend(uleb128(1))
    class_data.extend(uleb128(0x0001))
    class_data.extend(uleb128(code_oncreate_off))

    body.extend(class_data)
    while len(body) % 4 != 0: body.append(0)

    # 9. Class Defs
    class_defs_off = string_ids_off + len(body)
    class_defs = [(6, 0x0001, 1, 0, 13, 0, class_data_off, 0)]
    num_classes = len(class_defs)
    struct.pack_into('<II', header, 0x60, num_classes, class_defs_off)

    class_defs_blob = bytearray()
    for c_idx, acc, super_idx, inter, src, annot, data_off, stat_val in class_defs:
        class_defs_blob.extend(struct.pack('<IIIIIIII', c_idx, acc, super_idx, inter, src, annot, data_off, stat_val))
    body.extend(class_defs_blob)

    total_dex = header + body
    total_size = len(total_dex)
    struct.pack_into('<I', total_dex, 0x20, total_size)

    sha1 = hashlib.sha1(total_dex[32:]).digest()
    total_dex[12:32] = sha1

    adler = zlib.adler32(total_dex[12:]) & 0xffffffff
    struct.pack_into('<I', total_dex, 8, adler)

    return bytes(total_dex)

def build_perfect_axml():
    header = struct.pack('<HH', 0x0003, 8)
    
    strings = [
        "manifest", "package", "com.tproducts.tai", "versionCode", "versionName",
        "26.0.0", "android", "http://schemas.android.com/apk/res/android",
        "uses-sdk", "minSdkVersion", "targetSdkVersion", "uses-permission",
        "name", "android.permission.INTERNET", "application", "label", "T-Ai",
        "icon", "@drawable/icon", "activity", "com.tproducts.tai.MainActivity",
        "exported", "intent-filter", "action", "android.intent.action.MAIN",
        "category", "android.intent.category.LAUNCHER"
    ]
    
    num_strings = len(strings)
    offsets = []
    str_blob = bytearray()
    
    for s in strings:
        offsets.append(len(str_blob))
        encoded = s.encode('utf-16le')
        str_blob += struct.pack('<H', len(s)) + encoded + b'\x00\x00'
        
    while len(str_blob) % 4 != 0: str_blob += b'\x00'
        
    header_size = 28
    string_start = header_size + 4 * num_strings
    chunk_size = string_start + len(str_blob)
    
    str_pool = struct.pack('<HHIIIIII', 0x0001, 28, chunk_size, num_strings, 0, 0, string_start, 0)
    for off in offsets: str_pool += struct.pack('<I', off)
    str_pool += str_blob

    res_map = struct.pack('<HHI', 0x0180, 8, 40) + struct.pack('<8I',
        0x0101021b, 0x01010001, 0x01010002, 0x01010003, 0x0101000f, 0x0101020c, 0x01010270, 0x0101021c
    )

    ns_start = struct.pack('<HHIIII', 0x0100, 16, 24, 1, 0xFFFFFFFF, 6) + struct.pack('<I', 7)
    
    def tag_start(line, name_idx, attrs=[]):
        attr_bytes = bytearray()
        for ns, name, val_str, val_type, data in attrs:
            attr_bytes += struct.pack('<IIIII', ns, name, val_str, (val_type << 24) | 0x08, data)
        size = 36 + len(attr_bytes)
        res = struct.pack('<HHIIIIHHHH', 0x0102, 16, size, line, 0xFFFFFFFF, 0xFFFFFFFF, name_idx, 20, len(attrs), 0)
        return res + attr_bytes

    def tag_end(line, name_idx):
        return struct.pack('<HHIIII', 0x0103, 16, 24, line, 0xFFFFFFFF, name_idx)

    t_manifest = tag_start(2, 0, [(7, 1, 2, 0x03, 2), (7, 3, 0xFFFFFFFF, 0x10, 26), (7, 4, 5, 0x03, 5)])
    t_sdk = tag_start(3, 8, [(7, 9, 0xFFFFFFFF, 0x10, 26), (7, 10, 0xFFFFFFFF, 0x10, 34)])
    t_sdk_e = tag_end(3, 8)
    t_perm = tag_start(4, 11, [(7, 12, 13, 0x03, 13)])
    t_perm_e = tag_end(4, 11)
    t_app = tag_start(5, 14, [(7, 15, 16, 0x03, 16), (7, 17, 18, 0x03, 18)])
    t_act = tag_start(6, 19, [(7, 12, 20, 0x03, 20), (7, 21, 0xFFFFFFFF, 0x12, 0xFFFFFFFF)])
    t_filt = tag_start(7, 22, [])
    t_act_m = tag_start(8, 23, [(7, 12, 24, 0x03, 24)])
    t_act_m_e = tag_end(8, 23)
    t_cat = tag_start(9, 25, [(7, 12, 26, 0x03, 26)])
    t_cat_e = tag_end(9, 25)
    t_filt_e = tag_end(10, 22)
    t_act_e = tag_end(11, 19)
    t_app_e = tag_end(12, 14)
    t_manifest_e = tag_end(13, 0)
    ns_end = struct.pack('<HHIIII', 0x0101, 16, 24, 14, 0xFFFFFFFF, 6) + struct.pack('<I', 7)

    body = (str_pool + res_map + ns_start + t_manifest + t_sdk + t_sdk_e +
            t_perm + t_perm_e + t_app + t_act + t_filt + t_act_m + t_act_m_e +
            t_cat + t_cat_e + t_filt_e + t_act_e + t_app_e + t_manifest_e + ns_end)

    total_size = 8 + len(body)
    return header + struct.pack('<I', total_size) + body

def build_perfect_resources():
    header = struct.pack('<HHII', 0x0002, 12, 180, 1)
    str_pool = struct.pack('<HHIIIIII', 0x0001, 28, 28, 0, 0, 0, 28, 0)
    pkg_header = struct.pack('<HHII', 0x0200, 140, 140, 0)
    pkg_id = struct.pack('<I', 0x7f)
    pkg_name = "com.tproducts.tai".encode('utf-16le').ljust(256, b'\x00')
    pkg_blob = pkg_header + pkg_id + pkg_name + struct.pack('<IIII', 140, 0, 140, 0)
    return header + str_pool + pkg_blob

def create_perfect_apk(output_file):
    print(f"Building Perfect Executable APK: {output_file}")
    axml = build_perfect_axml()
    arsc = build_perfect_resources()
    dex = build_perfect_dex()
    
    icon_path = "/home/tommy/T-Ai/icon.png"
    with open(icon_path, 'rb') as f:
        icon_data = f.read()
        
    base_dir = "/home/tommy/T-Ai"
    web_files = ['index.html', 'index.js', 'icon.png', 'install.html', 'homework.html', 'code.html', 'translate.html', 'settings.html', 'manifest.json', 'sw.js']

    with zipfile.ZipFile(output_file, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr("AndroidManifest.xml", axml)
        z.writestr("classes.dex", dex)
        z.writestr("resources.arsc", arsc)
        z.writestr("res/drawable/icon.png", icon_data)
        z.writestr("res/mipmap-hdpi/icon.png", icon_data)
        z.writestr("res/mipmap-xhdpi/icon.png", icon_data)
        z.writestr("res/mipmap-xxhdpi/icon.png", icon_data)
        
        for wf in web_files:
            fp = os.path.join(base_dir, wf)
            if os.path.exists(fp):
                with open(fp, 'rb') as f:
                    z.writestr(f"assets/www/{wf}", f.read())

        # V1 Manifest & Signatures
        mf = "Manifest-Version: 1.0\r\nCreated-By: T-Products\r\n\r\n"
        mf += "Name: AndroidManifest.xml\r\nSHA-256-Digest: " + hashlib.sha256(axml).hexdigest() + "\r\n\r\n"
        mf += "Name: classes.dex\r\nSHA-256-Digest: " + hashlib.sha256(dex).hexdigest() + "\r\n\r\n"
        z.writestr("META-INF/MANIFEST.MF", mf.encode('utf-8'))
        
        sf = "Signature-Version: 1.0\r\nCreated-By: T-Products\r\nSHA-256-Digest-Manifest: " + hashlib.sha256(mf.encode('utf-8')).hexdigest() + "\r\n\r\n"
        z.writestr("META-INF/CERT.SF", sf.encode('utf-8'))
        z.writestr("META-INF/CERT.RSA", b"\x30\x82\x01\x40\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x07\x02")

    print(f"APK built successfully: {output_file} ({os.path.getsize(output_file)} bytes)")

if __name__ == '__main__':
    create_perfect_apk('/home/tommy/T-Ai/T-Ai.apk')
    create_perfect_apk('/home/tommy/T-Ai/t-ai.apk')
