import requests, json, os, time
from datetime import date, timedelta

hoje = date.today()
data_inicial = hoje.strftime("%Y%m%d")
data_final = (hoje + timedelta(days=7)).strftime("%Y%m%d")

pagina_inicio = 1
if os.path.exists("progresso.json"):
    try: pagina_inicio = json.load(open("progresso.json", encoding="utf-8")).get("proxima_pagina", 1)
    except: pagina_inicio = 1

atas_validas = []
if os.path.exists("atas.json"):
    try: atas_validas = json.load(open("atas.json", encoding="utf-8"))
    except: atas_validas = []
# Limpa a ata quebrada antiga
atas_validas = [a for a in atas_validas if a.get("numeroControle")]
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
            pagina_inicio = 1
            break
        for item in itens:
            # So descarta quem NAO permite adesao
            if item.get("possibilidadeAdesao") is False:
                continue
            # Descarta cancelada
            if item.get("cancelado") is True:
                continue
            controle = item.get("numeroControlePNCPAta") or ""
            if not controle:
                continue
            # Link igual da sua foto: CNPJ / Ano / SeqCompra / SeqAta
            try:
                partes = controle.split("-")
                cnpj = partes[0]
                seq_contrat, ano = partes[2].split("/")
                seq_ata = partes[3]
                link = f"https://pncp.gov.br/app/atas/{cnpj}/{ano}/{int(seq_contrat)}/{int(seq_ata)}"
            except:
                continue
            if any(a.get("numeroControle") == controle for a in atas_validas):
                continue
            atas_validas.append({
                "numero": str(item.get("numeroAtaRegistroPreco") or ""),
                "orgao": str(item.get("nomeOrgao") or ""),
                "objeto": str(item.get("objetoContratacao") or "")[:250],
                "dataFim": str(item.get("vigenciaFim") or "")[:10],
                "link": link,
                "numeroControle": controle,
                "adesao": "Sim" if item.get("possibilidadeAdesao") is True else "Não informado"
            })
            novas += 1
        pagina_inicio = pagina + 1
        time.sleep(1)
    except Exception as e:
        print(f"Erro pagina {pagina}: {e}")
        break

json.dump(atas_validas, open("atas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump({"proxima_pagina": pagina_inicio}, open("progresso.json", "w", encoding="utf-8"))
print(f"Adicionadas {novas} novas. Total: {len(atas_validas)}. Proxima: {pagina_inicio}")
