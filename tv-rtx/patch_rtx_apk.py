#!/usr/bin/env python3
"""Convierte el YT.apk (base RTX, ya desarmado con apktool completo) en Tube OTTMTY TV.

Uso: patch_rtx_apk.py <carpeta_desarmada> <res_nuevos> <versionCode> <versionName> <script_url_corta>
Quita todo el login/panel de RTX, pone el login de OTTMTY, el nombre, el icono y el paquete.
Falla (código 1) si algo no encaja, para no publicar un APK a medias.
"""
import glob
import os
import re
import shutil
import sys

OLD_PKG = "io.gh.reisxd.tizentube.cobalt"
NEW_PKG = "com.ottmty.tubetv"
LABEL = "Tube OTTMTY"
LOGIN = "com.ottmty.tube.panel.LoginActivity"
MAIN = "dev.cobalt.app.MainActivity"
SPLASH = "com.rgvip.code.SplashLoginActivity"

PROVIDER = ('<provider android:authorities="%s.panelinit" android:exported="false" '
            'android:name="com.ottmty.tube.panel.PanelInitProvider"/>' % NEW_PKG)


def fail(msg):
    sys.exit("ERROR: " + msg)


def same_len(old, new):
    if len(old) != len(new):
        fail("longitud distinta: %r (%d) vs %r (%d)" % (old, len(old), new, len(new)))


# ---------------------------------------------------------------- recursos rotos de apktool
def fix_resources(dec):
    """apktool deja 3 recursos 'falsos' (valor false) que no compilan; se sustituyen por archivos reales."""
    vals = os.path.join(dec, "res", "values")
    for name in ("interpolators.xml", "layouts.xml"):
        p = os.path.join(vals, name)
        if os.path.isfile(p):
            os.remove(p)
    os.makedirs(os.path.join(dec, "res", "interpolator"), exist_ok=True)
    with open(os.path.join(dec, "res", "interpolator", "btn_checkbox_checked_mtrl_animation_interpolator_0.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                '<pathInterpolator xmlns:android="http://schemas.android.com/apk/res/android" '
                'android:controlX1="0.4" android:controlY1="0" android:controlX2="0.2" android:controlY2="1"/>\n')
    for n in ("lb_media_list_header", "lb_picker"):
        p = os.path.join(dec, "res", "layout", n + ".xml")
        if not os.path.isfile(p):
            with open(p, "w") as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                        '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android" '
                        'android:layout_width="wrap_content" android:layout_height="wrap_content"/>\n')


# ---------------------------------------------------------------- manifiesto
def patch_manifest(dec):
    p = os.path.join(dec, "AndroidManifest.xml")
    s = open(p, encoding="utf-8").read()

    s = s.replace(OLD_PKG, NEW_PKG)
    if OLD_PKG in s:
        fail("quedó el paquete viejo")

    # Sin instalador interno: la app no se actualiza sola ni baja APK.
    perm = '<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES"/>'
    if perm not in s:
        fail("permiso de instalación")
    s = s.replace("    " + perm + "\n", "")

    if 'android:label="@string/app_name"' not in s:
        fail("etiqueta")
    s = s.replace('android:label="@string/app_name"', 'android:label="%s"' % LABEL)

    # Actividades de RTX: la de entrada se cambia por el login de OTTMTY (con los mismos filtros de entrada)
    # y las otras dos (login por código y splash) desaparecen.
    m = re.search(r'<activity [^>]*android:name="%s"[^>]*>(.*?)</activity>' % re.escape(SPLASH), s, re.S)
    if not m:
        fail("actividad de entrada de RTX")
    filters = re.findall(r'\s*<intent-filter>.*?</intent-filter>', m.group(1), re.S)
    if len(filters) != 2:
        fail("se esperaban 2 intent-filter y hay %d" % len(filters))
    login = ('<activity android:configChanges="keyboard|keyboardHidden|navigation|orientation|screenLayout|screenSize|smallestScreenSize|uiMode"'
             ' android:exported="true" android:launchMode="singleTask" android:name="%s" android:screenOrientation="sensorLandscape"'
             ' android:theme="@android:style/Theme.DeviceDefault.NoActionBar">' % LOGIN
             + "".join(filters) + '\n        </activity>')
    s = s[:m.start()] + login + s[m.end():]
    for rtx in ("com.rtx.loginuix.activity.login.login_no_limit", "com.rtx.loginuix.activity.splash"):
        s, n = re.subn(r'\n\s*<activity [^>]*android:name="%s"[^>]*/>' % re.escape(rtx), "", s)
        if n != 1:
            fail("actividad de RTX no encontrada: " + rtx)

    # La actividad de Cobalt deja de ser pública: se entra siempre por el login.
    m = re.search(r'<activity [^>]*android:name="%s"[^>]*/>' % re.escape(MAIN), s)
    if not m or 'android:exported="true"' not in m.group(0):
        fail("actividad principal")
    s = s[:m.start()] + m.group(0).replace('android:exported="true"', 'android:exported="false"') + s[m.end():]

    if "</application>" not in s:
        fail("application")
    s = s.replace("</application>", "    " + PROVIDER + "\n    </application>", 1)

    if re.search(r'rtx|rgvip|reisxd', s, re.I):
        fail("quedó algo de RTX en el manifiesto")
    open(p, "w", encoding="utf-8").write(s)


def patch_yml(dec, code, name):
    p = os.path.join(dec, "apktool.yml")
    s = open(p, encoding="utf-8").read()
    s, a = re.subn(r'versionCode: \d+', 'versionCode: %s' % code, s)
    s, b = re.subn(r'versionName: \S+', 'versionName: %s' % name, s)
    if a != 1 or b != 1:
        fail("apktool.yml")
    open(p, "w", encoding="utf-8").write(s)


# ---------------------------------------------------------------- textos, recursos, RTX fuera
def patch_strings(dec):
    n = 0
    for p in glob.glob(os.path.join(dec, "res", "values*", "strings.xml")):
        s = open(p, encoding="utf-8").read()
        s2, k = re.subn(r'(<string name="app_name">)[^<]*(</string>)', r'\g<1>%s\g<2>' % LABEL, s)
        if k:
            open(p, "w", encoding="utf-8").write(s2)
            n += k
    if n < 1:
        fail("app_name no encontrado")


def remove_rtx(dec):
    # Código de RTX (login por código, red, rust, utilidades): fuera por completo.
    for d in ("com/rtx", "com/rgvip"):
        p = os.path.join(dec, "smali", d)
        if not os.path.isdir(p):
            fail("no existe " + p)
        shutil.rmtree(p)
    # Nadie más debe referenciarlo.
    for root, _, files in os.walk(os.path.join(dec, "smali")):
        for f in files:
            if f.endswith(".smali"):
                t = open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
                if "Lcom/rtx/" in t or "Lcom/rgvip/" in t:
                    fail("referencia a RTX en " + os.path.join(root, f))
    # Bibliotecas nativas de RTX (el motor de YouTube no depende de ellas) y su video de entrada.
    gone = 0
    for lib in glob.glob(os.path.join(dec, "lib", "*", "librtxrust.so")) + glob.glob(os.path.join(dec, "lib", "*", "libnative.so")):
        os.remove(lib)
        gone += 1
    if gone != 4:
        fail("se esperaban 4 bibliotecas de RTX y se quitaron %d" % gone)
    intro = os.path.join(dec, "assets", "intro.mp4")
    if os.path.isfile(intro):
        os.remove(intro)
    # apktool.yml lista esas bibliotecas como "sin comprimir": fuera del listado.
    p = os.path.join(dec, "apktool.yml")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r'- lib/[^/\n]+/(librtxrust|libnative)\.so\n', "", s)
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
    if n != 15:
        fail("se esperaban 15 imágenes y se copiaron %d" % n)
    # Los iconos adaptables de RTX (otro dibujo) fuera: queda el icono de OTTMTY en todas las versiones.
    for x in glob.glob(os.path.join(dec, "res", "mipmap-anydpi-v26", "launcher_icon_ic*.xml")):
        os.remove(x)
    print("imagenes reemplazadas:", n)


# ---------------------------------------------------------------- biblioteca nativa
def patch_libs(dec, script_url):
    """Dirección del script (jsDelivr, la única que el motor deja pasar) y lista de hosts permitidos."""
    old = b"https://cdn.jsdelivr.net/npm/@00sanoj00/rtxtube/dist/userScript.js?ver="
    host_old = b" sponsor.ajay.app dearrow-thumb.ajay.app cdn.jsdelivr.net api.github.com tizentube.6513006.xyz "
    host_new = b" sponsor.ajay.app dearrow-thumb.ajay.app cdn.jsdelivr.net api.github.com http://localhost:8013 "
    same_len(host_old, host_new)
    new = script_url.encode()
    same_len(old, new)   # el motor puede traer la longitud fija: debe medir exactamente lo mismo
    libs = glob.glob(os.path.join(dec, "lib", "*", "libcobalt.so"))
    if len(libs) != 2:
        fail("se esperaban 2 libcobalt.so y hay %d" % len(libs))
    for p in libs:
        d = open(p, "rb").read()
        if d.count(old + b"\x00") != 1:
            fail("%s: la dirección del script aparece %d veces" % (p, d.count(old)))
        d = d.replace(old, new)
        if d.count(host_old) != 1:
            fail("%s: la lista de hosts aparece %d veces" % (p, d.count(host_old)))
        d = d.replace(host_old, host_new)
        if b"rtxtube" in d or b"tizentube.6513006" in d:
            fail(p + ": quedó una dirección de RTX")
        open(p, "wb").write(d)
        print("lib parcheada:", p)


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    dec, new_res, code, name, script_url = sys.argv[1:]
    fix_resources(dec)
    patch_manifest(dec)
    patch_yml(dec, code, name)
    patch_strings(dec)
    remove_rtx(dec)
    copy_res(dec, new_res)
    patch_libs(dec, script_url)
    print("OK")


if __name__ == "__main__":
    main()
