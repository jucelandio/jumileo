"""Testes simples do site: HTML bem formado, JSON-LD válido e contatos certos."""
import json, re, sys, html.parser, pathlib
RAIZ = pathlib.Path(__file__).resolve().parent.parent
WA = "https://wa.me/5573988373036"

class Checador(html.parser.HTMLParser):
    VAZIAS = {"meta","link","img","br","input","hr","source","area","base","col","embed","param","track","wbr","path","circle","rect","line","polyline","polygon","ellipse","use","stop"}
    def __init__(self):
        super().__init__(); self.pilha=[]; self.erros=[]; self.links=[]
    def handle_starttag(self, tag, attrs):
        if tag=="a": self.links.append(dict(attrs).get("href",""))
        if tag not in self.VAZIAS: self.pilha.append(tag)
    def handle_startendtag(self, tag, attrs):
        if tag=="a": self.links.append(dict(attrs).get("href",""))
    def handle_endtag(self, tag):
        if tag in self.VAZIAS: return
        if not self.pilha or self.pilha[-1]!=tag:
            self.erros.append(f"fecha </{tag}> mas aberto: {self.pilha[-3:]}")
            if tag in self.pilha:
                while self.pilha and self.pilha.pop()!=tag: pass
        else: self.pilha.pop()

def checar(nome):
    txt=(RAIZ/nome).read_text(encoding="utf-8"); c=Checador(); c.feed(txt)
    assert not c.erros, (nome, c.erros[:5])
    return txt, c

def test_html_bem_formado():
    for nome in ("index.html","checklist-nr12.html"): checar(nome)

def test_whatsapp_no_site():
    txt,c=checar("index.html")
    wa=[l for l in c.links if l.startswith("https://wa.me/")]
    assert len(wa)>=2, wa                     # canal de contato e barra do celular
    assert all(l.startswith(WA) for l in wa), wa
    assert "55DDDNUMERO" not in txt
    assert "(73) 98837-3036" in txt

def test_json_ld():
    txt,_=checar("index.html")
    m=re.search(r'<script type="application/ld\+json">(.*?)</script>',txt,re.S)
    d=json.loads(m.group(1))
    assert d["telephone"]=="+55-73-98837-3036"
    assert d["email"]=="jumileo.sstmec@gmail.com"

def test_palavras_proibidas():
    for nome in ("index.html","checklist-nr12.html"):
        t=(RAIZ/nome).read_text(encoding="utf-8").lower()
        for p in ("remoto","à distância","empresa registrada no crea"):
            assert p not in t, (nome,p)

if __name__=="__main__":
    falhas=0
    for n,f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ",n)
            except AssertionError as e: falhas+=1; print("FALHOU",n,e)
    sys.exit(1 if falhas else 0)
