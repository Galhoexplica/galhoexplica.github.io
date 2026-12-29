"""Busca os últimos vídeos do canal e atualiza videos.json e a pasta capas/."""
import json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

# ===== EDITE AQUI =====
CANAL = "UC1nUvPTis37pIJk7JSTghIA"
USUARIO = "galhoexplica"
QUANTIDADE = 4
# Vídeos que não devem aparecer: o código fica no fim do link do vídeo
IGNORAR = {
    "ly_poqUnLxY",  # guerra de quase 30 anos (Onoda)
}
# ===== FIM DA EDIÇÃO =====


def baixar(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36",
        "Accept-Language": "pt-BR", "Cookie": "SOCS=CAI"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def pelo_feed():
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    raiz = ET.fromstring(baixar(f"https://www.youtube.com/feeds/videos.xml?channel_id={CANAL}"))
    itens = [(e.findtext("a:published", "", ns), e.findtext("yt:videoId", "", ns),
              e.findtext("a:title", "", ns), e.find("a:link", ns).get("href"))
             for e in raiz.findall("a:entry", ns)]
    return [i[1:] for i in sorted(itens, reverse=True)]


def pela_pagina():
    html = baixar(f"https://www.youtube.com/@{USUARIO}/shorts").decode("utf-8", "ignore")
    itens = []
    for m in re.finditer(r'"accessibilityText":("(?:[^"\\]|\\.)*ver o Shorts")', html):
        id_ = re.search(r'"videoId":"([\w-]{11})"', html[m.end():])
        titulo = re.sub(r", [^,]*(?:,\d+[^,]*)? visualiza.*$", "", json.loads(m[1]))
        if id_:
            itens.append((id_[1], titulo, f"https://www.youtube.com/shorts/{id_[1]}"))
    return itens


def buscar():
    for nome, fonte, vezes in (("feed", pelo_feed, 5), ("página", pela_pagina, 2)):
        for n in range(vezes):
            try:
                itens = fonte()
                if itens:
                    print(f"Fonte: {nome}, {len(itens)} vídeos")
                    return itens
            except Exception as erro:
                print(f"{nome}, tentativa {n + 1}: {erro}")
            time.sleep(3)
    return []


def capa(id_):
    destino = f"capas/{id_}.jpg"
    if os.path.exists(destino):
        return destino
    for q in ("oar2", "hq720", "hqdefault"):  # vertical primeiro, depois horizontal
        try:
            dados = baixar(f"https://i.ytimg.com/vi/{id_}/{q}.jpg")
        except Exception:
            continue
        with open(destino, "wb") as f:
            f.write(dados)
        return destino
    return None


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs("capas", exist_ok=True)
    videos = []
    for id_, titulo, url in buscar():
        if len(videos) == QUANTIDADE:
            break
        if id_ in IGNORAR or not re.fullmatch(r"[\w-]{11}", id_):
            continue
        arquivo = capa(id_)
        if arquivo:
            titulo = re.sub(r"(\s*#\w+)+\s*$", "", titulo).strip()
            videos.append({"id": id_, "titulo": titulo, "url": url, "capa": arquivo})
    if not videos:
        print("::warning::YouTube indisponível. Mantendo os vídeos atuais.")
        return
    with open("videos.json", "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)
        f.write("\n")
    usadas = {v["capa"] for v in videos}
    for nome in os.listdir("capas"):
        if nome.endswith(".jpg") and f"capas/{nome}" not in usadas:
            os.remove(f"capas/{nome}")
    for v in videos:
        print("-", v["titulo"], v["url"])


if __name__ == "__main__":
    main()
