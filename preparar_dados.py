"""Gera os arquivos pequenos que o painel usa (pasta "dados") a partir dos originais do IBGE.

Rode na pasta do projeto, com o ambiente do notebook (requirements.txt):
    .venv\\Scripts\\python.exe preparar_dados.py

Os originais (Brasil ou estado inteiro) ficam só no computador. O README diz de onde baixá-los.
"""
import json
import re
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import maximum_inscribed_circle, set_precision
from shapely.geometry import Point, mapping
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "dados"
COD_MUN = "3548807"  # São Caetano do Sul

FAIXAS = {
    "V01031": "0 a 4", "V01032": "5 a 9", "V01033": "10 a 14", "V01034": "15 a 19",
    "V01035": "20 a 24", "V01036": "25 a 29", "V01037": "30 a 39", "V01038": "40 a 49",
    "V01039": "50 a 59", "V01040": "60 a 69", "V01041": "70 ou mais",
}


def ler(padrao: str, chave: str) -> pd.DataFrame:
    """Lê um CSV do IBGE e devolve só as linhas de São Caetano, com as variáveis em número."""
    arquivos = sorted(PASTA.glob(padrao))
    if not arquivos:
        raise SystemExit(f"Falta o arquivo {padrao} em {PASTA}. Veja no README onde baixar.")
    tabela = pd.read_csv(arquivos[-1], sep=";", dtype=str, encoding="latin-1")
    tabela = tabela[tabela[chave].str.startswith(COD_MUN)].set_index(chave).sort_index()
    variaveis = [c for c in tabela.columns if re.fullmatch(r"V\d+", c)]
    # Erro de propósito se aparecer valor omitido por sigilo ("." ou "X"): exige decisão, não um zero.
    return tabela[variaveis].apply(lambda s: pd.to_numeric(s.str.replace(",", ".", regex=False)))


def ler_malha() -> gpd.GeoDataFrame:
    """Malha dos bairros em metros (UTM 23S), com a parte separada de Barcelona passada para o Mauá.

    Essa parte (0,159 km², a 2,7 km do bairro) é um erro da malha do IBGE; ver seção 3.3 do notebook.
    """
    malha = gpd.read_file(PASTA / "SP_bairros" / "SP_bairros_CD2022.shp")
    malha = malha[malha["CD_MUN"] == COD_MUN].set_index("CD_BAIRRO").sort_index().to_crs(31983)
    barcelona = malha.index[malha["NM_BAIRRO"] == "Barcelona"][0]
    maua = malha.index[malha["NM_BAIRRO"] == "Mauá"][0]
    geometria = malha.at[barcelona, "geometry"]
    if geometria.geom_type == "MultiPolygon":
        principal, *separadas = sorted(geometria.geoms, key=lambda g: g.area, reverse=True)
        malha.at[barcelona, "geometry"] = principal
        malha.at[maua, "geometry"] = unary_union([malha.at[maua, "geometry"], *separadas])
    return malha


def main() -> None:
    domicilio = ler("Agregados_por_bairros_caracteristicas_domicilio1_*.csv", "CD_BAIRRO")
    demografia = ler("Agregados_por_bairros_demografia_BR*.csv", "CD_BAIRRO")
    renda = ler("Agregados_por_bairros_renda_responsavel_BR*.csv", "CD_BAIRRO")
    renda_cidade = ler("Agregados_por_municipios_renda_responsavel_BR*.csv", "CD_MUN")
    malha = ler_malha()
    for nome, tabela in {"domicílio": domicilio, "demografia": demografia, "renda": renda}.items():
        if list(tabela.index) != list(malha.index):
            raise SystemExit(f"Os bairros do arquivo de {nome} não batem com os da malha.")

    # Valores que podem ser somados. A linha da cidade é a soma dos bairros.
    base = pd.DataFrame({
        "populacao": demografia["V01006"],
        "domicilios": domicilio["V00001"],
        "moradores_em_domicilios": domicilio["V00005"],
        "pessoas_0_14": demografia[["V01031", "V01032", "V01033"]].sum(axis=1),
        "pessoas_60_mais": demografia[["V01040", "V01041"]].sum(axis=1),
        "area_km2": malha.area / 1e6,
    })
    base.loc[COD_MUN] = base.sum()

    t = base.copy()
    t.insert(0, "nome", malha["NM_BAIRRO"])
    t.loc[COD_MUN, "nome"] = "São Caetano do Sul"
    t["densidade"] = t["populacao"] / t["area_km2"]
    t["moradores_por_domicilio"] = t["moradores_em_domicilios"] / t["domicilios"]
    t["pct_0_14"] = t["pessoas_0_14"] / t["populacao"] * 100
    t["pct_60_mais"] = t["pessoas_60_mais"] / t["populacao"] * 100
    t["indice_envelhecimento"] = t["pessoas_60_mais"] / t["pessoas_0_14"] * 100
    # Média e mediana da cidade não saem dos bairros: vêm do arquivo do IBGE por município.
    rendas = pd.concat([renda, renda_cidade])
    t["renda_mediana"] = rendas["V06006"]
    t["renda_media"] = rendas["V06004"]
    contagens = ["populacao", "domicilios", "moradores_em_domicilios", "pessoas_0_14", "pessoas_60_mais"]
    t[contagens] = t[contagens].astype(int)

    faixas = demografia[list(FAIXAS)].rename(columns=FAIXAS)
    faixas.loc[COD_MUN] = faixas.sum()
    faixas = faixas.astype(int).rename_axis(index="codigo", columns="faixa").stack().rename("pessoas").reset_index()

    # Contorno em graus. O Plotly espera o anel externo no sentido horário.
    contorno = malha.to_crs(4326)
    # Lugar do nome no mapa: centro do maior círculo que cabe no bairro.
    centros = malha.geometry.apply(lambda g: Point(maximum_inscribed_circle(g, tolerance=1).coords[0]))
    rotulos = gpd.GeoSeries(centros, crs=31983).to_crs(4326)
    feicoes = []
    for codigo, linha in contorno.iterrows():
        g = orient(set_precision(linha.geometry, 1e-6), sign=-1.0)
        ponto = rotulos[codigo]
        feicoes.append({
            "type": "Feature", "id": codigo,
            "properties": {"nome": linha["NM_BAIRRO"], "lon": round(ponto.x, 6), "lat": round(ponto.y, 6)},
            "geometry": mapping(g),
        })

    SAIDA.mkdir(exist_ok=True)
    t.rename_axis("codigo").to_csv(SAIDA / "indicadores.csv", float_format="%.4f", encoding="utf-8")
    faixas.to_csv(SAIDA / "faixas_etarias.csv", index=False, encoding="utf-8")
    (SAIDA / "bairros.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feicoes}, ensure_ascii=False), encoding="utf-8")
    print(f"{len(malha)} bairros gravados em {SAIDA}")


if __name__ == "__main__":
    main()
