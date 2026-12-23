import requests
import json
from datetime import datetime, date

# Busca atas no PNCP - últimos 30 dias, página por página
url_base = "https://pncp.gov.br/api/consulta/v1/atas"
atas_validas = []
pagina = 1

while pagina <= 10:
    params = {
        "pagina": pagina,
        "tamanhoPagina": 100,
        "dataInicial": "2025-01-01",
        "dataFinal": date.today().strftime("%Y-%m-%d")
    }
    try:
        r = requests.get(url_base, params=params, timeout=30)
        dados = r.json()
        itens = dados.get("data", [])
        if not itens:
            break
        for item in itens:
            # Pega data de fim da vigência
            fim = item.get("dataFimVigencia") or item.get("vigenciaFim") or ""
            if fim:
                try:
                    data_fim = datetime.strptime(fim[:10], "%Y-%m-%d").date()
                    if data_fim < date.today():
                        continue
                except:
                    pass
            atas_validas.append({
                "numero": item.get("numeroAta", ""),
                "orgao": item.get("orgaoEntidade", {}).get("razaoSocial", "") if isinstance(item.get("orgaoEntidade"), dict) else str(item.get("orgaoEntidade", "")),
                "objeto": item.get("objeto", "")[:200],
                "dataFim": fim[:10],
                "link": f"https://pncp.gov.br/app/atas/{item.get('numeroControlePNCP','').split('-')[0]}/{item.get('numeroControlePNCP','').split('/')[1].split('-')[0]}/{int(item.get('numeroControlePNCP','').split('-')[2].split('/')[0])}/{int(item.get('numeroControlePNCP','').split('-')[-1])}" if item.get('numeroControlePNCP') else "",
                "numeroControle": item.get("numeroControlePNCP", "")
            })
        pagina += 1
    except Exception as e:
        print("Erro:", e)
        break

with open("atas.json", "w", encoding="utf-8") as f:
    json.dump(atas_validas, f, ensure_ascii=False, indent=2)

print(f"Salvas {len(atas_validas)} atas vigentes")
