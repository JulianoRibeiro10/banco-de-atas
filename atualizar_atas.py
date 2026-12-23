import requests, json, os, time
from datetime import date, datetime

hoje = date.today()
data_inicial = hoje.strftime("%Y%m%d")
data_final = (hoje + timedelta(days=7)).strftime("%Y%m%d") if False else hoje.strftime("%Y%m%d")
# Corrigido: janela de 7 dias
from datetime import timedelta
data_final = (hoje + timedelta(days=7)).strftime("%Y%m%d")

# Carrega o que ja tem - nunca zera
atas_validas = []
if os.path.exists("atas.json"):
    try:
        atas_validas = json.load(open("atas.json", encoding="utf-8"))
    except:
        atas_validas = []
print(f"Ja tenho {len(atas_validas)} atas salvas")

# Tira as vencidas
antes = len(atas_validas)
atas_validas = [a for a in atas_validas if (a.get("dataFim") or "9999") >= hoje.strftime("%Y-%m-%d")]
print(f"Removidas {antes - len(atas_validas)} vencidas")

ja_tem = {a.get("numeroControle") for a in atas_validas}
headers = {"User-Agent": "Mozilla/5.0", "accept": "application/json"}
novas = 0

# SEMPRE DA PAGINA 1 - pega as mais novas
for pagina in range(1, 6):
    try:
        r = requests.get("https://pncp.gov.br/api/consulta/v1/atas",
            params={"pagina": pagina, "tamanhoPagina": 50, "dataInicial": data_inicial, "dataFinal": data_final},
            headers=headers, timeout=60)
        itens = r.json().get("data", [])
        print(f"Pagina {pagina}: {len(itens)} atas")
        if not itens:
            break
        for item in itens:
            if item.get("possibilidadeAdesao") is False:
                continue
            if item.get("cancelado") is True:
                continue
            controle = item.get("numeroControlePNCPAta") or ""
            if not controle or controle in ja_tem:
                continue
            try:
                partes = controle.split("-")
                cnpj = partes[0]
                seq_contrat, ano = partes[2].split("/")
                seq_ata = partes[3]
                link = f"https://pncp.gov.br/app/atas/{cnpj}/{ano}/{int(seq_contrat)}/{int(seq_ata)}"
            except:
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
            ja_tem.add(controle)
            novas += 1
        time.sleep(1)
    except Exception as e:
        print(f"Erro pagina {pagina}: {e}")
        break

json.dump(atas_validas, open("atas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"Adicionadas {novas} novas. Total agora: {len(atas_validas)}")
