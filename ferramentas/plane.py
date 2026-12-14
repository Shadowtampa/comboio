#!/usr/bin/env python3
"""Ferramentas do Comboio para o Plane: criar o projeto padrão e migrar um GitHub Project.

Roda na máquina do dono (precisa alcançar o Plane), não no repositório instrumentado.

    export PLANE_URL=https://plane.exemplo.dev PLANE_WORKSPACE=slug PLANE_API_KEY=...
    ferramentas/plane.py criar-projeto LIMP "Lugom Limpezas"
    ferramentas/plane.py migrar LIMP --repo OWNER/REPO --project OWNER/7            # simulação
    ferramentas/plane.py migrar LIMP --repo OWNER/REPO --project OWNER/7 --aplicar
    ferramentas/plane.py fechar-github LIMP --repo OWNER/REPO --project OWNER/7 [--aplicar]

criar-projeto é idempotente: cria o que falta (estados, labels) e apaga os estados fora do padrão.
migrar leva só as issues abertas do quadro e é idempotente (external_id = OWNER/REPO#N).
Épico (milestone) vira módulo com o mesmo nome e descrição.
fechar-github é o corte: fecha as issues migradas como "not planned" com o link do card,
desliga a aba Issues e fecha o Project. Só depois do PR que troca os scripts estar em alpha.
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

# Estados do Comboio, iguais em todo projeto (Aprovado fica vazio onde não há produção).
ESTADOS = [
    ("Backlog", "backlog", "#9AA4BC"),
    ("Pronto", "unstarted", "#3F76FF"),
    ("Fazendo", "started", "#F59E0B"),
    ("PR ABERTO", "started", "#8B5CF6"),
    ("Homologação", "started", "#0EA5E9"),
    ("Aprovado", "started", "#10B981"),
    ("Finalizado", "completed", "#16A34A"),
    ("Descartado", "cancelled", "#6B7280"),
]
# Colunas antigas dos quadros do GitHub que não existem mais.
COLUNA_ANTIGA = {
    "Priorizada": ("Pronto", "high"),
    "Publicação": ("Aprovado", None),
    "Ready": ("Pronto", None),
    "In progress": ("Fazendo", None),
    "In review": ("PR ABERTO", None),
    "Todo": ("Backlog", None),
    "In Progress": ("Fazendo", None),
}
PRIORIDADE = {"P0": "urgent", "P1": "high", "P2": "medium"}


def env(nome):
    v = os.environ.get(nome)
    if not v:
        sys.exit(f"Falta a variável {nome}.")
    return v


def api(method, path, body=None, tentativas=5):
    base = f"{env('PLANE_URL').rstrip('/')}/api/v1/workspaces/{env('PLANE_WORKSPACE')}"
    req = urllib.request.Request(
        base + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"X-API-Key": env("PLANE_API_KEY"), "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        if e.code == 429 and tentativas > 0:  # limite da chave: ~60 por minuto
            time.sleep(min(max(int(e.headers.get("Retry-After") or 20), 5), 65))
            return api(method, path, body, tentativas - 1)
        sys.exit(f"{method} {path} -> {e.code}: {e.read().decode()[:400]}")


def lista(path):
    d = api("GET", path)
    return d["results"] if isinstance(d, dict) and "results" in d else d


def projeto(ident):
    for p in lista("/projects/"):
        if p["identifier"] == ident:
            return p
    return None


def gh(*args, tentativas=3):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode == 0:
        return r.stdout
    if tentativas > 1:  # a rede até o GitHub às vezes dá timeout
        time.sleep(5)
        return gh(*args, tentativas=tentativas - 1)
    sys.exit(f"gh {' '.join(args)}: {r.stderr.strip()}")


def criar_projeto(a):
    p = projeto(a.id)
    if p:
        print(f"projeto {a.id} já existe")
        if not p.get("module_view"):
            api("PATCH", f"/projects/{p['id']}/", {"module_view": True})
    else:
        p = api("POST", "/projects/", {
            "name": a.nome, "identifier": a.id, "network": 2,
            "description": a.descricao or f"Quadro do {a.nome} (Comboio). Código, PR e CI no GitHub.",
            "cycle_view": False, "module_view": True, "page_view": True, "issue_views_view": True,
        })
        print(f"projeto {a.id} criado")
    pid = p["id"]
    estados = {s["name"]: s for s in lista(f"/projects/{pid}/states/")}
    for i, (nome, grupo, cor) in enumerate(ESTADOS):
        seq = (i + 1) * 10000
        if nome in estados:
            s = estados[nome]
            if s["group"] != grupo or s.get("sequence") != seq:
                api("PATCH", f"/projects/{pid}/states/{s['id']}/", {"group": grupo, "sequence": seq})
        else:
            estados[nome] = api("POST", f"/projects/{pid}/states/",
                                {"name": nome, "group": grupo, "color": cor, "sequence": seq})
    if not estados["Backlog"].get("default"):
        api("PATCH", f"/projects/{pid}/states/{estados['Backlog']['id']}/", {"default": True})
    padrao = {n for n, _, _ in ESTADOS}
    for nome, s in estados.items():
        if nome not in padrao:
            api("DELETE", f"/projects/{pid}/states/{s['id']}/")
    print("  estados: " + ", ".join(n for n, _, _ in ESTADOS))


def itens_do_quadro(dono_numero):
    dono, numero = dono_numero.split("/")
    d = json.loads(gh("project", "item-list", numero, "--owner", dono, "--limit", "1000", "--format", "json"))
    return d["items"]


def md_html(md):
    """Markdown simples para HTML: o Plane guarda HTML. Blocos de código e parágrafos."""
    partes, saida = re.split(r"(```.*?```)", md or "", flags=re.S), []
    for p in partes:
        if p.startswith("```"):
            corpo = p.strip("`").split("\n", 1)[-1]
            saida.append(f"<pre><code>{html.escape(corpo)}</code></pre>")
            continue
        for bloco in re.split(r"\n\s*\n", p.strip()):
            if not bloco:
                continue
            t = html.escape(bloco)
            t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
            t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
            m = re.match(r"(#{1,3}) (.*)", t)
            if m and "\n" not in t:
                n = len(m.group(1)) + 1
                saida.append(f"<h{n}>{m.group(2)}</h{n}>")
            elif all(re.match(r"\s*[-*] ", l) for l in t.splitlines()):
                itens = "".join(f"<li><p>{re.sub(r'^\s*[-*] ', '', l)}</p></li>" for l in t.splitlines())
                saida.append(f"<ul>{itens}</ul>")
            else:
                saida.append("<p>" + t.replace("\n", "<br>") + "</p>")
    return "".join(saida)


def migrar(a):
    p = projeto(a.id) or sys.exit(f"Projeto {a.id} não existe: rode criar-projeto antes.")
    pid = p["id"]
    estados = {s["name"]: s["id"] for s in lista(f"/projects/{pid}/states/")}
    labels = {l["name"]: l["id"] for l in lista(f"/projects/{pid}/labels/")}
    ja = {i.get("external_id"): i for i in lista(f"/projects/{pid}/issues/?per_page=1000")}
    abertos = json.loads(gh("issue", "list", "-R", a.repo, "--state", "open", "--limit", "1000",
                            "--json", "number,title,body,labels,url,milestone"))
    por_numero = {i["number"]: i for i in abertos}
    modulos = {m["name"]: m["id"] for m in lista(f"/projects/{pid}/modules/")}
    descricoes = {m["title"]: m.get("description") or "" for m in json.loads(
        gh("api", f"repos/{a.repo}/milestones?state=all&per_page=100"))}

    def no_modulo(iid, n):
        """Épico = milestone no GitHub, módulo no Plane (mesmo nome e descrição)."""
        ms = (por_numero[n].get("milestone") or {}).get("title")
        if not ms:
            return
        print(f"    módulo: {ms}")
        if not a.aplicar:
            return
        if ms not in modulos:
            modulos[ms] = api("POST", f"/projects/{pid}/modules/",
                              {"name": ms, "description": descricoes.get(ms, "")})["id"]
        ja_no = {x.get("issue") or x.get("id") for x in lista(f"/projects/{pid}/modules/{modulos[ms]}/module-issues/")}
        if iid not in ja_no:
            api("POST", f"/projects/{pid}/modules/{modulos[ms]}/module-issues/", {"issues": [iid]})
    for item in itens_do_quadro(a.project):
        c = item.get("content", {})
        if c.get("type") != "Issue" or item.get("repository", "").rstrip("/").split("github.com/")[-1] != a.repo:
            continue
        n = c["number"]
        if n not in por_numero:
            continue  # fechada: fica como histórico no GitHub
        ext = f"{a.repo}#{n}"
        coluna = item.get("status") or "Backlog"
        coluna, prio = COLUNA_ANTIGA.get(coluna, (coluna, None))
        if coluna not in estados:
            sys.exit(f"#{n}: coluna '{coluna}' sem estado no Plane.")
        prio = PRIORIDADE.get(item.get("priority") or "", prio) or "none"
        nomes = [l["name"] for l in por_numero[n]["labels"]]
        if item.get("size"):
            nomes.append(f"tamanho:{item['size']}")
        if ext in ja:
            print(f"  #{n} já migrada: {a.id}-{ja[ext]['sequence_id']}")
            no_modulo(ja[ext]["id"], n)
            continue
        print(f"  #{n} [{item.get('status') or 'sem status'} → {coluna}, {prio}] {c['title']}")
        if not a.aplicar:
            continue
        for nome in nomes:
            if nome not in labels:
                labels[nome] = api("POST", f"/projects/{pid}/labels/", {"name": nome})["id"]
        url = por_numero[n]["url"]
        corpo = {
            "name": c["title"],
            "description_html": f'<p>Origem: <a href="{url}">GitHub #{n}</a></p>' + md_html(por_numero[n]["body"]),
            "state": estados[coluna], "priority": prio, "labels": [labels[x] for x in nomes],
            "external_source": "github", "external_id": ext,
        }
        for campo, chave in (("start_date", "start date"), ("target_date", "target date")):
            if item.get(chave):
                corpo[campo] = item[chave]
        novo = api("POST", f"/projects/{pid}/issues/", corpo)
        api("POST", f"/projects/{pid}/issues/{novo['id']}/links/", {"url": url, "title": f"GitHub #{n}"})
        print(f"    → {a.id}-{novo['sequence_id']}")
        no_modulo(novo["id"], n)
    if not a.aplicar:
        print("Simulação. Rode de novo com --aplicar.")


def fechar_github(a):
    p = projeto(a.id) or sys.exit(f"Projeto {a.id} não existe.")
    base = env("PLANE_URL").rstrip("/") + f"/{env('PLANE_WORKSPACE')}/browse"
    for i in lista(f"/projects/{p['id']}/issues/?per_page=1000"):
        ext = i.get("external_id") or ""
        if not ext.startswith(a.repo + "#"):
            continue
        n = ext.split("#")[1]
        if json.loads(gh("issue", "view", n, "-R", a.repo, "--json", "state"))["state"] != "OPEN":
            continue
        card = f"{a.id}-{i['sequence_id']}"
        print(f"  fechar #{n} → {card}")
        if a.aplicar:
            gh("issue", "close", n, "-R", a.repo, "--reason", "not planned",
               "--comment", f"Migrada para o Plane: {card} ({base}/{card}/). O quadro agora é o Plane.")
    dono, numero = a.project.split("/")
    print(f"  desligar Issues de {a.repo} e fechar o Project {a.project}")
    if a.aplicar:
        gh("repo", "edit", a.repo, "--enable-issues=false")
        gh("project", "close", numero, "--owner", dono)
    else:
        print("Simulação. Rode de novo com --aplicar.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("criar-projeto")
    c.add_argument("id")
    c.add_argument("nome")
    c.add_argument("--descricao")
    for nome in ("migrar", "fechar-github"):
        m = sub.add_parser(nome)
        m.add_argument("id")
        m.add_argument("--repo", required=True, help="OWNER/REPO")
        m.add_argument("--project", required=True, help="OWNER/NÚMERO do GitHub Project")
        m.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()
    {"criar-projeto": criar_projeto, "migrar": migrar, "fechar-github": fechar_github}[a.cmd](a)


if __name__ == "__main__":
    main()
