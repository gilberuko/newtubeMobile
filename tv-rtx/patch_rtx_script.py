#!/usr/bin/env python3
"""Adapta el userScript.js de @00sanoj00/rtxtube (el que ya usa la base RTX) a Tube OTTMTY.

Uso: patch_rtx_script.py <entrada.js> <salida.js>
 - Quita de Ajustes lo de YouTube Premium / membresías y pone primero "Cuenta OTTMTY"
   (usuario, vencimiento y Cerrar sesión).
 - Apaga el instalador de actualizaciones y el mensaje de bienvenida del autor.
 - Cambia los textos visibles del autor por "Tube OTTMTY".
Falla (código 1) si alguna regla estructural ya no encaja, para no publicar un script a medias.
"""
import importlib.util
import os
import re
import sys

BRAND = "Tube OTTMTY"

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pu", os.path.join(here, "..", "tv-cobalt", "patch_userscript.py"))
pu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pu)

# Todo el bloque va protegido: si algo falla, el script original sigue funcionando.
APPLY_JS = r"""
window.__ottKeep=function(it){try{var R=/premium|membres|membership|compras|purchases|achats|mitglied|assinatura|abonn/i,r=it&&it.settingCategoryCollectionRenderer;if(r)return!R.test(JSON.stringify([r.categoryId,r.title||null,(r.items||[]).slice(0,1)]));return!R.test(JSON.stringify(it))}catch(e){return!0}};
window.__ottApply=function(h,b){try{if(Array.isArray(h.items)){var k=h.items.filter(window.__ottKeep);h.items.length=0;for(var i=0;i<k.length;i++)h.items.push(k[i]);h.items.unshift(b);h.items.unshift(window.__ottCat());return}}catch(e){}h.items.unshift(b)};
"""


def must_replace(s, old, new, count=1, label=""):
    n = s.count(old)
    if n != count:
        sys.exit("REGLA NO ENCAJA (%s): se esperaban %d coincidencias y hay %d\n  %s" % (label, count, n, old[:120]))
    return s.replace(old, new)


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    size_in = len(s)

    # 1) Ajustes: filtro de Premium/membresías y cuenta del panel arriba de todo.
    s = must_replace(s, "h.items.unshift(b)", "window.__ottApply(h,b)", label="categorias de ajustes")
    s = must_replace(s, 'case"UPDATE_REMIND_LATER":',
                     'case"OTT_LOGOUT":window.__ottLogout(Ca);break;case"OTT_INFO":window.__ottInfo(Ca);break;case"UPDATE_REMIND_LATER":',
                     label="acciones")
    # 2) Sin instalador interno de APK (la app no se actualiza sola).
    s = must_replace(s, 'case"UPDATE_DOWNLOAD":window.h5vcc.tizentube.InstallAppFromURL(t),Ca("TizenTube Update","Downloading update, please wait...");break;',
                     'case"UPDATE_DOWNLOAD":break;', label="UPDATE_DOWNLOAD")
    s = must_replace(s, "enableUpdater:!0,", "enableUpdater:!1,", label="enableUpdater")
    s = must_replace(s, "showWelcomeToast:!0,", "showWelcomeToast:!1,", label="welcome")
    s = pu.OTT_JS + APPLY_JS + s

    # 3) Textos visibles del autor.
    s, n_made = re.subn(r'madeByText:"[^"]*"', 'madeByText:"%s"' % BRAND, s)
    s, n_title = re.subn(r'ttSettings:\{title:"[^"]*"', 'ttSettings:{title:"%s"' % BRAND, s)
    s, n_cob = re.subn(r'Youtube Cobalt', BRAND, s)
    s, n_tt = re.subn(r'(?<![A-Za-z0-9_./])TizenTube(?![A-Za-z0-9_])', BRAND, s)
    s = s.replace("For a premium experience (v 1.0.8) ❤️ [rv4]", BRAND)

    for bad in ("withTube OTTMTY", "Tube OTTMTYCobalt", "/Tube OTTMTY"):
        if bad in s:
            sys.exit("Se rompió un identificador: " + bad)
    for must in ("tizentube_category", "h5vcc.tizentube", "window.__ottApply(h,b)"):
        if must not in s:
            sys.exit("Falta algo que debía quedar: " + must)
    if "premium experience" in s:
        sys.exit("quedó el texto de RTX")

    open(dst, "w", encoding="utf-8").write(s)
    print("entrada %d, salida %d; madeBy=%d titulo=%d cobalt=%d tizentube=%d" % (size_in, len(s), n_made, n_title, n_cob, n_tt))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
