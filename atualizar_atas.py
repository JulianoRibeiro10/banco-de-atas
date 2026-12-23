import requests
import json
from datetime import date, timedelta, datetime

def montar_link(controle):
    try:
        if not controle:
            return ""
        partes = controle.split("-")
        cnpj = partes[0]
        seq_ano = partes[2]  # 000068/2025
        seq_contratacao, ano = seq_ano.split("/")
        seq_ata = partes[3]
        return f"https://pncp.gov.br/app/atas/{cnpj}/{ano}/{int(seq_contratacao)}/{int(seq_ata)}"
    except:
        return ""

hoje = date.today()
amanha_ano = hoje + timedelta(days=365)
# Formato que o PNCP exige: AAAAMMDD
data_inicial = hoje.strftime("%Y%m%d")
data_final = amanha_ano.strftime("%Y%m%d")

url_base = "https://pncp.gov.br/api/consulta/v1/atas"
atas_validas = []

for pagina in range(1, 6):
    params = {
        "pagina": pagina,
        "tamanhoPagina": 50,
        "dataInicial": data_inicial,
        "dataFinal": data_final
    }
    try:
        r = requests.get(url_base, params=params, timeout=30)
        dados = r.json()
        itens = dados.get("data", [])
        print(f"Pagina {pagina}: {len(itens)} atas")
        if not itens:
            break
        for item in itens:
            fim = item.get("dataVigenciaFim") or item.get("dataFimVigencia") or ""
            # So vigentes
            if fim:
                try:
                    data_fim = datetime.strptime(fim[:10], "%Y-%m-%d").date()
                    if data_fim < hoje:
                        continue
                except:
                    pass
            controle = item.get("numeroControle") or item.get("numeroControlePNCP") or ""
            atas_validas.append({
                "numero": item.get("numeroAtaRegistroPreco") or item.get("numeroAta") or "",
                "orgao": item.get("orgaoCompra") or item.get("nomeOrgao") or "",
                "objeto": str(item.get("objetoCompra") or item.get("objeto") or "")[:250],
                "dataFim": fim[:10],
                "link": montar_link(controle),
                "numeroControle": controle
            })
    except Exception as e:
        print("Erro:", e)
        break

with open("atas.json", "w", encoding="utf-8") as f:
    json.dump(atas_validas, f, ensure_ascii=False, indent=2)

print(f"Salvas {len(atas_validas)} atas vigentes")
