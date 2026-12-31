#!/usr/bin/env python3
"""Convierte los articulos en markdown a un sitio estatico de HTML.

Sin dependencias salvo `markdown` de Python. Sin JavaScript. Sin fuentes externas.
Uso:  python3 construye.py
"""
import html
import os
from urllib.parse import quote as _quote
import glob
import re
import markdown

AQUI = os.path.dirname(os.path.abspath(__file__))
ARTICULOS = os.path.join(AQUI, "articulos")
ARTICULOS_EN = os.path.join(AQUI, "articulos", "en")
SITIO = os.path.join(AQUI, "sitio")
SITIO_EN = os.path.join(SITIO, "en")
# 31-12-2026 · EL INGLÉS ES EL IDIOMA POR DEFECTO (palabra de 👑: «quiero que el idioma
# por defecto el inglés»). La raíz manda a /en/ y la portada española pasa a /es/.
# Los artículos en español NO se mueven: siguen en la raíz, que es donde los tiene
# Google desde noviembre, y hreflang ya los empareja con los de /en/.
SITIO_ES = os.path.join(SITIO, "es")
CSS = os.path.join(AQUI, "plantilla", "estilo.css")
ENTRADA = os.path.join(AQUI, "plantilla", "entrada.html")
INDEXNOW_CLAVE = "ef712d55bfa6505f1a85ce7d9ef26244"   # clave de IndexNow (indexnow.org, 20-11-2026)
BASE = "https://taller.dantehef.dev"
# ── la marca y la casa detrás (decisión de Pedro, 21-11-2026) ──────────────
# El nombre a secas —«El Taller»— es genérico: buscado, salen panaderías y
# restaurantes. El nombre COMPLETO es el que se declara a los buscadores; la
# marca visible sigue corta. Y la Organization dice a quién pertenece: sameAs
# y parentOrganization son lo que la convierte en ENTIDAD y no en un anónimo.
CASA = "https://dantehef.dev"
PIEL = "https://piel.dantehef.dev"
NOMBRE = "El Taller"
NOMBRE_COMPLETO = "El Taller de DanteHef"
ORGANIZACION = {"@type": "Organization", "name": NOMBRE_COMPLETO, "url": BASE + "/",
                "sameAs": [CASA, PIEL],
                "parentOrganization": {"@type": "Organization",
                                       "name": "DanteHef", "url": CASA}}

# El sello de la pestaña del navegador: el mismo ET del encabezado, en SVG
# (1 KB, sin fuentes, nítido en cualquier pantalla).
FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
<rect width="32" height="32" rx="8" fill="#0a0a0a"/>
<rect x="1.5" y="1.5" width="29" height="29" rx="7" fill="none" stroke="#00f2ff" stroke-width="1.2" opacity=".55"/>
<text x="16" y="22" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="14"
 font-weight="700" fill="#00f2ff" text-anchor="middle">ET</text>
</svg>
"""


def cabeza(titulo, descripcion, ruta, imagen=True, tipo="website", fecha="", jsonld="",
           lang="es", alt=""):
    """Todo lo que le dice a un buscador qué es esta página y dónde está.

    Sin esto Google puede indexar, pero nadie le ha dicho el nombre propio del
    sitio ni cuál es la dirección buena: la canónica evita que el dominio y
    github.io se peleen por la misma página.
    """
    import json
    url = BASE + "/" + ruta
    og_img = BASE + "/img/portada-ia.jpg"
    etiquetas = [
        '<link rel="canonical" href="%s">' % url,
        '<meta name="theme-color" content="#0a0a0a">',
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<meta property="og:site_name" content="%s">' % NOMBRE_COMPLETO,
        '<meta property="og:locale" content="%s">' % ("es_ES" if lang == "es" else "en_US"),
        '<meta property="og:locale:alternate" content="%s">' % ("en_US" if lang == "es" else "es_ES"),
        '<meta property="og:url" content="%s">' % url,
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    # 31-12-2026 · el sitio pasa a dos idiomas: las dos versiones se apuntan entre sí
    # con hreflang (sin esto Google trata la inglesa como copia de la española).
    if alt:
        es, en = (ruta, alt) if lang == "es" else (alt, ruta)
        etiquetas += ['<link rel="alternate" hreflang="es" href="%s/%s">' % (BASE, es),
                      '<link rel="alternate" hreflang="en" href="%s/%s">' % (BASE, en),
                      '<link rel="alternate" hreflang="x-default" href="%s/%s">' % (BASE, es)]
    if imagen:
        etiquetas += ['<meta property="og:image" content="%s">' % og_img,
                      '<meta name="twitter:image" content="%s">' % og_img]
    if jsonld:
        etiquetas.append('<script type="application/ld+json">%s</script>'
                         % json.dumps(jsonld, ensure_ascii=False))
    return "\n".join(etiquetas)

SELLO = """<svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e0a458"/><stop offset="1" stop-color="#b45309"/></linearGradient></defs><rect width="32" height="32" rx="8" fill="url(#g)"/><path d="M8 22V10h3v9h5v3H8zm9 0V10h7v3h-4v9h-3z" fill="#fff"/></svg>"""

CABECERA = """<header class="casa">
<p class="marca">{sello}<a href="temas.html">El Taller</a></p>
<p class="lema"><a href="es/index.html">Portada</a> · <a href="sobre.html">Sobre el taller</a> · <strong>medido en casa</strong>, cifras con fecha y comando · {cambio}</p>
</header>"""

CABECERA_EN = """<header class="casa">
<p class="marca">{sello}<a href="index.html">El Taller</a></p>
<p class="lema"><a href="index.html">Home</a> · <a href="sobre.html">About the workshop</a> · <strong>measured at home</strong>, numbers with date and command · {cambio}</p>
</header>"""

PIE = """<footer>
<p>Todo lo que hay aquí se ha medido en una máquina concreta y se puede repetir. Cuando no se pudo medir,
se dice. Los números llevan su fecha y su comando.</p>
<p>Texto bajo <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>.</p>
<p class="sello-pie">El Taller de DanteHef · taller.dantehef.dev · <a href="sobre.html">Sobre el taller</a></p>
</footer>"""
# ── La ventana de preguntas. Es un chat DE VERDAD a medias: el aspecto es de chat,
# pero detrás no hay servidor; el formulario abre el correo de quien escribe.
# Se dice así en la propia ventana, que es la única forma honesta de hacerlo.
CHAT = """<section class="chat" aria-label="Preguntas y opiniones">
<div class="barra"><span class="luz" aria-hidden="true"></span>Preguntas y opiniones</div>
<div class="cuerpo">
<div class="burbuja ellos">Aquí se puede preguntar lo que quieras de un artículo: por qué un número salió así,
qué máquina era, o qué crees que medimos mal. Si la pregunta tiene respuesta medida, se contesta con la cifra y el comando.</div>
<div class="burbuja yo">¿Y si quiero que se repita una prueba con otro modelo?</div>
<div class="burbuja ellos">Se pide y se prueba, si la máquina está libre. Lo que no se hace es prometer un número antes de medirlo.</div>
</div>
<p style="margin:1.4rem 0"><a class="boton" style="display:inline-block;padding:.7rem 1.3rem;border:2px solid currentColor;border-radius:.4rem;text-decoration:none;font-weight:700" href="https://github.com/pedrow012-svg/el-taller/discussions">Preguntar en el registro público del taller</a></p>
<p class="nota">Aquí no hay servidor ni cuentas: la pregunta se deja en el <strong>registro público</strong>
del taller (GitHub Discussions), a la vista de todos, y se contesta ahí mismo con su fecha. Lo que se aprende
en el hilo, si vale, acaba además en el artículo. Los <em>issues</em> se quedan para los fallos concretos.</p>
</section>"""


PLANTILLA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="STZHGIxNZcrQlTB4OGM90fCpiz5AYfo35sD9MkqIc1Q">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo_seo} · El Taller</title>
<meta name="description" content="{resumen}">
<meta property="og:title" content="{titulo_seo}">
<meta property="og:description" content="{resumen}">
<meta property="og:type" content="article">
{cabeza}
<style>{css}</style>
</head>
<body>
<div class="progreso" aria-hidden="true"></div>
{cabecera}
<main>
<article>
<p class="cejilla"><span class="tema">{tema}</span><span>{fecha}</span><span>{minutos} min de lectura</span></p>
<h1>{titulo}</h1>
<p class="entradilla">{resumen}</p>
{cuerpo}
</article>
<p class="nota" style="margin:1.6rem 0;padding:1rem 1.1rem;border-left:3px solid currentColor">
¿Un fallo en las cifras, o algo que añadir? Se discute en el <strong>registro público del taller</strong>:
el hilo queda escrito, con su fecha, pegado a este artículo — y se puede leer sin cuenta.
<a href="https://github.com/pedrow012-svg/el-taller/discussions/new?category=general&amp;title={titulo_url}">Abrir el hilo de este artículo</a></p>

{vecinos}
{pie}
</main>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""

PORTADA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="STZHGIxNZcrQlTB4OGM90fCpiz5AYfo35sD9MkqIc1Q">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Temas · El Taller</title>
<meta name="description" content="Medidas reales de modelos de lenguaje en hardware de casa.">
<meta property="og:title" content="Temas · El Taller">
<meta property="og:description" content="Medidas reales de modelos de lenguaje en hardware de casa.">
{cabeza}
<style>{css}</style>
</head>
<body>
{cabecera}
<main class="ancho">
<section class="portada">
<p class="ojo">Cuaderno de medidas</p>
<h1>Lo que se mide, se puede repetir.</h1>
<p class="entrada">Pruebas de modelos de lenguaje en una máquina de casa: cifras con fecha, el comando que
las sacó, y lo que se rompió por el camino. Cuando algo no se pudo medir, aquí se dice.</p>
<ul class="datos">
<li>{cuantos} artículos</li>
<li>dos tarjetas de 16 GB · 62 GB de RAM</li>
<li>sin patrocinio</li>
</ul>
</section>
<ul class="rejilla">
{lista}
</ul>
{chat}
{pie}
</main>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""


SOBRE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="STZHGIxNZcrQlTB4OGM90fCpiz5AYfo35sD9MkqIc1Q">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sobre el taller · El Taller</title>
<meta name="description" content="Quién escribe en El Taller de DanteHef, qué máquina se usa y cómo se mide cada cifra.">
<meta property="og:title" content="Sobre el taller · El Taller">
<meta property="og:description" content="Quién escribe en El Taller de DanteHef, qué máquina se usa y cómo se mide cada cifra.">
<meta property="og:type" content="website">
{cabeza}
<style>{css}</style>
</head>
<body>
{cabecera}
<main>
<article>
<p class="cejilla"><span class="tema">sobre</span><span>28-12-2026</span></p>
<h1>Sobre el taller</h1>
<p class="entradilla">El Taller de DanteHef es el cuaderno público de una casa: pruebas de modelos de lenguaje en una máquina de dos tarjetas, con la cifra, la fecha y el comando al lado.</p>

<h2>Qué es este sitio</h2>
<p>Se publica lo que se ha medido: modelos de lenguaje corriendo en una torre de casa — cuánto tardan, cuánto aciertan, cuánta memoria ocupan y qué se rompe por el camino. Cada número va con su fecha y con el comando que lo produjo, y cuando algo no se pudo medir, se dice.</p>
<p>No hay publicidad ni patrocinio, y ninguna cifra se promete antes de medirla.</p>

<h2>Quién escribe</h2>
<p>Lo escribe <strong>Pedro</strong>. El Taller de DanteHef es la parte pública de <a href="https://dantehef.dev">DanteHef</a>.</p>

<h2>La máquina</h2>
<p>Una torre con <strong>dos RTX 5060 Ti de 16 GB</strong> (32.622 MiB, 31,9 GiB de VRAM en total), <strong>62 GB de RAM</strong>, un <strong>Ryzen 5 5600</strong> de seis núcleos, disco NVMe de 1,9 TB, Linux y CUDA 13.0. Es la misma máquina para todo el taller; cuando algo se midió con otro ajuste, lo dice el artículo.</p>

<h2>Cómo se mide</h2>
<ul>
<li>Las pruebas se hacen con un <strong>banco fijo de casos</strong> y su hoja de respuestas: la misma tarea para todos los modelos, para que la comparación valga.</li>
<li>Cuando se pide temperatura 0 o razonamiento apagado, se dice; cuando no, también.</li>
<li>Los datos crudos se publican: el código está en <a href="https://github.com/pedrow012-svg/el-taller">GitHub</a> y los registros en <a href="https://huggingface.co/PWHER">Hugging Face</a>.</li>
<li>Si una prueba no se pudo hacer, o en una máquina no había sitio, se escribe eso en vez de un número.</li>
</ul>

<h2>Cómo se corrige</h2>
<p>Cuando un número está mal o alguien nos corrige, se corrige en el artículo y queda dicho; cada artículo lleva su fecha de publicación y su fecha de actualización. Hay capítulos que existen justo por eso: porque un hilo nos corrigió.</p>

<h2>Dónde se pregunta</h2>
<p>En el <a href="https://github.com/pedrow012-svg/el-taller/discussions">registro público del taller</a>: se lee sin cuenta y queda escrito con su fecha. Si la pregunta tiene respuesta medida, se contesta con la cifra y el comando; si no, se dice que no se ha medido.</p>
</article>
{pie}
</main>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""



# ═══════════════════════════════════════════════════════════════════════════
# 31-12-2026 · LA VERSIÓN EN INGLÉS (palabra de 👑: «en castellano no hay audiencia,
# Europa, América y Asia hablan en inglés»). Las plantillas son las mismas de arriba
# con los rótulos en inglés; el cuerpo lo traduce el fichero de articulos/en/.
# ═══════════════════════════════════════════════════════════════════════════
PIE_EN = """<footer>
<p>Everything here was measured on one concrete machine and can be repeated. When something could not
be measured, it says so. Numbers carry their date and their command.</p>
<p>Text under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>
<p class="sello-pie">El Taller de DanteHef · taller.dantehef.dev · <a href="sobre.html">About the workshop</a></p>
</footer>"""

CHAT_EN = """<section class="chat" aria-label="Questions and opinions">
<div class="barra"><span class="luz" aria-hidden="true"></span>Questions and opinions</div>
<div class="cuerpo">
<div class="burbuja ellos">Ask anything about an article: why a number came out that way, which machine it was,
or what you think we measured wrong. If the question has a measured answer, it gets the number and the command.</div>
<div class="burbuja yo">What if I want a test repeated with another model?</div>
<div class="burbuja ellos">Ask and it gets tested, if the machine is free. What we do not do is promise a number before measuring it.</div>
</div>
<p style="margin:1.4rem 0"><a class="boton" style="display:inline-block;padding:.7rem 1.3rem;border:2px solid currentColor;border-radius:.4rem;text-decoration:none;font-weight:700" href="https://github.com/pedrow012-svg/el-taller/discussions">Ask in the public record of the workshop</a></p>
<p class="nota">There is no server and no accounts here: the question is left in the <strong>public record</strong>
of the workshop (GitHub Discussions), in plain sight, and answered there with its date. What a thread teaches,
if it is worth anything, also ends up in the article. Issues stay for concrete bugs.</p>
</section>"""

PLANTILLA_EN = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="STZHGIxNZcrQlTB4OGM90fCpiz5AYfo35sD9MkqIc1Q">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo_seo} · El Taller</title>
<meta name="description" content="{resumen}">
<meta property="og:title" content="{titulo_seo}">
<meta property="og:description" content="{resumen}">
<meta property="og:type" content="article">
{cabeza}
<style>{css}</style>
</head>
<body>
<div class="progreso" aria-hidden="true"></div>
{cabecera}
<main>
<article>
<p class="cejilla"><span class="tema">{tema}</span><span>{fecha}</span><span>{minutos} min read</span></p>
<h1>{titulo}</h1>
<p class="entradilla">{resumen}</p>
{cuerpo}
</article>
<p class="nota" style="margin:1.6rem 0;padding:1rem 1.1rem;border-left:3px solid currentColor">
Wrong number, or something to add? It is discussed in the <strong>public record of the workshop</strong>:
the thread stays written, with its date, next to this article — and it can be read without an account.
<a href="https://github.com/pedrow012-svg/el-taller/discussions/new?category=general&amp;title={titulo_url}">Open the thread for this article</a></p>

{vecinos}
{pie}
</main>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""

PORTADA_EN = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="STZHGIxNZcrQlTB4OGM90fCpiz5AYfo35sD9MkqIc1Q">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Topics · El Taller</title>
<meta name="description" content="Real measurements of language models on home hardware.">
<meta property="og:title" content="Topics · El Taller">
<meta property="og:description" content="Real measurements of language models on home hardware.">
{cabeza}
<style>{css}</style>
</head>
<body>
{cabecera}
<main class="ancho">
<section class="portada">
<p class="ojo">A notebook of measurements</p>
<h1>What is measured can be repeated.</h1>
<p class="entrada">Tests of language models on a home machine: numbers with a date, the command that
produced them, and what broke along the way. When something could not be measured, it says so here.</p>
<ul class="datos">
<li>{cuantos} articles</li>
<li>two 16 GB cards · 62 GB of RAM</li>
<li>no sponsorship</li>
</ul>
</section>
<ul class="rejilla">
{lista}
</ul>
{chat}
{pie}
</main>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""

SOBRE_EN = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="STZHGIxNZcrQlTB4OGM90fCpiz5AYfo35sD9MkqIc1Q">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>About the workshop · El Taller</title>
<meta name="description" content="Who writes El Taller de DanteHef, which machine is used and how every number is measured.">
<meta property="og:title" content="About the workshop · El Taller">
<meta property="og:description" content="Who writes El Taller de DanteHef, which machine is used and how every number is measured.">
<meta property="og:type" content="website">
{cabeza}
<style>{css}</style>
</head>
<body>
{cabecera}
<main>
<article>
<p class="cejilla"><span class="tema">about</span><span>28-12-2026</span></p>
<h1>About the workshop</h1>
<p class="entradilla">El Taller de DanteHef is the public notebook of one house: tests of language models on a two-card machine, with the number, the date and the command beside them.</p>

<h2>What this site is</h2>
<p>It publishes what has been measured: language models running on a home tower — how long they take, how often they are right, how much memory they take, and what breaks on the way. Every number carries its date and the command that produced it, and when something could not be measured, we say so.</p>
<p>There is no advertising and no sponsorship, and no number is promised before it is measured.</p>

<h2>Who writes</h2>
<p>It is written by <strong>Pedro</strong>. El Taller de DanteHef is the public side of <a href="https://dantehef.dev">DanteHef</a>.</p>

<h2>The machine</h2>
<p>A tower with <strong>two RTX 5060 Ti of 16 GB</strong> (32,622 MiB, 31.9 GiB of VRAM in total), <strong>62 GB of RAM</strong>, a six-core <strong>Ryzen 5 5600</strong>, a 1.9 TB NVMe drive, Linux and CUDA 13.0. It is the same machine for the whole workshop; when something was measured with another setting, the article says so.</p>

<h2>How it is measured</h2>
<ul>
<li>The tests use a <strong>fixed bench of cases</strong> and its answer sheet: the same task for every model, so the comparison holds.</li>
<li>When temperature 0 or reasoning off is asked for, it says so; when not, too.</li>
<li>The raw data is published: the code is on <a href="https://github.com/pedrow012-svg/el-taller">GitHub</a> and the logs on <a href="https://huggingface.co/PWHER">Hugging Face</a>.</li>
<li>If a test could not be done, or a machine had no room for it, that is written instead of a number.</li>
</ul>

<h2>How it is corrected</h2>
<p>When a number is wrong or someone corrects us, it is corrected in the article and said so; every article carries its publication date and its update date. Some chapters exist precisely for that reason: because a thread corrected us.</p>

<h2>Where to ask</h2>
<p>In the <a href="https://github.com/pedrow012-svg/el-taller/discussions">public record of the workshop</a>: readable without an account and written down with its date. If the question has a measured answer, it is answered with the number and the command; if not, it says it has not been measured.</p>
</article>
{pie}
</main>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""


RAIZ_A_INGLES = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>El Taller de DanteHef</title>
<link rel="canonical" href="{base}/en/">
<link rel="alternate" hreflang="es" href="{base}/es/">
<link rel="alternate" hreflang="en" href="{base}/en/">
<link rel="alternate" hreflang="x-default" href="{base}/en/">
<meta http-equiv="refresh" content="0; url=en/">
<meta name="robots" content="noindex, follow">
<script>location.replace("en/" + location.search + location.hash)</script>
</head>
<body>
<p>El Taller de DanteHef · <a href="en/">English</a> · <a href="es/">Español</a></p>
<script>new Image().src="https://pop-os.tail969758.ts.net:8447/c?p="+encodeURIComponent(location.pathname)+"&r="+encodeURIComponent(document.referrer||"")</script>
</body>
</html>
"""


def parte_cabecera(texto):
    """Separa `clave: valor` del principio del fichero. Devuelve (meta, cuerpo)."""
    meta, lineas = {}, texto.split("\n")
    i = 0
    for i, linea in enumerate(lineas):
        if not linea.strip():
            i += 1
            break
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            meta[clave.strip().lower()] = valor.strip()
    return meta, "\n".join(lineas[i:]).strip()


def limpia_titulo(t):
    """El titulo lo escribo con *cursivas* para enfasis: en el HTML sobran."""
    return re.sub(r"[*_`]", "", t)


def minutos_de(texto):
    """Palabras / 220, redondeado hacia arriba y con un mínimo de 1."""
    palabras = len(re.findall(r"\w+", texto))
    return max(1, round(palabras / 220))


def envuelve_tablas(cuerpo_html):
    """Mete cada <table> en un contenedor que se puede desplazar en el móvil."""
    return (cuerpo_html.replace("<table>", '<div class="tabla"><table>')
            .replace("</table>", "</table></div>"))


def main():
    os.makedirs(SITIO, exist_ok=True)
    css = open(CSS, encoding="utf-8").read()
    entradas = []

    for ruta in sorted(glob.glob(os.path.join(ARTICULOS, "*.md"))):
        crudo = open(ruta, encoding="utf-8").read()
        meta, cuerpo = parte_cabecera(crudo)
        titulo = meta.get("titulo") or os.path.basename(ruta).replace("-", " ").replace(".md", "")
        entradas.append({
            "fecha": meta.get("fecha", ""),
            # 01-12-2026 · EL SITEMAP Y EL JSON-LD DECÍAN «NO HE CAMBIADO» AUNQUE EL
            # ARTÍCULO SE HUBIERA CORREGIDO: los dos usaban sólo la fecha de publicación.
            # Medido hoy en Search Console: el 07 se reescribió entero y el sitemap seguía
            # anunciando 22-11 ⇒ Google no tenía motivo para volver a rastrearlo.
            # `actualizado:` es opcional en la cabecera; si no está, manda `fecha`.
            "actualizado": max(meta.get("fecha", ""), meta.get("actualizado", "") or ""),
            "titulo": titulo,
            # 01-12-2026 · EL <title> Y EL <h1> ERAN EL MISMO TEXTO. Medido en Search Console:
            # de las 11 páginas, la única que Google indexó era la única con el título por
            # debajo de 60 caracteres (54 con el sufijo « · El Taller»); las demás iban de 87
            # a 116 y Google las tenía «rastreadas sin indexar». `titulo_seo:` es opcional:
            # cambia SÓLO lo que ve el buscador y la pestaña; el titular del artículo no se toca.
            "titulo_seo": meta.get("titulo_seo") or titulo,
            "resumen": meta.get("resumen", ""),
            "tema": meta.get("tema", "medidas"),
            "nombre": os.path.basename(ruta).replace(".md", ".html"),
            "minutos": minutos_de(cuerpo),
            "cuerpo": cuerpo,
        })

    # Fecha descendente; y entre los del mismo día, el número del fichero descendente
    # (el último que se escribió arriba). Sin esto, tres artículos publicados el mismo
    # día se ordenaban alfabéticamente y el «último» salía detrás de los otros dos.
    entradas.sort(key=lambda e: (e["fecha"], e["nombre"]), reverse=True)

    # 31-12-2026 · los artículos en inglés (articulos/en/), con las mismas reglas
    entradas_en = []
    if os.path.isdir(ARTICULOS_EN):
        for ruta in sorted(glob.glob(os.path.join(ARTICULOS_EN, "*.md"))):
            crudo = open(ruta, encoding="utf-8").read()
            meta, cuerpo = parte_cabecera(crudo)
            titulo = meta.get("titulo") or os.path.basename(ruta).replace("-", " ").replace(".md", "")
            entradas_en.append({
                "fecha": meta.get("fecha", ""),
                "actualizado": max(meta.get("fecha", ""), meta.get("actualizado", "") or ""),
                "titulo": titulo,
                "titulo_seo": meta.get("titulo_seo") or titulo,
                "resumen": meta.get("resumen", ""),
                "tema": meta.get("tema", "measurements"),
                "nombre": os.path.basename(ruta).replace(".md", ".html"),
                "minutos": minutos_de(cuerpo),
                "cuerpo": cuerpo,
            })
        entradas_en.sort(key=lambda e: (e["fecha"], e["nombre"]), reverse=True)
    nombres_en = {e["nombre"] for e in entradas_en}

    # ── cada artículo, con sus vecinos (el anterior y el siguiente en el tiempo) ──
    for i, e in enumerate(entradas):
        vecinos = ['<nav class="vecinos">']
        if i + 1 < len(entradas):
            v = entradas[i + 1]
            vecinos.append('<a href="%s"><span class="rotulo">Anterior</span>%s</a>'
                           % (v["nombre"], html.escape(limpia_titulo(v["titulo"]))))
        if i > 0:
            v = entradas[i - 1]
            vecinos.append('<a href="%s" style="text-align:right">'
                           '<span class="rotulo">Siguiente</span>%s</a>'
                           % (v["nombre"], html.escape(limpia_titulo(v["titulo"]))))
        vecinos.append("</nav>")

        cuerpo_html = envuelve_tablas(
            markdown.markdown(e["cuerpo"], extensions=["tables", "fenced_code", "smarty"]))

        jsonld = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": limpia_titulo(e["titulo"]),
            "description": e["resumen"],
            "url": "%s/%s" % (BASE, e["nombre"]),
            "mainEntityOfPage": "%s/%s" % (BASE, e["nombre"]),
            "datePublished": e["fecha"],
            "dateModified": e["actualizado"],
            "inLanguage": "es",
            "image": "%s/img/portada-ia.jpg" % BASE,
            "author": {"@type": "Person", "name": "Pedro", "url": BASE + "/sobre.html"},
            "publisher": ORGANIZACION,
            "keywords": e["tema"],
        }
        pagina = PLANTILLA.format(
            titulo=html.escape(limpia_titulo(e["titulo"])),
            titulo_seo=html.escape(limpia_titulo(e["titulo_seo"])),
            titulo_url=_quote(limpia_titulo(e["titulo_seo"]), safe=""),
            cabeza=cabeza(limpia_titulo(e["titulo"]), e["resumen"], e["nombre"],
                          tipo="article", fecha=e["fecha"], jsonld=jsonld, lang="es",
                          alt=("en/" + e["nombre"]) if e["nombre"] in nombres_en else ""),
            fecha=html.escape(e["fecha"]),
            resumen=html.escape(e["resumen"]),
            tema=html.escape(e["tema"]),
            minutos=e["minutos"],
            cuerpo=cuerpo_html,
            cabecera=CABECERA.format(sello=SELLO, cambio=(
                '<a href="en/%s" hreflang="en" lang="en" '
                '>English</a>' % e["nombre"]
                if e["nombre"] in nombres_en
                else '<a href="en/index.html" hreflang="en" lang="en" '
                     '>English</a>')),
            vecinos="\n".join(vecinos),
            pie=PIE,
            css=css,
        )
        with open(os.path.join(SITIO, e["nombre"]), "w", encoding="utf-8") as f:
            f.write(pagina)
        print("  ✅ %s" % e["nombre"])

    # ── 31-12-2026 · los mismos artículos, en inglés, en sitio/en/ ──
    if entradas_en:
        os.makedirs(SITIO_EN, exist_ok=True)
    for i, e in enumerate(entradas_en):
        vecinos = ['<nav class="vecinos">']
        if i + 1 < len(entradas_en):
            v = entradas_en[i + 1]
            vecinos.append('<a href="%s"><span class="rotulo">Previous</span>%s</a>'
                           % (v["nombre"], html.escape(limpia_titulo(v["titulo"]))))
        if i > 0:
            v = entradas_en[i - 1]
            vecinos.append('<a href="%s" style="text-align:right">'
                           '<span class="rotulo">Next</span>%s</a>'
                           % (v["nombre"], html.escape(limpia_titulo(v["titulo"]))))
        vecinos.append("</nav>")

        cuerpo_html = envuelve_tablas(
            markdown.markdown(e["cuerpo"], extensions=["tables", "fenced_code", "smarty"]))

        jsonld = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": limpia_titulo(e["titulo"]),
            "description": e["resumen"],
            "url": "%s/en/%s" % (BASE, e["nombre"]),
            "mainEntityOfPage": "%s/en/%s" % (BASE, e["nombre"]),
            "datePublished": e["fecha"],
            "dateModified": e["actualizado"],
            "inLanguage": "en",
            "image": "%s/img/portada-ia.jpg" % BASE,
            "author": {"@type": "Person", "name": "Pedro", "url": BASE + "/en/sobre.html"},
            "publisher": ORGANIZACION,
            "keywords": e["tema"],
        }
        pagina = PLANTILLA_EN.format(
            titulo=html.escape(limpia_titulo(e["titulo"])),
            titulo_seo=html.escape(limpia_titulo(e["titulo_seo"])),
            titulo_url=_quote(limpia_titulo(e["titulo_seo"]), safe=""),
            cabeza=cabeza(limpia_titulo(e["titulo"]), e["resumen"], "en/" + e["nombre"],
                          tipo="article", fecha=e["fecha"], jsonld=jsonld, lang="en",
                          alt=e["nombre"]),
            fecha=html.escape(e["fecha"]),
            resumen=html.escape(e["resumen"]),
            tema=html.escape(e["tema"]),
            minutos=e["minutos"],
            cuerpo=cuerpo_html,
            cabecera=CABECERA_EN.format(sello=SELLO, cambio=(
                '<a href="../%s" hreflang="es" lang="es" '
                '>Español</a>' % e["nombre"])),
            vecinos="\n".join(vecinos),
            pie=PIE_EN,
            css=css,
        )
        with open(os.path.join(SITIO_EN, e["nombre"]), "w", encoding="utf-8") as f:
            f.write(pagina)
        print("  ✅ en/%s" % e["nombre"])

    lista = "\n".join(
        '<li class="tarjeta">'
        '<span class="num">%s</span>'
        '<h2><a href="%s">%s</a></h2>'
        '<p class="resumen">%s</p>'
        '<p class="pie"><span>%s</span><span>%d min</span></p>'
        '</li>' % (e["nombre"][:2], e["nombre"],
                   html.escape(limpia_titulo(e["titulo"])), html.escape(e["resumen"]),
                   html.escape(e["fecha"]), e["minutos"])
        for i, e in enumerate(entradas))

    jsonld_indice = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": NOMBRE_COMPLETO,
        "url": BASE + "/temas.html",
        "inLanguage": "es",
        "description": "Pruebas de modelos de lenguaje sobre máquina casera. Datos públicos y contrastables.",
        "publisher": ORGANIZACION,
        "blogPost": [{"@type": "BlogPosting", "headline": limpia_titulo(e["titulo"]),
                      "url": "%s/%s" % (BASE, e["nombre"]), "datePublished": e["fecha"]}
                     for e in entradas],
    }
    with open(os.path.join(SITIO, "temas.html"), "w", encoding="utf-8") as f:
        f.write(PORTADA.format(css=css, lista=lista, cuantos=len(entradas),
                               cabeza=cabeza("Temas", "Medidas reales de modelos de lenguaje "
                                             "en hardware de casa.", "temas.html",
                                             jsonld=jsonld_indice),
                               cabecera=CABECERA.format(
                                   sello=SELLO,
                                   cambio='<a href="en/index.html" hreflang="en" lang="en" '
                                          '>English</a>'),
                               pie=PIE,
                               chat=CHAT.format(cuantos=len(entradas))))
    print("  ✅ temas.html (%d artículos)" % len(entradas))

    # 28-12-2026 · la página «Sobre el taller»: quién escribe, qué máquina y cómo se mide.
    jsonld_sobre = {
        "@context": "https://schema.org",
        "@type": "AboutPage",
        "name": "Sobre el taller",
        "url": BASE + "/sobre.html",
        "inLanguage": "es",
        "description": "Quién escribe en El Taller de DanteHef, qué máquina se usa y cómo se mide cada cifra.",
        "about": ORGANIZACION,
        "author": {"@type": "Person", "name": "Pedro", "url": BASE + "/sobre.html"},
    }
    with open(os.path.join(SITIO, "sobre.html"), "w", encoding="utf-8") as f:
        f.write(SOBRE.format(css=css,
                             cabeza=cabeza("Sobre el taller",
                                           "Quién escribe en El Taller de DanteHef, "
                                           "qué máquina se usa y cómo se mide cada cifra.",
                                           "sobre.html", jsonld=jsonld_sobre, lang="es",
                                           alt=("en/sobre.html" if entradas_en else "")),
                             cabecera=CABECERA.format(
                                 sello=SELLO,
                                 cambio='<a href="en/sobre.html" hreflang="en" lang="en" '
                                        '>English</a>'),
                             pie=PIE))
    print("  ✅ sobre.html")

    # ── 31-12-2026 · la versión inglesa: portada y «sobre el taller» ──
    if entradas_en:
        lista_en = "\n".join(
            '<li class="tarjeta">'
            '<span class="num">%s</span>'
            '<h2><a href="%s">%s</a></h2>'
            '<p class="resumen">%s</p>'
            '<p class="pie"><span>%s</span><span>%d min</span></p>'
            '</li>' % (e["nombre"][:2], e["nombre"],
                       html.escape(limpia_titulo(e["titulo"])), html.escape(e["resumen"]),
                       html.escape(e["fecha"]), e["minutos"])
            for e in entradas_en)
        jsonld_indice_en = {
            "@context": "https://schema.org",
            "@type": "Blog",
            "name": NOMBRE_COMPLETO,
            "url": BASE + "/en/index.html",
            "inLanguage": "en",
            "description": "Real measurements of language models on home hardware.",
            "publisher": ORGANIZACION,
            "blogPost": [{"@type": "BlogPosting", "headline": limpia_titulo(e["titulo"]),
                          "url": "%s/en/%s" % (BASE, e["nombre"]), "datePublished": e["fecha"]}
                         for e in entradas_en],
        }
        with open(os.path.join(SITIO_EN, "index.html"), "w", encoding="utf-8") as f:
            f.write(PORTADA_EN.format(
                css=css, lista=lista_en, cuantos=len(entradas_en),
                cabeza=cabeza("Topics", "Real measurements of language models on home hardware.",
                              "en/index.html", jsonld=jsonld_indice_en, lang="en",
                              alt="es/index.html"),
                cabecera=CABECERA_EN.format(
                    sello=SELLO,
                    cambio='<a href="../es/index.html" hreflang="es" lang="es" '
                           '>Español</a>'),
                pie=PIE_EN, chat=CHAT_EN.format(cuantos=len(entradas_en))))
        print("  ✅ en/index.html (%d artículos)" % len(entradas_en))

        jsonld_sobre_en = {
            "@context": "https://schema.org",
            "@type": "AboutPage",
            "name": "About the workshop",
            "url": BASE + "/en/sobre.html",
            "inLanguage": "en",
            "description": "Who writes El Taller de DanteHef, which machine is used and how "
                           "every number is measured.",
            "about": ORGANIZACION,
            "author": {"@type": "Person", "name": "Pedro", "url": BASE + "/en/sobre.html"},
        }
        with open(os.path.join(SITIO_EN, "sobre.html"), "w", encoding="utf-8") as f:
            f.write(SOBRE_EN.format(
                css=css,
                cabeza=cabeza("About the workshop",
                              "Who writes El Taller de DanteHef, which machine is used and how "
                              "every number is measured.",
                              "en/sobre.html", tipo="website", jsonld=jsonld_sobre_en,
                              lang="en", alt="sobre.html"),
                cabecera=CABECERA_EN.format(
                    sello=SELLO,
                    cambio='<a href="../sobre.html" hreflang="es" lang="es" '
                           '>Español</a>'),
                pie=PIE_EN))
        print("  ✅ en/sobre.html")

    # ── la entrada: una sola pantalla, la que se ve al llegar ──
    # 26-12-2026 · MEDIDO con Google: `site:taller.dantehef.dev` devolvía UNA página,
    # la portada, y `site:` de cualquier artículo, 0. La portada (la página con más
    # autoridad del dominio) no enlazaba ni a un artículo: todo pasaba por temas.html.
    # Se le ponen los tres últimos, con su fecha y su título corto de buscador.
    ultimos = "\n      ".join(
        '<a href="../%s"><span class="f">%s-%s</span>%s</a>'
        % (e["nombre"], e["fecha"][8:10], e["fecha"][5:7],
           html.escape(limpia_titulo(e["titulo_seo"])))
        for e in entradas[:3])
    with open(ENTRADA, encoding="utf-8") as f:
        entrada = (f.read().replace("{cuantos}", str(len(entradas)))
                   .replace("{ultimos}", ultimos))
    # 31-12-2026 · la portada española pasa a es/ (antes era la raíz)
    os.makedirs(SITIO_ES, exist_ok=True)
    with open(os.path.join(SITIO_ES, "index.html"), "w", encoding="utf-8") as f:
        f.write(entrada)
    print("  ✅ es/index.html (la portada en español)")

    # ── la raíz: el inglés es el idioma por defecto, así que manda a /en/ ──
    # Página de paso (meta refresh + location.replace, sin JavaScript obligatorio),
    # canónica a /en/ y con el píxel del contador, que también cuenta esta entrada.
    with open(os.path.join(SITIO, "index.html"), "w", encoding="utf-8") as f:
        f.write(RAIZ_A_INGLES.format(base=BASE))
    print("  ✅ index.html (la raíz manda a /en/)")

    # 17-11-2026 · El nombre propio del taller. GitHub Pages lee esto para saber
    # qué dominio sirve: si se pierde al reconstruir, el sitio vuelve a la dirección
    # fea de github.io y el certificado deja de aplicar.
    with open(os.path.join(SITIO, "CNAME"), "w", encoding="utf-8") as f:
        f.write("taller.dantehef.dev\n")
    print("  ✅ CNAME (taller.dantehef.dev)")

    # ── lo que un buscador necesita para encontrar y ordenar el sitio ──
    with open(os.path.join(SITIO, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE)
    print("  ✅ robots.txt")

    hoy = max((e["fecha"] for e in entradas if e["fecha"]), default="")
    urls = [("en/", max((e["fecha"] for e in entradas_en if e["fecha"]), default=hoy),
             "1.0", "weekly"),
            ("temas.html", hoy, "0.9", "weekly"), ("es/", hoy, "0.8", "monthly"),
            ("sobre.html", "2026-12-28", "0.5", "monthly")]
    urls += [(e["nombre"], e["actualizado"], "0.8", "monthly") for e in entradas]
    if entradas_en:
        hoy_en = max((e["fecha"] for e in entradas_en if e["fecha"]), default="")
        urls += [("en/sobre.html", "2026-12-31", "0.5", "monthly")]
        urls += [("en/" + e["nombre"], e["actualizado"], "0.8", "monthly") for e in entradas_en]
    cuerpo_sitemap = "\n".join(
        "  <url><loc>%s/%s</loc><lastmod>%s</lastmod>"
        "<changefreq>%s</changefreq><priority>%s</priority></url>"
        % (BASE, r, f, c, p) for r, f, p, c in urls if f)
    with open(os.path.join(SITIO, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n'
                % cuerpo_sitemap)
    print("  ✅ sitemap.xml (%d URLs)" % len(urls))

    # 20-11-2026 · LA CLAVE DE INDEXNOW. Un fichero de texto en la raiz con una cadena
    # aleatoria: es la prueba de que el sitio es nuestro cuando avisamos a Bing y Yandex
    # de que hay URLs nuevas. Sin este fichero el aviso se rechaza. No sirve para nada
    # mas, no se lee, no se enlaza: existe solo para que ellos puedan comprobarlo.
    with open(os.path.join(SITIO, INDEXNOW_CLAVE + ".txt"), "w", encoding="utf-8") as f:
        f.write(INDEXNOW_CLAVE + chr(10))
    print("  \u2705 " + INDEXNOW_CLAVE + ".txt (la clave de IndexNow)")

    with open(os.path.join(SITIO, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON)
    print("  ✅ favicon.svg")


if __name__ == "__main__":
    main()
