#!/usr/bin/env python3
"""Adapta el userScript.js de TizenTube (npm @foxreis/tizentube) a la marca Tube OTTMTY.

Uso: patch_userscript.py <entrada.js> <salida.js>
 - Apaga el actualizador (revisión al iniciar, menú y botón de buscar actualizaciones).
 - Quita del menú los apartados de apoyo / redes del autor original.
 - Cambia los textos visibles que dicen TizenTube / Cobalt por "Tube OTTMTY".
Falla (código 1) si alguna regla estructural ya no encaja, para no publicar un script a medias.
"""
import re
import sys

BRAND = "Tube OTTMTY"

OTT_JS = r"""(function(){var B="http://localhost:8013",A=window.__ott={ok:!1,user:"",exp:""},last=0;
function load(){try{fetch(B+"/account").then(function(r){return r.json()}).then(function(d){A.ok=!!(d&&d.ok);A.user=d.user||"";A.exp=d.expires||""}).catch(function(){})}catch(e){}}
load();setInterval(load,6e4);
window.__ottKeep=function(it){try{var r=it&&it.settingCategoryCollectionRenderer;if(!r)return!0;var t=JSON.stringify([r.categoryId,r.title||(r.items||[]).slice(0,1)]);return!/premium|membres|membership|compras|purchases|achats|mitglied|assinatura|abonn/i.test(t)}catch(e){return!0}};
function act(id,title,sum,action){return{settingActionRenderer:{title:{runs:[{text:title}]},serviceEndpoint:{customAction:{action:action,parameters:[]}},summary:{runs:[{text:sum}]},trackingParams:"null",actionLabel:{runs:[{text:title}]},itemId:id,thumbnail:{thumbnails:[{url:"https://www.gstatic.com/ytlr/img/parent_code.png"}]}}}}
window.__ottCat=function(){load();var u=A.ok?"Cuenta: "+A.user:"Cuenta no disponible",v=A.ok&&A.exp?"Vence: "+A.exp:"Abre la app desde el inicio para ver tu cuenta";return{settingCategoryCollectionRenderer:{items:[act("ott_account",u,v,"OTT_INFO"),act("ott_logout","Cerrar sesión","Cierra la cuenta ligada al panel en este dispositivo","OTT_LOGOUT")],categoryId:"ottmty_account",focused:!1,trackingParams:"null",title:{runs:[{text:"Cuenta OTTMTY"}]}}}};
window.__ottInfo=function(T){T("Tube OTTMTY",A.ok?("Cuenta: "+A.user+(A.exp?" · Vence: "+A.exp:"")):"Cuenta no disponible")};
window.__ottLogout=function(T){var n=Date.now();if(n-last<6e3){last=0;try{fetch(B+"/logout",{method:"POST"})}catch(e){}}else{last=n;T("Tube OTTMTY","Pulsa otra vez Cerrar sesión para confirmar")}};
})();
"""


def must_replace(s, old, new, count=1, label=""):
    n = s.count(old)
    if n != count:
        sys.exit("REGLA NO ENCAJA (%s): se esperaban %d coincidencias y hay %d\n  %s" % (label, count, n, old[:120]))
    return s.replace(old, new)


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    size_in = len(s)

    # 1) Actualizador apagado: la función de revisión no hace nada (arranque y botón manual).
    s = must_replace(s, 'function ro(e){var t=window.h5vcc.tizentube.GetVersion()',
                     'function ro(e){return;var t=window.h5vcc.tizentube.GetVersion()', label="ro()")
    # Opción "buscar al iniciar" desactivada por defecto.
    s = must_replace(s, 'enableUpdater:!0,', 'enableUpdater:!1,', label="enableUpdater")
    # Menú "Actualizador" fuera del menú de ajustes.
    s = must_replace(s, 'window.h5vcc&&window.h5vcc.tizentube?{name:ga("settings.options.updater.title")',
                     '!1?{name:ga("settings.options.updater.title")', label="menu updater")

    # 2) Apartados de apoyo al autor y redes sociales: fuera del menú (el ciclo salta los nulos).
    s = must_replace(s, 'r=[{name:ga("settings.supportTT.title")', 'r=[null&&{name:ga("settings.supportTT.title")', label="supportTT")
    s = must_replace(s, ',{name:ga("settings.options.socialMedia.title")', ',null&&{name:ga("settings.options.socialMedia.title")', label="socialMedia")

    # 2b) Fuera lo de YouTube Premium / membresías; en su lugar, la cuenta del panel y Cerrar sesión.
    s = must_replace(s, 'e.items.unshift(o)}(e)',
                     'e.items=e.items.filter(window.__ottKeep),e.items.unshift(o),e.items.unshift(window.__ottCat())}(e)', label="settings categories")
    s = must_replace(s, 'case"CHECK_FOR_UPDATES":ro(!0);break;',
                     'case"CHECK_FOR_UPDATES":ro(!0);break;case"OTT_LOGOUT":window.__ottLogout(Va);break;case"OTT_INFO":window.__ottInfo(Va);break;', label="acciones")
    s = OTT_JS + s

    # 3) Mensaje de bienvenida del autor apagado por defecto.
    s = must_replace(s, 'showWelcomeToast:!0,', 'showWelcomeToast:!1,', label="welcome")

    # 4) Textos visibles. "Made by ..." se sustituye completo.
    s, n_made = re.subn(r'madeByText:"[^"]*"', 'madeByText:"%s"' % BRAND, s)
    # "TizenTube Cobalt" primero; luego "TizenTube" suelto. No se tocan identificadores
    # (withTizenTube, tizentube_category, h5vcc.tizentube...) ni URLs (/TizenTube, TizenTubeCobalt).
    s, n_a = re.subn(r'(?<![A-Za-z0-9_./])TizenTube Cobalt(?![A-Za-z0-9_])', BRAND, s)
    s, n_b = re.subn(r'(?<![A-Za-z0-9_./])TizenTube(?![A-Za-z0-9_])', BRAND, s)
    s, n_c = re.subn(r'(?<![A-Za-z0-9_./])TT(?= (?:Welcome|Settings))', 'OTTMTY', s)

    # Comprobaciones: no debe quedar el nombre en textos ni identificadores rotos.
    left = [m.start() for m in re.finditer(r'(?<![A-Za-z0-9_./])TizenTube(?![A-Za-z0-9_])', s)]
    if left:
        sys.exit("Quedan %d TizenTube sin cambiar" % len(left))
    for bad in ("withTube OTTMTY", "Tube OTTMTYCobalt", "/Tube OTTMTY"):
        if bad in s:
            sys.exit("Se rompió un identificador: " + bad)
    for must in ("player.withTizenTube", 'withTizenTube:', "tizentube_category", "h5vcc.tizentube"):
        if must not in s:
            sys.exit("Falta un identificador que debía quedar intacto: " + must)

    open(dst, "w", encoding="utf-8").write(s)
    print("entrada %d, salida %d caracteres; madeBy=%d, 'TizenTube Cobalt'=%d, 'TizenTube'=%d, 'TT'=%d" % (size_in, len(s), n_made, n_a, n_b, n_c))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
