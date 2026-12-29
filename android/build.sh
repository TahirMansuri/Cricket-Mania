#!/bin/bash
# क्रिकेट मेनिया का APK बनाता है। Ubuntu पर एक बार:  sudo apt install aapt aapt2 apksigner zipalign dalvik-exchange android-sdk-platform-23 default-jdk
# Play Store की फ़ाइल (.aab) भी चाहिए तो पहले:  export UPLOAD_KEY=upload-key.jks KEYPASS=पासवर्ड
# चलाएँ:  ./build.sh key.jks पासवर्ड     (key.jks न हो तो नई बनती है; वही की हर अपडेट के लिए सँभालकर रखें)
set -e
cd "$(dirname "$0")"
KEY=$(realpath -m "${1:-test-key.jks}"); PASS=${2:-android}; JAR=${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}
rm -rf build && mkdir -p build/assets/www/vendor build/classes build/dex
cp ../*.js ../*.webp build/assets/www/ && cp vendor/* build/assets/www/vendor/
python3 - <<'P'
import re
s=open('../index.html').read()
def r(p,b):
    global s
    s,n=re.subn(p,lambda m:b,s); assert n==1,p
R={'devanagari':'U+0900-097F,U+1CD0-1CF9,U+200C-200D,U+20A8,U+20B9,U+20F0,U+25CC,U+A830-A839,U+A8E0-A8FF','latin-ext':'U+0100-02BA,U+1E00-1E9F,U+1EF2-1EFF','latin':'U+0000-00FF,U+2000-206F,U+20AC,U+2191,U+2193,U+2212,U+2215'}
f=''.join("@font-face{font-family:'Baloo 2';font-weight:400 800;src:url(vendor/baloo-2-%s-wght-normal.woff2) format('woff2');unicode-range:%s}@font-face{font-family:Kalam;font-weight:700;src:url(vendor/kalam-%s-700-normal.woff2) format('woff2');unicode-range:%s}"%(k,v,k,v) for k,v in R.items())
r(r'<link rel="stylesheet" href="https://fonts\.googleapis[^>]*>','<style>'+f+'</style><script>window.APP=1</script>')
r(r'https://cdn\.jsdelivr\.net/npm/three@0\.160\.0/build/three\.min\.js','vendor/three.min.js')
# सिर्फ़ वेबसाइट के काम के टैग: लिंक का प्रीव्यू, होम स्क्रीन आइकन, manifest
s=re.sub(r'<link rel="(?:canonical|manifest|icon|apple-touch-icon)"[^>]*>|<meta (?:property="og:|name="twitter:)[^>]*>','',s)
r(r'(?<=<a id="apk" )href="[^"]*"','')  # ऐप के अंदर ऐप का डाउनलोड नहीं
assert not re.search(r'(src|href)="https?:',s)
open('build/assets/www/index.html','w').write(s)
P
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
