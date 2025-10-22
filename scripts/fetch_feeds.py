import os, re
from datetime import datetime, timezone
import feedparser
from bs4 import BeautifulSoup
from slugify import slugify

FEEDS_FILE = "feeds.txt"
POSTS_DIR = "_posts"
MAX_POSTS_PER_RUN = 2
EXCERPT_CHARS = 600

os.makedirs(POSTS_DIR, exist_ok=True)

def leer_feeds():
    with open(FEEDS_FILE, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]

def limpiar_html(html):
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for s in soup(["script","style"]):
        s.decompose()
    texto = soup.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", texto)

def ya_publicado(guid):
    for nombre in os.listdir(POSTS_DIR):
        if guid in open(os.path.join(POSTS_DIR, nombre), encoding="utf-8").read():
            return True
    return False

def crear_post(entry, fuente):
    titulo = entry.get("title", "Sin título")
    enlace = entry.get("link", "")
    fecha = entry.get("published_parsed") or entry.get("updated_parsed")
    dt = datetime(*fecha[:6], tzinfo=timezone.utc) if fecha else datetime.now(timezone.utc)
    slug = slugify(titulo)[:60]
    fecha_prefijo = dt.strftime("%Y-%m-%d")
    texto_html = entry.get("summary") or entry.get("content", [{"value":""}])[0]["value"]
    texto = limpiar_html(texto_html)[:EXCERPT_CHARS]
    archivo = f"{fecha_prefijo}-{slug}.md"
    ruta = os.path.join(POSTS_DIR, archivo)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("---\n")
        f.write(f'title: "{titulo}"\n')
        f.write(f"date: {dt.strftime('%Y-%m-%d %H:%M:%S %z')}\n")
        f.write(f"source: \"{fuente}\"\n")
        f.write(f"link: \"{enlace}\"\n")
        f.write("---\n\n")
        f.write(f"{texto}\n\n[Leer artículo completo en {fuente}]({enlace})\n")
    return ruta

feeds = leer_feeds()
entradas = []
for url in feeds:
    d = feedparser.parse(url)
    fuente = d.feed.get("title", url)
    for e in d.entries:
        entradas.append((e.get("published_parsed"), fuente, e))
entradas.sort(key=lambda x: x[0] or datetime.now().timetuple(), reverse=True)

creados = 0
for _, fuente, e in entradas:
    if creados >= MAX_POSTS_PER_RUN: break
    guid = e.get("id") or e.get("link")
    if ya_publicado(guid): continue
    crear_post(e, fuente)
    creados += 1

print("Artículos nuevos creados:", creados)
