import requests, json, os, time
from datetime import date, timedelta, datetime

def montar_link(controle):
    try:
        if not controle: return ""
        p = controle.split("-")
        seq, ano = p[2].split("/")
        return f"https://pncp.gov.br/app/atas/{p[0]}/{ano}/{int(seq)}/{int(p[3])}"
    except: return ""

hoje = date.today()
data_inicial = hoje.strftime("%Y%m%d")
data_final = (hoje + timedelta(days=7)).strftime("%Y%m%d")

# Le onde parou
pagina_inicio = 1
if os.path.exists("progresso.json"):
    try:
        with open("progresso.json", encoding="utf-8") as f:
            pagina_inicio = json.load(f).get("proxima_pagina", 1)
    except: pagina_inicio = 1

# Le as atas que ja tem
atas_validas = []
if os.path.exists("atas.json"):
    try:
        with open("atas.json", encoding="utf-8") as f:
            atas_validas = json.load(f)
    except: atas_validas = []

print(f"Comecando da pagina {pagina_inicio}, ja tenho {len(atas_validas)} atas")

headers = {"User-Agent": "Mozilla/5.0", "accept": "application/json"}
novas = 0
for pagina in range(pagina_inicio, pagina_inicio + 3):
    try:
        r = requests.get("https://pncp.gov.br/api/consulta/v1/atas",
            params={"pagina": pagina, "tamanhoPagina": 50, "dataInicial": data_inicial, "dataFinal": data_final},
            headers=headers, timeout=60)
        itens = r.json().get("data", [])
        print(f"Pagina {pagina}: {len(itens)} atas")
        if not itens:
            print("Acabou, voltando para pagina 1")
            pagina_inicio = 1
            break
        for item in itens:
            fim = item.get("dataVigenciaFim") or ""
            controle = item.get("numeroControle") or ""
            # Nao duplicar
            if any(a.get("numeroControle") == controle for a in atas_validas):
                continue
            atas_validas.append({
                "numero": item.get("numeroAtaRegistroPreco") or "",
                "orgao": item.get("orgaoCompra") or "",
                "objeto": str(item.get("objetoCompra") or "")[:250],
                "dataFim": fim[:10],
                "link": montar_link(controle),
                "numeroControle": controle
            })
            novas += 1
        pagina_inicio = pagina + 1
        time.sleep(1)
    except Exception as e:
        print(f"Erro pagina {pagina}: {e}")
        break

# Salva tudo
with open("atas.json", "w", encoding="utf-8") as f:
    json.dump(atas_validas, f, ensure_ascii=False, indent=2)
with open("progresso.json", "w", encoding="utf-8") as f:
    json.dump({"proxima_pagina": pagina_inicio}, f)

print(f"Adicionadas {novas} novas. Total agora: {len(atas_validas)}. Proxima pagina: {pagina_inicio}")
