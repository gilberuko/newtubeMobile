#!/usr/bin/env python3
"""Adapta el APK de TizenTube Cobalt (ya desarmado con apktool -s) a Tube OTTMTY TV.

Uso: patch_apk.py <carpeta_desarmada> <res_nuevos> <versionCode> <versionName> <script.js>
Falla (código 1) si algo no encaja, para no publicar un APK a medias.
"""
import os
import re
import shutil
import sys

OLD_PKG = "io.gh.reisxd.tizentube.cobalt"
NEW_PKG = "com.ottmty.tubetv"
LABEL = "Tube OTTMTY"
SCRIPT_URL = "http://localhost:8013/yt.js"
LOGIN = "com.ottmty.tube.panel.LoginActivity"
MAIN = "dev.cobalt.app.MainActivity"


def fail(msg):
    sys.exit("ERROR: " + msg)


PROVIDER = ('\n        <provider n1:authorities="%s.panelinit" n1:exported="false" '
            'n1:name="com.ottmty.tube.panel.PanelInitProvider"/>' % NEW_PKG)


def copy_script(dec, script):
    dst = os.path.join(dec, "assets", "ott_yt.js")
    shutil.copyfile(script, dst)
    if os.path.getsize(dst) < 100000:
        fail("el script de YouTube es demasiado chico")


def patch_manifest(dec, code, name):
    p = os.path.join(dec, "AndroidManifest.xml")
    s = open(p, encoding="utf-8").read()

    s = s.replace(OLD_PKG, NEW_PKG)
    if OLD_PKG in s:
        fail("quedó el paquete viejo")
    s, n = re.subn(r'n1:versionCode="\d+"', 'n1:versionCode="%s"' % code, s, count=1)
    if n != 1:
        fail("versionCode")
    s, n = re.subn(r'n1:versionName="[^"]*"', 'n1:versionName="%s"' % name, s, count=1)
    if n != 1:
        fail("versionName")
    if 'n1:label="TizenTube"' not in s:
        fail("etiqueta")
    s = s.replace('n1:label="TizenTube"', 'n1:label="%s"' % LABEL)

    # Sin instalador interno: la app ya no se actualiza sola ni baja APK.
    perm = '    <uses-permission n1:name="android.permission.REQUEST_INSTALL_PACKAGES"/>\n'
    if perm not in s:
        fail("permiso de instalación")
    s = s.replace(perm, "")

    # La actividad de Cobalt deja de ser la puerta: las entradas (icono, enlaces, "enviar a la TV")
    # pasan por el login y de ahí se reenvían a Cobalt.
    m = re.search(r'(<activity [^>]*n1:name="%s"[^>]*>)(.*?)(</activity>)' % re.escape(MAIN), s, re.S)
    if not m:
        fail("actividad principal")
    head, body, tail = m.group(1), m.group(2), m.group(3)
    filters = re.findall(r'\s*<intent-filter>.*?</intent-filter>', body, re.S)
    if len(filters) != 2:
        fail("se esperaban 2 intent-filter y hay %d" % len(filters))
    for f in filters:
        body = body.replace(f, "")
    if 'n1:exported="true"' not in head:
        fail("exported")
    head = head.replace('n1:exported="true"', 'n1:exported="false"')
    # Siempre horizontal (en celular se acomoda sola), como la TV.
    head = head.replace(' n1:launchMode="singleTask"', ' n1:launchMode="singleTask" n1:screenOrientation="sensorLandscape"', 1)
    if "sensorLandscape" not in head:
        fail("orientación de la actividad principal")
    s = s[:m.start()] + head + body + tail + s[m.end():]

    login = ('\n        <activity n1:configChanges="keyboard|keyboardHidden|navigation|orientation|screenLayout|screenSize|smallestScreenSize|uiMode"'
             ' n1:exported="true" n1:launchMode="singleTask" n1:name="%s" n1:screenOrientation="sensorLandscape" n1:theme="@android:style/Theme.DeviceDefault.NoActionBar">'
             % LOGIN + "".join(filters) + '\n        </activity>')
    i = s.index(tail, s.index(MAIN)) + len(tail)
    s = s[:i] + login + s[i:]
    if "</application>" not in s:
        fail("application")
    s = s.replace("</application>", PROVIDER.lstrip("\n") + "\n    </application>", 1)
    open(p, "w", encoding="utf-8").write(s)


def patch_yml(dec, code, name):
    p = os.path.join(dec, "apktool.yml")
    s = open(p, encoding="utf-8").read()
    s, a = re.subn(r'versionCode: \d+', 'versionCode: %s' % code, s)
    s, b = re.subn(r'versionName: \S+', 'versionName: %s' % name, s)
    if a != 1 or b != 1:
        fail("apktool.yml")
    open(p, "w", encoding="utf-8").write(s)


def copy_res(dec, new_res):
    n = 0
    for root, _, files in os.walk(new_res):
        for f in files:
            src = os.path.join(root, f)
            dst = os.path.join(dec, "res", os.path.relpath(src, new_res))
            if not os.path.isfile(dst):
                fail("no existe en el APK original: " + dst)
            shutil.copyfile(src, dst)
            n += 1
    if n != 10:
        fail("se esperaban 10 imágenes y se copiaron %d" % n)
    print("imagenes reemplazadas:", n)


def same_len(old, new):
    if len(old) != len(new):
        fail("longitud distinta: %r (%d) vs %r (%d)" % (old, len(old), new, len(new)))


def patch_lib(dec):
    p = os.path.join(dec, "lib", "armeabi-v7a", "libchrobalt.so")
    d = open(p, "rb").read()
    url_old = b"https://cdn.jsdelivr.net/npm/@foxreis/tizentube/dist/userScript.js"   # 66
    # Misma longitud: lo que sobra se rellena con un parámetro sin efecto en la dirección.
    def build(total, tail):
        base = SCRIPT_URL + "?p="
        fill = total - len(base) - len(tail)
        if fill < 1:
            fail("no cabe la dirección del script")
        return (base + "x" * fill + tail).encode()
    a_old = url_old + b"?v="             # 69: la app le agrega la versión
    a_new = build(len(a_old), "&v=")
    b_new = build(len(url_old), "")       # 66: prueba de acceso (HEAD) que hace el script inyectado
    same_len(a_old, a_new)
    same_len(url_old, b_new)
    ca = d.count(a_old)
    if ca != 1:
        fail("la dirección larga aparece %d veces" % ca)
    d = d.replace(a_old, a_new)
    cb = d.count(url_old)
    if cb != 1:
        fail("la dirección corta aparece %d veces" % cb)
    d = d.replace(url_old, b_new)
    if b"cdn.jsdelivr.net/npm/@foxreis" in d:
        fail("quedó la dirección vieja")
    # El aviso "no se pudo llegar al servidor" del script inyectado se anula (misma longitud): si el
    # script no carga simplemente no hay mejoras, sin diálogo de error al abrir.
    alert = b"h5vcc.tizentube.ShowAlertDialog('Error', errMsg)"
    if d.count(alert) != 2:
        fail("el aviso de error aparece %d veces" % d.count(alert))
    quiet = b"void 0"
    d = d.replace(alert, quiet + b" " * (len(alert) - len(quiet)))
    # Mensaje de error del script inyectado (misma longitud).
    for old, new in [(b"JSDelivr", b"Servidor"),
                     (b"TizenTube userscript", b"Tube OTTMTY script  ")]:
        same_len(old, new)
        d = d.replace(old, new)
    open(p, "wb").write(d)
    print("lib parcheada:", a_new.decode(), "|", b_new.decode())


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    dec, new_res, code, name, script = sys.argv[1:]
    patch_manifest(dec, code, name)
    copy_script(dec, script)
    patch_yml(dec, code, name)
    copy_res(dec, new_res)
    patch_lib(dec)
    print("OK")


if __name__ == "__main__":
    main()
