import requests
import json
from datetime import date, datetime

def montar_link(controle):
    # Ex: 06554869000164-1-000068/2025-000016 -> https://pncp.gov.br/app/atas/06554869000164/2025/68/16
    try:
        if not controle:
            return ""
        partes = controle.split("-")
        cnpj = partes[0]
        ano_seq = partes[2]  # 000068/2025
        seq_contratacao, ano = ano_seq.split("/")
        seq_ata = partes[3]
        return f"https://pncp.gov.br/app/atas/{cnpj}/{ano}/{int(seq_contratacao)}/{int(seq_ata)}"
    except:
        return ""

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
            fim = item.get("dataFimVigencia") or item.get("vigenciaFim") or ""
            if fim:
                try:
                    data_fim = datetime.strptime(fim[:10], "%Y-%m-%d").date()
                    if data_fim < date.today():
                        continue
                except:
                    pass
            controle = item.get("numeroControlePNCP", "")
            orgao = item.get("orgaoEntidade", {})
            if isinstance(orgao, dict):
                nome_orgao = orgao.get("razaoSocial", "")
            else:
                nome_orgao = str(orgao)
            atas_validas.append({
                "numero": item.get("numeroAta", ""),
                "orgao": nome_orgao,
                "objeto": str(item.get("objeto", ""))[:200],
                "dataFim": fim[:10],
                "link": montar_link(controle),
                "numeroControle": controle
            })
        pagina += 1
    except Exception as e:
        print("Erro:", e)
        break

with open("atas.json", "w", encoding="utf-8") as f:
    json.dump(atas_validas, f, ensure_ascii=False, indent=2)

print(f"Salvas {len(atas_validas)} atas vigentes")
