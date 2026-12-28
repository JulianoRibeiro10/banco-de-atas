name: Atualizar Atas

on:
  schedule:
    - cron: '0 6 * * *'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  atualizar:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Instalar dependências
        run: pip install requests

      - name: Buscar Atas PNCP
        run: |
          cat > buscar.py << 'PY'
          import requests, json, time
          from datetime import datetime, date, timedelta

          hoje = date.today()
          hoje_iso = hoje.isoformat()

          headers = {
              "Accept": "application/json",
              "User-Agent": "Mozilla/5.0 (Prefeitura-Banco-Atas)"
          }
          session = requests.Session()
          session.headers.update(headers)

          def get_com_retry(url, params=None, tentativas=5):
              for t in range(tentativas):
                  try:
                      r = session.get(url, params=params, timeout=120)
                      if r.status_code == 200:
                          return r
                      print(f"Tentativa {t+1} status {r.status_code} pagina {params.get('pagina')}")
                  except Exception as e:
                      print(f"Tentativa {t+1} erro: {e}")
                  time.sleep(10 * (t + 1))  # 10s, 20s, 30s...
              return None

          def data_valida(data_str):
              # CORREÇÃO 2: descarta data absurda tipo 7203-07-27
              try:
                  d = datetime.strptime(data_str[:10], "%Y-%m-%d").date()
                  if d.year < 2020 or d.year > 2100:
                      return None
                  return d
              except:
                  return None

          atas = []
          vistos = set()

          # CORREÇÃO 1: busca mês a mês, não o ano inteiro de uma vez
          # Isso evita o timeout do PNCP
          for meses_atras in range(12, -1, -1):
              # Primeiro dia do mês
              ano_mes = hoje.replace(day=1) - timedelta(days=meses_atras*30)
              # Simplifica: usa janela de 30 dias por vez
              fim_janela = hoje - timedelta(days=meses_atras*30)
              inicio_janela = fim_janela - timedelta(days=30)
              di = inicio_janela.strftime("%Y%m%d")
              df = fim_janela.strftime("%Y%m%d")

              pagina = 1
              while pagina <= 20:
                  url = "https://pncp.gov.br/api/consulta/v1/atas"
                  params = {"dataInicial": di, "dataFinal": df, "pagina": pagina, "tamanhoPagina": 50}
                  r = get_com_retry(url, params)
                  if not r:
                      print(f"Falha janela {di}-{df} pag {pagina}, pulando janela")
                      break
                  try:
                      dados = r.json()
                  except:
                      print(f"Resposta nao-JSON janela {di}")
                      break

                  itens = dados.get("data", [])
                  if pagina == 1 and meses_atras == 12 and itens:
                      print(f"EXEMPLO ATA: {json.dumps(itens[0], ensure_ascii=False)[:1500]}")
                  if not itens:
                      break

                  for a in itens:
                      try:
                          # Chave unica pra não duplicar
                          chave = f"{a.get('cnpjOrgao')}-{a.get('anoAta')}-{a.get('sequencialAta')}-{a.get('numeroAtaRegistroPreco')}"
                          if chave in vistos:
                              continue
                          vistos.add(chave)

                          d_inicio = data_valida(a.get("dataVigenciaInicio") or a.get("dataAssinatura") or "")
                          d_fim = data_valida(a.get("dataVigenciaFim") or "")

                          # Se fim invalido, tenta corrigir: inicio + 12 meses
                          if not d_fim and d_inicio:
                              d_fim = d_inicio + timedelta(days=365)
                          if not d_fim or d_fim < hoje:
                              continue  # vencida ou invalida = descarta

                          # CORREÇÃO 2: NÃO calcula prorrogada por >365 dias
                          # Usa o campo real do PNCP, se existir
                          prorrogada = a.get("prorrogada") or a.get("ataProrrogada") or False
                          # Se vier como string
                          if isinstance(prorrogada, str):
                              prorrogada = prorrogada.lower() in ["true", "sim", "s", "1"]

                          cnpj = (a.get("cnpjOrgao") or "").replace(".", "").replace("/", "").replace("-", "")
                          ano = a.get("anoAta") or ""
                          # CORREÇÃO 3: fallback do sequencial
                          seq = a.get("sequencialAta") or a.get("sequencial") or ""
                          numero = a.get("numeroAtaRegistroPreco") or a.get("numeroAta") or ""
                          # Se seq vazio, usa o numero
                          seq_final = seq if seq else numero

                          orgao = a.get("nomeOrgao") or a.get("orgaoCompra") or ""
                          objeto = a.get("objetoContratacao") or a.get("objetoCompra") or ""
                          link = f"https://pncp.gov.br/app/atas/{cnpj}/{ano}/{seq_final}"

                          atas.append({
                              "numero": str(numero),
                              "objeto": objeto[:500],
                              "orgao": orgao,
                              "dataInicio": d_inicio.isoformat() if d_inicio else "",
                              "dataFim": d_fim.isoformat(),
                              "adesao": "Permitida" if a.get("possibilidadeAdesao") else "Não informado",
                              "link": link,
                              "prorrogada": bool(prorrogada),
                              "itensTexto": ""
                          })
                      except Exception as e:
                          print(f"Erro item: {e}")
                          continue

                  print(f"Janela {di} pag {pagina} total {len(atas)}")
                  if pagina >= dados.get("totalPaginas", 1):
                      break
                  pagina += 1
                  time.sleep(2)  # respira entre paginas

          if len(atas) == 0:
              print("ERRO: 0 atas - mantendo atas.json antigo.")
              exit(0)

          with open("atas.json", "w", encoding="utf-8") as f:
              json.dump(atas, f, ensure_ascii=False, indent=2)
          print(f"TOTAL FINAL: {len(atas)} atas salvas")
          print(f"Prorrogadas: {sum(1 for x in atas if x['prorrogada'])}")
          PY
          python buscar.py

      - name: Commit
        run: |
          git config user.name "github-actions"
          git config user.email "actions@github.com"
          git add atas.json
          git commit -m "Atualizar atas" || echo "Sem mudanças"
          git push
