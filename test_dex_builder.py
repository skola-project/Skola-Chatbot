import struct
import zlib
import hashlib
import os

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
    # Strings list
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
    struct.pack_into('<I', header, 0x24, 0x70) # header_size
    struct.pack_into('<I', header, 0x28, 0x12345678) # endian_tag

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
    # Proto 0: ()V (no params)
    # Proto 1: (Landroid/os/Bundle;)V -> type list [4] (index in types: 3)
    # Proto 2: (Landroid/content/Context;)V -> type list [3] (index in types: 2)
    # Proto 3: (Landroid/view/View;)V -> type list [5] (index in types: 4)
    # Proto 4: (Ljava/lang/String;)V -> type list [String] (index in types: 0 for V or String)

    # Type list 1: size=1, type_idx=3 (Landroid/os/Bundle;)
    type_list_1_off = string_ids_off + len(body)
    type_list_1 = struct.pack('<IH', 1, 3)
    body.extend(type_list_1)
    while len(body) % 4 != 0: body.append(0)

    # Type list 2: size=1, type_idx=2 (Landroid/content/Context;)
    type_list_2_off = string_ids_off + len(body)
    type_list_2 = struct.pack('<IH', 1, 2)
    body.extend(type_list_2)
    while len(body) % 4 != 0: body.append(0)

    # Type list 3: size=1, type_idx=4 (Landroid/view/View;)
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
    # Code item 0: MainActivity.<init>()V
    code_init_off = string_ids_off + len(body)
    insns_init = struct.pack('<4H', 0x6e10, 0x0000, 0x0000, 0x000e) # invoke-super {v0}, Activity.<init>(); return-void
    code_init = struct.pack('<HHHHII', 1, 1, 1, 0, 0, 4) + insns_init
    body.extend(code_init)
    while len(body) % 4 != 0: body.append(0)

    # Code item 1: MainActivity.onCreate(Bundle)V
    code_oncreate_off = string_ids_off + len(body)
    insns_oncreate = struct.pack('<8H', 
        0x6e20, 0x0001, 0x0010, # invoke-super {v0, v1}, Activity.onCreate
        0x2200, 0x0005,        # new-instance v0, WebView
        0x6e10, 0x0002, 0x0000  # invoke-virtual {v0}, setContentView
    ) + struct.pack('<H', 0x000e) # return-void
    code_oncreate = struct.pack('<HHHHII', 2, 2, 2, 0, 0, 8) + insns_oncreate
    body.extend(code_oncreate)
    while len(body) % 4 != 0: body.append(0)

    # 8. Class Data Item for MainActivity
    class_data_off = string_ids_off + len(body)
    class_data = bytearray()
    class_data.extend(uleb128(0)) # static_fields_size
    class_data.extend(uleb128(0)) # instance_fields_size
    class_data.extend(uleb128(1)) # direct_methods_size (init)
    class_data.extend(uleb128(1)) # virtual_methods_size (onCreate)

    # Direct method: MainActivity.<init> (method_idx=4, access_flags=0x10001, code_off=code_init_off)
    class_data.extend(uleb128(4)) # method_idx_diff
    class_data.extend(uleb128(0x10001)) # access_flags (public constructor)
    class_data.extend(uleb128(code_init_off)) # code_off

    # Virtual method: MainActivity.onCreate (method_idx=5, diff=1, access_flags=0x0001, code_off=code_oncreate_off)
    class_data.extend(uleb128(1)) # method_idx_diff
    class_data.extend(uleb128(0x0001)) # access_flags (public)
    class_data.extend(uleb128(code_oncreate_off)) # code_off

    body.extend(class_data)
    while len(body) % 4 != 0: body.append(0)

    # 9. Class Defs
    class_defs_off = string_ids_off + len(body)
    # class_idx=6 (Lcom/tproducts/tai/MainActivity;), access_flags=0x0001, superclass_idx=1 (Landroid/app/Activity;)
    class_defs = [(6, 0x0001, 1, 0, 13, 0, class_data_off, 0)]
    num_classes = len(class_defs)
    struct.pack_into('<II', header, 0x60, num_classes, class_defs_off)

    class_defs_blob = bytearray()
    for c_idx, acc, super_idx, inter, src, annot, data_off, stat_val in class_defs:
        class_defs_blob.extend(struct.pack('<IIIIIIII', c_idx, acc, super_idx, inter, src, annot, data_off, stat_val))
    body.extend(class_defs_blob)

    # Calculate total size & checksums
    total_dex = header + body
    total_size = len(total_dex)
    struct.pack_into('<I', total_dex, 0x20, total_size)

    sha1 = hashlib.sha1(total_dex[32:]).digest()
    total_dex[12:32] = sha1

    adler = zlib.adler32(total_dex[12:]) & 0xffffffff
    struct.pack_into('<I', total_dex, 8, adler)

    return bytes(total_dex)

if __name__ == '__main__':
    dex = build_perfect_dex()
    print(f"DEX built successfully! Size: {len(dex)} bytes")
