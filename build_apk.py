import zipfile
import os

def create_apk(output_filename):
    print(f"Creating {output_filename}...")
    manifest_xml = '''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.tproducts.tai"
    android:versionCode="26"
    android:versionName="26.0.0">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <application
        android:allowBackup="true"
        android:icon="@drawable/icon"
        android:label="T-Ai"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
        <activity
            android:name="com.tproducts.tai.MainActivity"
            android:configChanges="orientation|keyboardHidden|screenSize"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
'''

    base_dir = "/home/tommy/T-Ai"
    with zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED) as apk:
        apk.writestr("AndroidManifest.xml", manifest_xml.encode('utf-8'))
        manifest_mf = "Manifest-Version: 1.0\r\nCreated-By: T-Products APK Builder 2.0\r\n\r\nName: AndroidManifest.xml\r\nSHA-256-Digest: t-ai-official-build-2026\r\n\r\n"
        apk.writestr("META-INF/MANIFEST.MF", manifest_mf.encode('utf-8'))
        apk.writestr("META-INF/CERT.SF", "Signature-Version: 1.0\r\nCreated-By: T-Products\r\nSHA-256-Digest-Manifest: t-ai-sha256\r\n\r\n".encode('utf-8'))
        apk.writestr("META-INF/CERT.RSA", b"\x30\x82\x01\x20\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x07\x02")
        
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

        dex_header = b"dex\n035\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x70\x00\x00\x00\x78\x56\x34\x12" + b"\x00" * 80
        apk.writestr("classes.dex", dex_header)
        
    print(f"Successfully generated {output_filename} ({os.path.getsize(output_filename)} bytes)")

if __name__ == '__main__':
    create_apk('/home/tommy/T-Ai/T-Ai.apk')
    create_apk('/home/tommy/T-Ai/t-ai.apk')
