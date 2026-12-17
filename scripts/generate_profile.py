"""Generate original SVG assets for the Diogore GitHub profile.

Offline execution never makes API calls. With --live, only public GitHub
REST endpoints are used; the token is optional and never written to assets.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
USERNAME = "Diogore"
BG, PANEL, OUTLINE = "#0c1420", "#111e2d", "#294152"
INK, MUTED, TEAL, GOLD = "#f0f6fc", "#9fb5c8", "#55e4c3", "#f2b96b"

def text(x, y, value, size=16, color=INK, weight=400, extra=""):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans,Arial,sans-serif" '
            f'font-size="{size}" font-weight="{weight}" {extra}>{escape(str(value))}</text>')

def rect(x,y,w,h,color,r=12,stroke=None):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"' + (f' stroke="{stroke}"' if stroke else '') + '/>'

def svg(name, width, height, body, title, desc):
    svgtext = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
               f'width="{width}" height="{height}" role="img" aria-labelledby="t d">'
               f'<title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>' +
               ''.join(body) + '</svg>\n')
    ASSETS.mkdir(exist_ok=True)
    (ASSETS/name).write_text(svgtext, encoding="utf-8")

def banner():
    b=[rect(0,0,960,240,BG,19,OUTLINE)]
    b += [f'<path d="M 724 18 L 908 18 Q 940 18 940 50 L 940 190 L 828 190 Z" fill="#122e39"/>',
          f'<path d="M 740 68 L 838 35 L 916 80 L 818 112 Z M 740 68 V 142 L 818 190 L 818 112 M 818 190 L 916 145 L 916 80" fill="none" stroke="{TEAL}" stroke-width="2.5" stroke-linejoin="round"/>',
          f'<path d="M 752 89 L 805 119 M 752 111 L 805 141 M 833 126 L 902 94 M 833 149 L 902 118 M 833 172 L 902 141" stroke="{TEAL}" opacity=".45" stroke-width="1.5"/>',
          f'<circle cx="918" cy="58" r="4" fill="{GOLD}"><animate attributeName="opacity" values=".35;1;.35" dur="3.2s" repeatCount="indefinite"/></circle>',
          rect(32,29,4,152,TEAL,2)]
    b += [text(53,53,"DIOGORE  /  TECH PORTFOLIO",13,TEAL,700,'letter-spacing="2"'),
          text(52,109,"Diogo Ferreira Rezende",34,INK,700),
          text(53,147,"Automação de processos • Desenvolvimento de software",17,MUTED),
          text(53,175,"Dados, sistemas corporativos e transformação digital",15,MUTED)]
    for x,w,label in [(53,104,"PYTHON"),(166,88,"SQL"),(263,113,"POWER BI"),(385,150,"POWER PLATFORM")]:
        b.extend([rect(x,195,w,26,PANEL,6,OUTLINE),text(x+w/2,213,label,11,TEAL,700,'text-anchor="middle"')])
    svg("header.svg",960,240,b,"Diogo Ferreira Rezende — Portfólio técnico",
         "Automação de processos, desenvolvimento de software, dados e transformação digital.")

def project_cards():
    cards=[
      ("Automação de despacho","Python · Selenium · SQLite","Fluxos web, execução assistida e tratamento","de falhas em rotinas operacionais."),
      ("Processamento de ordens","Python · Selenium · Excel","Validação de entradas, processamento de","arquivos e automação de etapas repetitivas."),
      ("Aplicações de processos","Power Apps · Power Automate","Digitalização de solicitações, status e","rastreabilidade de processos."),
      ("Análise de desempenho","Power BI · SQL · Excel","Consultas, transformação de dados e painéis","para apoiar decisões operacionais.")
    ]
    b=[]
    for i,(name,stack,line1,line2) in enumerate(cards):
        x=0 if i%2==0 else 488; y=0 if i<2 else 150
        b.extend([rect(x,y,472,138,PANEL,12,OUTLINE),rect(x+17,y+18,4,45,TEAL if i%2==0 else GOLD,2),
                  text(x+31,y+37,name,20,INK,700),
                  text(x+31,y+61,stack,13,TEAL),
                  text(x+31,y+91,line1,14,MUTED),
                  text(x+31,y+112,line2,14,MUTED)])
    svg("projects.svg",960,288,b,"Áreas de projetos em preparação",
        "Automação de despacho, processamento de ordens, aplicações de processos e análise de desempenho. Versões públicas em preparação.")

def api(path, params=None):
    url="https://api.github.com"+path
    if params:
        from urllib.parse import urlencode
        url+="?"+urlencode(params)
    headers={"Accept":"application/vnd.github+json","User-Agent":"Diogore-Profile-Generator",
             "X-GitHub-Api-Version":"2022-11-28"}
    token=os.environ.get("GITHUB_TOKEN")
    if token: headers["Authorization"]="Bearer "+token
    with urlopen(Request(url,headers=headers),timeout=20) as response:
        return json.load(response)

def live_data():
    user=api(f"/users/{USERNAME}")
    events=[]
    for page in range(1,4):
        batch=api(f"/users/{USERNAME}/events/public",{"per_page":100,"page":page})
        events.extend(batch)
        if len(batch)<100: break
    today=datetime.now(timezone.utc).date()
    days=[today-timedelta(days=i) for i in range(29,-1,-1)]
    counts={d.isoformat():0 for d in days}
    seen=set()
    for event in events:
        if event.get("id") in seen: continue
        seen.add(event.get("id"))
        created=event.get("created_at","")[:10]
        if created in counts: counts[created]+=1
    return {"repos":user.get("public_repos",0),"followers":user.get("followers",0),
            "recent":sum(counts.values()),"days":days,"counts":list(counts.values()),
            "updated":datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")}

def activity(data=None):
    b=[rect(0,0,960,260,BG,16,OUTLINE),
       text(26,31,"ATIVIDADE PÚBLICA",14,TEAL,700,'letter-spacing="1.3"')]
    labels=["Repositórios públicos","Seguidores","Eventos recentes"]
    vals=[str(data[k]) for k in ["repos","followers","recent"]] if data else ["—","—","—"]
    for i,(label,val) in enumerate(zip(labels,vals)):
        x=26+i*306
        b.extend([rect(x,46,292,68,PANEL,9),text(x+14,69,label,13,MUTED),text(x+14,100,val,26,INK,700)])
    if not data:
        b.extend([text(26,157,"Aguardando a primeira sincronização com o GitHub.",19,INK,700),
                  text(26,186,"Ative o workflow para gerar o gráfico de atividade pública automaticamente.",13,MUTED),
                  text(26,238,"Nenhuma estatística é estimada ou preenchida artificialmente.",12,MUTED)])
    else:
        b.append(text(26,141,"Eventos públicos por dia · últimos 30 dias",13,MUTED,700))
        max_count=max(data["counts"],default=0)
        for i,n in enumerate(data["counts"]):
            x=35+i*30; y=208; h=0 if n==0 else max(4,round(58*n/max(max_count,1)))
            b.extend([f'<path d="M{x} {y} l11 -6 l13 6 l-11 6 Z" fill="#244052"/>'])
            if h:
                b.extend([f'<path d="M{x} {y} l13 6 v{-h} l-13 -6 Z" fill="#178f8b"/>',
                          f'<path d="M{x+13} {y+6} l11 -6 v{-h} l-11 6 Z" fill="#10615f"/>',
                          f'<path d="M{x} {y-h} l11 -6 l13 6 l-11 6 Z" fill="{TEAL}"/>'])
        b.extend([text(27,231,data["days"][0].strftime("%d/%m"),11,MUTED),
                  text(928,231,data["days"][-1].strftime("%d/%m"),11,MUTED,extra='text-anchor="end"'),
                  text(26,250,"API de eventos públicos (até 300 eventos disponíveis) • Atualizado: "+data["updated"],10,MUTED)])
    svg("activity.svg",960,260,b,"Atividade pública do GitHub",
        "Estatísticas públicas reais e gráfico de eventos recentes." if data else "Aguardando sincronização; dados ainda indisponíveis.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true",help="Fetch public GitHub activity")
    args=parser.parse_args()
    banner(); project_cards()
    if not args.live:
        activity()
        return
    # Preserve the last valid snapshot if requests fail. Workflow remains visibly failed.
    try:
        data=live_data()
    except (HTTPError,URLError,TimeoutError,ValueError) as exc:
        raise SystemExit(f"Unable to update public GitHub activity: {type(exc).__name__}")
    activity(data)

if __name__=="__main__":
    main()
