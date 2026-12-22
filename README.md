# São Caetano do Sul em números

Painel interativo com indicadores do Censo 2022 (IBGE) para os 15 bairros de São Caetano do Sul (SP):
população, densidade, domicílios, idade e renda.

## Ver o painel no computador

**No Windows:** dê dois cliques em `iniciar_painel.bat`. Na primeira vez ele instala o que falta no `.venv`.
O painel abre no navegador, em http://localhost:8501. Para encerrar, feche a janela preta.

**Pelo terminal:**

```
pip install -r painel/requirements.txt
streamlit run painel/app.py
```

## O que há aqui

| Caminho | O que é |
|---|---|
| `painel/app.py` | O painel, em Streamlit |
| `painel/requirements.txt` | O que o painel precisa para rodar |
| `dados/` | Arquivos pequenos, só de São Caetano, que o painel lê |
| `preparar_dados.py` | Gera a pasta `dados` a partir dos originais do IBGE |
| `analise_exploratoria.ipynb` | Análise exploratória dos dados |
| `requirements.txt` | O que o notebook e o `preparar_dados.py` precisam |

## Atualizar os dados

Só é preciso quando o IBGE publicar uma versão nova. Baixe os originais, descompacte na raiz da pasta e rode
`python preparar_dados.py`. Eles não vão para o repositório.

| Arquivo | Onde baixar, a partir de https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/ |
|---|---|
| `Agregados_por_bairros_caracteristicas_domicilio1_*.csv` | `Agregados_por_Setores_Censitarios/Agregados_por_Bairro_csv/` |
| `Agregados_por_bairros_demografia_BR.csv` | `Agregados_por_Setores_Censitarios/Agregados_por_Bairro_csv/` |
| `Agregados_por_bairros_renda_responsavel_BR.csv` | `Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/` |
| `Agregados_por_municipios_renda_responsavel_BR.csv` | `Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/` |
| `SP_bairros/SP_bairros_CD2022.shp` e os arquivos que o acompanham | Malha de bairros do Censo 2022, no portal de malhas do IBGE |

## Fonte

IBGE, Censo Demográfico 2022. As definições dos indicadores e as limitações estão em "Sobre os dados", no painel.
