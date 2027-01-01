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
    for nome in ("index.html","checklist-nr12.html")+PAGINAS_SERVICO: checar(nome)

def test_whatsapp_no_site():
    txt,c=checar("index.html")
    wa=[l for l in c.links if l.startswith("https://wa.me/")]
    assert len(wa)>=2, wa                     # canal de contato e barra do celular
    assert all(l.startswith(WA) for l in wa), wa
    assert "55DDDNUMERO" not in txt
    assert "(73) 98837-3036" in txt

def _grafo():
    txt,_=checar("index.html")
    m=re.search(r'<script type="application/ld\+json">(.*?)</script>',txt,re.S)
    return txt,{n["@type"]:n for n in json.loads(m.group(1))["@graph"]}

def test_json_ld():
    txt,g=_grafo()
    d=g["ProfessionalService"]
    assert d["telephone"]=="+55-73-98837-3036"
    assert d["email"]=="jumileo.sstmec@gmail.com"
    assert d["areaServed"]["name"]=="Brasil"
    # a marca não é empresa registrada no CREA: o registro é do engenheiro
    assert "empresa registrada" not in json.dumps(g,ensure_ascii=False).lower()
    assert g["Person"]["name"]=="Jucelandio Sena Pires"

def test_faq_igual_a_pagina():
    txt,g=_grafo()
    perguntas=re.findall(r"<details><summary>(.*?)</summary>",txt)
    assert [q["name"] for q in g["FAQPage"]["mainEntity"]]==perguntas

def test_servicos_no_html_sem_javascript():
    # robôs de IA e buscadores que não rodam JavaScript precisam ler a lista de serviços
    txt,g=_grafo()
    sem_js=re.sub(r"<script.*?</script>","",txt,flags=re.S)
    for s in ("Inspeção de munck, guindauto e ponte rolante","PGR com riscos psicossociais","Apreciação de risco e adequação","Planos de manutenção preventiva"):
        assert s in sem_js, s
    nomes=[o["itemOffered"]["name"] for o in g["ProfessionalService"]["hasOfferCatalog"]["itemListElement"]]
    assert len(nomes)==sem_js.count('<li><span>')

def test_cabecalho_para_busca():
    txt,_=checar("index.html")
    titulo=re.search(r"<title>(.*?)</title>",txt).group(1)
    desc=re.search(r'<meta name="description" content="([^"]*)"',txt).group(1)
    assert "Jumileo" in titulo and len(titulo)<=75, titulo
    assert 70<=len(desc)<=160, len(desc)
    assert txt.count("<h1")==1
    for nome in ("index.html","checklist-nr12.html"):
        assert "self.claude" not in (RAIZ/nome).read_text(encoding="utf-8")

def test_llms_txt():
    t=(RAIZ/"llms.txt").read_text(encoding="utf-8")
    assert t.startswith("# Jumileo")
    assert "(73) 98837-3036" in t and "jumileo.sstmec@gmail.com" in t
    for p in ("remoto","à distância","empresa registrada no crea"):
        assert p not in t.lower(), p

def test_palavras_proibidas():
    for nome in ("index.html","checklist-nr12.html","llms.txt")+PAGINAS_SERVICO:
        t=(RAIZ/nome).read_text(encoding="utf-8").lower()
        for p in ("remoto","à distância","empresa registrada no crea"):
            assert p not in t, (nome,p)

def test_melhorias_de_design():
    txt,_=checar("index.html")
    h1=re.sub(r"<[^>]+>","",re.search(r"<h1>(.*?)</h1>",txt,re.S).group(1))
    assert len(h1.split())<=12, h1             # título curto deixa o botão à vista
    assert "Enviar pelo WhatsApp" in txt       # formulário vai primeiro pelo WhatsApp
    assert 'id="f-email"' in txt               # e-mail continua como segunda opção
    assert "wa.me/5573988373036?text=" in txt
    assert ".barra.some" in txt and "IntersectionObserver" in txt   # barra some no contato


def test_checklist_nr12_para_baixar():
    txt,c=checar("checklist-nr12.html")
    for arq in ("checklist-nr12-jumileo.pdf","checklist-nr12-jumileo.docx"):
        assert arq in c.links, arq
        assert (RAIZ/arq).stat().st_size>10000, arq
    itens=re.findall(r'\[\s*"[^"\[\]]+",\s*"12[^"]*"\s*\]',txt)
    assert len(itens)==34, len(itens)            # mesmos 34 itens do PDF

PAGINAS_SERVICO=("inspecao-munck-guindauto.html","laudo-nr12.html","pgr-nr1-riscos-psicossociais.html")
CIDADES=("Salvador","Feira de Santana","Vitória da Conquista","Itabuna","Ilhéus","Jequié")

def test_paginas_de_servico():
    sitemap=(RAIZ/"sitemap.xml").read_text(encoding="utf-8")
    llms=(RAIZ/"llms.txt").read_text(encoding="utf-8")
    home,_=checar("index.html")
    for nome in PAGINAS_SERVICO:
        txt,c=checar(nome)
        url="https://jucelandio.github.io/jumileo/"+nome
        assert f'<link rel="canonical" href="{url}">' in txt, nome
        assert url in sitemap and url in llms, nome
        assert f'href="{nome}"' in home, nome          # a página principal aponta para a de serviço
        assert txt.count("<h1")==1, nome
        titulo=re.search(r"<title>(.*?)</title>",txt).group(1)
        desc=re.search(r'<meta name="description" content="([^"]*)"',txt).group(1)
        assert "Jumileo" in titulo and len(titulo)<=75, titulo
        assert 70<=len(desc)<=160, (nome,len(desc))
        for cidade in CIDADES: assert cidade in txt, (nome,cidade)
        assert "Atuação em todo o Brasil" in txt, nome
        visivel=re.sub(r"<script.*?</script>","",txt,flags=re.S)
        assert not re.search(r"(?i)remot|à distância|a distância",visivel), nome   # regra da marca
        assert "empresa registrada" not in txt.lower(), nome
        wa=[l for l in c.links if l.startswith("https://wa.me/")]
        assert wa and all(l.startswith(WA) for l in wa), nome
        g={n["@type"]:n for n in json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',txt,re.S).group(1))["@graph"]}
        assert g["Service"]["provider"]["@id"]=="https://jucelandio.github.io/jumileo/#jumileo"
        assert [q["name"] for q in g["FAQPage"]["mainEntity"]]==re.findall(r"<details><summary>(.*?)</summary>",txt)

def test_laudo_so_com_vistoria():
    for nome in ("inspecao-munck-guindauto.html","laudo-nr12.html"):
        txt,_=checar(nome)
        assert "vistoria" in txt.lower(), nome

if __name__=="__main__":
    falhas=0
    for n,f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ",n)
            except AssertionError as e: falhas+=1; print("FALHOU",n,e)
    sys.exit(1 if falhas else 0)
