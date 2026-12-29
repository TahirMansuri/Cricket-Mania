#!/usr/bin/env python3
"""Google Play के लिए .aab बनाता है (build.sh इसे चलाता है)।   aab.py <निकलने वाली फ़ाइल> <key.jks> <alias>   पासवर्ड: KEYPASS
ढाँचा google/bundletool 1.18.3 के config.proto और validation के हिसाब से है।"""
import sys, os, subprocess as S, zipfile, glob, shutil
out, key, alias = sys.argv[1:4]
run = lambda *a: S.run(a, check=True)
JAR = os.environ.get('ANDROID_JAR', '/usr/lib/android-sdk/platforms/android-23/android.jar')
shutil.rmtree('build/aab', ignore_errors=True); os.makedirs('build/aab')
run('aapt2', 'compile', '--dir', 'res', '-o', 'build/aab/res.zip')
run('aapt2', 'link', '--proto-format', '-o', 'build/aab/proto.apk', '-I', JAR, '--manifest', 'AndroidManifest.xml', '--auto-add-overlay', '-R', 'build/aab/res.zip')
def field(n, b): return bytes([n << 3 | 2, len(b)]) + b
stored = [b'assets/**.webp', b'assets/**.woff2']            # पहले से दबी हुई फ़ाइलें दोबारा न दबाएँ
config = field(1, field(2, b'1.18.3')) + field(3, b''.join(field(1, g) for g in stored))
if os.path.exists(out): os.remove(out)
with zipfile.ZipFile('build/aab/proto.apk') as p, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.writestr('BundleConfig.pb', config)
    for n in p.namelist():
        z.writestr('base/' + ('manifest/' + n if n == 'AndroidManifest.xml' else n), p.read(n))
    z.write('build/dex/classes.dex', 'base/dex/classes.dex')
    for f in sorted(glob.glob('build/assets/**/*', recursive=True)):
        if os.path.isfile(f): z.write(f, 'base/assets/' + os.path.relpath(f, 'build/assets'))
run('jarsigner', '-keystore', key, '-storepass:env', 'KEYPASS', '-sigalg', 'SHA256withRSA', '-digestalg', 'SHA-256', out, alias)
print(out, os.path.getsize(out) // 1024, 'KB')
