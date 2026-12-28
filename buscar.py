import requests, json, time, os
from datetime import datetime, date, timedelta

hoje = date.today()
limite_12m = hoje - timedelta(days=365)
session = requests.Session()
session.headers.update({"Accept": "application/json", "User-Agent": "Mozilla/5.0"})

def get_com_retry(url, params):
    for t in range(3):
        try:
            r = session.get(url, params=params, timeout=60)
            print(f"Tentativa {t+1}: status={r.status_code} url={r.url[:250]}")
            if r.status_code == 200:
                return r
            else:
                print(f"ERRO PNCP corpo: {r.text[:1000]}")
        except Exception as e:
            print(f"Tentativa {t+1} EXCECAO: {e}")
        time.sleep(5 * (t + 1))
    print("FALHOU 3 vezes, desistindo dessa pagina")
    return None

def parse_data(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except:
        return None

def extrai_seq(a):
    c = a.get("numeroControlePNCPAta") or ""
    if "/" in c and "-" in c.split("/")[-1]:
        return c.split("/")[-1].split("-")[-1]
    return ""

# Comeca da janela MAIS NOVA (mes atual) e volta para tras
janelas = []
for m in range(0, 13):
    fim = hoje - timedelta(days=m*30)
    ini = fim - timedelta(days=30)
    janelas.append((ini.strftime("%Y%m%d"), fim.strftime("%Y%m%d")))

progresso = {"janela": 0, "pagina": 1}
if os.path.exists("progresso.json"):
    try:
        _p = json.load(open("progresso.json", encoding="utf-8"))
        if isinstance(_p, dict) and "janela" in _p and "pagina" in _p:
            progresso = _p
        else:
            print("progresso.json velho, comecando do inicio sem apagar as atas")
    except:
        pass

atas = []
vistos = {}
if os.path.exists("atas.json"):
    try:
        atas = json.load(open("atas.json", encoding="utf-8"))
        for i, x in enumerate(atas):
            vistos[x.get("link", "")] = i
    except:
        atas = []

atas = [x for x in atas if not (parse_data(x.get("dataFim") or "") and parse_data(x.get("dataFim")) < hoje) and not (parse_data(x.get("dataInicio") or "") and parse_data(x.get("dataInicio")) < limite_12m and not x.get("indeterminada"))]
vistos = {x.get("link", ""): i for i, x in enumerate(atas)}
print(f"Mantidas {len(atas)} atas")

if progresso.get("janela", 0) >= len(janelas):
    print("Ciclo completo - volta pro inicio mantendo as atas")
    progresso = {"janela": 0, "pagina": 1}

janela_idx = progresso.get("janela", 0)
pagina_atual = progresso.get("pagina", 1)
di, df = janelas[janela_idx]
print(f"Continuando janela {janela_idx+1}/{len(janelas)} pag {pagina_atual} periodo {di} a {df}")

for _ in range(4):
    r = get_com_retry("https://pncp.gov.br/api/consulta/v1/atas", {"dataInicial": di, "dataFinal": df, "pagina": pagina_atual, "tamanhoPagina": 50})
    if not r:
        print("Sem resposta do PNCP, parando sem apagar nada e sem avancar o progresso")
        break
    try:
        dados = r.json()
    except Exception as e:
        print(f"Erro ao ler JSON: {e} texto: {r.text[:500]}")
        break
    itens = dados.get("data", [])
    total_pag = dados.get("totalPaginas", 1)
    print(f"Pag {pagina_atual}/{total_pag} veio {len(itens)}")
    if not itens:
        janela_idx += 1
        pagina_atual = 1
        if janela_idx >= len(janelas):
            break
        di, df = janelas[janela_idx]
        continue
    for a in itens:
        cnpj = str(a.get("cnpjOrgao") or "").replace(".", "").replace("/", "").replace("-", "")
        ano = a.get("anoAta") or ""
        seq = extrai_seq(a)
        if not cnpj or not seq:
            continue
        link = f"https://pncp.gov.br/app/atas/{cnpj}/{ano}/{seq}"
        d_ini = parse_data(a.get("vigenciaInicio") or a.get("dataAssinatura") or "")
        d_fim_raw = parse_data(a.get("vigenciaFim") or "")
        indet = bool(d_fim_raw and d_fim_raw.year > 2100)
        d_fim = None if indet else d_fim_raw
        if d_fim and d_fim < hoje:
            continue
        if d_ini and d_ini < limite_12m and not indet:
            continue
        novo = {"numero": str(a.get("numeroAtaRegistroPreco") or ""), "objeto": (a.get("objetoContratacao") or "")[:500], "orgao": a.get("nomeOrgao") or "", "dataInicio": d_ini.isoformat() if d_ini else "", "dataFim": d_fim.isoformat() if d_fim else "", "indeterminada": indet, "adesao": "Permitida" if a.get("possibilidadeAdesao") else "Nao informado", "link": link, "prorrogada": False, "itensTexto": ""}
        if link in vistos:
            atas[vistos[link]] = novo
        else:
            vistos[link] = len(atas)
            atas.append(novo)
    pagina_atual += 1
    if pagina_atual > total_pag:
        janela_idx += 1
        pagina_atual = 1
        if janela_idx >= len(janelas):
            break
        di, df = janelas[janela_idx]
    time.sleep(2)

atas = sorted(atas, key=lambda x: x.get("dataInicio", ""), reverse=True)[:2500]
json.dump({"janela": janela_idx, "pagina": pagina_atual}, open("progresso.json", "w", encoding="utf-8"))
json.dump(atas, open("atas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"FIM: janela {janela_idx} pag {pagina_atual} total {len(atas)}")
