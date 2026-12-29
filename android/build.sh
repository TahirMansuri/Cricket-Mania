#!/bin/bash
# क्रिकेट मेनिया का APK बनाता है। Ubuntu पर एक बार:  sudo apt install aapt aapt2 apksigner zipalign dalvik-exchange android-sdk-platform-23 default-jdk
# Play Store की फ़ाइल (.aab) भी चाहिए तो पहले:  export UPLOAD_KEY=upload-key.jks KEYPASS=पासवर्ड
# चलाएँ:  ./build.sh key.jks पासवर्ड     (key.jks न हो तो नई बनती है; वही की हर अपडेट के लिए सँभालकर रखें)
set -e
cd "$(dirname "$0")"
KEY=$(realpath -m "${1:-test-key.jks}"); PASS=${2:-android}; JAR=${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}
rm -rf build && mkdir -p build/assets/www build/classes build/dex
python3 ../app/bundle.py
cp ../*.js ../*.webp ../app/list.txt build/assets/www/ && cp -r ../app/vendor build/assets/www/ && cp ../app/index.txt build/assets/www/index.html
aapt package -f -m -J build -M AndroidManifest.xml -S res -I "$JAR"
mkdir -p build/stubs && javac -nowarn -Xlint:-options --release 8 -d build/stubs $(find stubs -name '*.java')   # सिर्फ़ कंपाइल के लिए, ऐप में नहीं जाते
javac -nowarn -Xlint:-options --release 8 -cp "$JAR:build/stubs" -d build/classes $(find java build -name '*.java')
dalvik-exchange --dex --min-sdk-version=24 --output=build/dex/classes.dex build/classes
aapt package -f -M AndroidManifest.xml -S res -A build/assets -I "$JAR" -0 arsc -0 woff2 -0 webp -F build/raw.apk build/dex
zipalign -f -p 4 build/raw.apk build/aligned.apk
[ -f "$KEY" ] || keytool -genkeypair -keystore "$KEY" -storepass "$PASS" -keypass "$PASS" -alias cricket -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Tahir Husen Najir Mansuri" >/dev/null 2>&1
apksigner sign --ks "$KEY" --ks-pass "pass:$PASS" --ks-key-alias cricket --min-sdk-version 24 --out build/cricket-mania.apk build/aligned.apk
apksigner verify --verbose --min-sdk-version 24 build/cricket-mania.apk | head -5
ls -la build/cricket-mania.apk
[ -z "$UPLOAD_KEY" ] || python3 aab.py build/cricket-mania.aab "$UPLOAD_KEY" upload
