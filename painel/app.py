"""Painel de São Caetano do Sul: indicadores do Censo 2022 por bairro.

Rodar na pasta do projeto:  streamlit run painel/app.py
Os dados são gerados por preparar_dados.py.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DADOS = Path(__file__).resolve().parent.parent / "dados"
CIDADE = "3548807"
TODA_CIDADE = "Toda a cidade"

AZUL = "#257de0"
CINZA = "#c8c8c8"
TEXTO = "#191919"
TEXTO_2 = "#666666"
# O Plotly baixa de um site externo um mapa-múndi de fundo, que este painel não mostra. Apontamos para uma
# versão vazia em painel/static, para o mapa abrir mesmo em redes que bloqueiam aquele site.
FUNDO_VAZIO = "app/static/"
ESCALA = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


@dataclass(frozen=True)
class Indicador:
    nome: str
    explicacao: str
    casas: int = 0
    prefixo: str = ""
    sufixo: str = ""
    comparacao: str = "relativa"  # "relativa" (%), "pontos" (p.p.) ou "parte" (parte do total da cidade)

    def formatar(self, valor: float) -> str:
        return f"{self.prefixo}{numero(valor, self.casas)}{self.sufixo}"


INDICADORES = {
    "populacao": Indicador(
        "População", "Todas as pessoas que moram no bairro.", comparacao="parte"),
    "densidade": Indicador(
        "Densidade (hab/km²)", "Moradores por quilômetro quadrado."),
    "domicilios": Indicador(
        "Domicílios", "Domicílios particulares permanentes ocupados: casas e apartamentos com moradores.",
        comparacao="parte"),
    "moradores_por_domicilio": Indicador(
        "Moradores por domicílio", "Média de pessoas em cada domicílio particular permanente ocupado.", casas=2),
    "pct_0_14": Indicador(
        "De 0 a 14 anos", "Parcela da população com até 14 anos.",
        casas=1, sufixo="%", comparacao="pontos"),
    "pct_60_mais": Indicador(
        "De 60 anos ou mais", "Parcela da população com 60 anos ou mais.",
        casas=1, sufixo="%", comparacao="pontos"),
    "indice_envelhecimento": Indicador(
        "Índice de envelhecimento",
        "Pessoas de 60 anos ou mais para cada 100 de até 14 anos. Acima de 100, há mais idosos que crianças."),
    "renda_mediana": Indicador(
        "Renda mediana do responsável",
        "Metade dos responsáveis pelos domicílios ganha até este valor por mês, e metade ganha mais. "
        "Conta só quem tem rendimento, em reais de 2022.", prefixo="R$ "),
    "renda_media": Indicador(
        "Renda média do responsável",
        "Rendimento médio mensal de quem é responsável pelo domicílio. Conta só quem tem rendimento, "
        "em reais de 2022. Poucas rendas muito altas puxam a média para cima.", prefixo="R$ "),
}
RESUMO = ["populacao", "densidade", "moradores_por_domicilio", "pct_0_14", "pct_60_mais", "renda_mediana"]


def numero(valor: float, casas: int = 0) -> str:
    """1234.5 -> '1.234,5'"""
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))


@st.cache_data
def carregar():
    indicadores = pd.read_csv(DADOS / "indicadores.csv", dtype={"codigo": str}).set_index("codigo")
    faixas = pd.read_csv(DADOS / "faixas_etarias.csv", dtype={"codigo": str})
    malha = json.loads((DADOS / "bairros.geojson").read_text(encoding="utf-8"))
    return indicadores.drop(index=CIDADE), indicadores.loc[CIDADE], faixas, malha


def comparar(chave: str, valor: float, cidade: float) -> str:
    """Frase curta que situa o valor do bairro em relação à cidade."""
    ind = INDICADORES[chave]
    if ind.comparacao == "parte":
        return f"{numero(valor / cidade * 100, 1)}% do total da cidade"
    # Compara o que aparece na tela, para a frase não contradizer os números arredondados.
    if ind.formatar(valor) == ind.formatar(cidade):
        return "igual à cidade"
    sentido = "acima" if valor > cidade else "abaixo"
    if ind.comparacao == "pontos":
        diferenca = abs(round(valor, ind.casas) - round(cidade, ind.casas))
        return f"{numero(diferenca, ind.casas)} p.p. {sentido} da cidade ({ind.formatar(cidade)})"
    diferenca = abs(valor / cidade - 1) * 100
    casas = 0 if diferenca >= 1 else 1
    return f"{numero(diferenca, casas)}% {sentido} da cidade ({ind.formatar(cidade)})"


def quebrar(nome: str) -> str:
    """Nome em duas linhas, para caber no mapa."""
    return "Jardim<br>São Caetano" if nome == "Jardim São Caetano" else nome.replace(" ", "<br>")


def estilo(fig: go.Figure, altura: int) -> go.Figure:
    fig.update_layout(
        height=altura, margin=dict(l=0, r=0, t=8, b=0), separators=",.",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans, Source Sans Pro, sans-serif", size=14, color=TEXTO),
        hoverlabel=dict(bgcolor="white", font=dict(size=14, color=TEXTO)),
    )
    return fig


def mapa(bairros: pd.DataFrame, malha: dict, chave: str, escolhido: str | None) -> go.Figure:
    ind = INDICADORES[chave]
    valores = bairros[chave]
    textos = [ind.formatar(v) for v in valores]
    fig = go.Figure(go.Choropleth(
        geojson=malha, locations=bairros.index, z=valores, customdata=bairros.index,
        colorscale=ESCALA, showscale=False, marker=dict(line=dict(color="white", width=1.5)),
        selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
        text=[f"<b>{n}</b><br>{ind.nome}: {t}" for n, t in zip(bairros["nome"], textos)],
        hovertemplate="%{text}<extra></extra>",
    ))
    if escolhido:
        feicao = next(f for f in malha["features"] if f["id"] == escolhido)
        lon, lat = zip(*feicao["geometry"]["coordinates"][0])
        fig.add_trace(go.Scattergeo(
            lon=lon, lat=lat, mode="lines", line=dict(color=TEXTO, width=3), hoverinfo="skip", showlegend=False))

    # Texto branco sobre os bairros escuros, preto sobre os claros.
    posicao = (valores - valores.min()) / (valores.max() - valores.min())
    centros = {f["id"]: f["properties"] for f in malha["features"]}
    fig.add_trace(go.Scattergeo(
        lon=[centros[c]["lon"] for c in bairros.index], lat=[centros[c]["lat"] for c in bairros.index],
        mode="text", text=[f"<b>{quebrar(n)}</b><br>{t}"
                           for n, t in zip(bairros["nome"], textos)],
        textfont=dict(size=11, color=["white" if p > 0.58 else TEXTO for p in posicao]),
        hoverinfo="skip", showlegend=False))
    fig.update_geos(fitbounds="geojson", visible=False, projection_type="mercator", bgcolor="rgba(0,0,0,0)")
    fig.update_layout(clickmode="event+select", dragmode=False)
    return estilo(fig, 620)


def ranking(bairros: pd.DataFrame, cidade: pd.Series, chave: str, escolhido: str | None) -> go.Figure:
    ind = INDICADORES[chave]
    t = bairros.sort_values(chave)
    fig = go.Figure(go.Bar(
        x=t[chave], y=t["nome"], orientation="h",
        marker=dict(color=[AZUL if escolhido in (None, c) else CINZA for c in t.index], cornerradius=4),
        text=[ind.formatar(v) for v in t[chave]], textposition="inside", insidetextanchor="start", textangle=0,
        insidetextfont=dict(color=["white" if escolhido in (None, c) else TEXTO for c in t.index]),
        hovertemplate="<b>%{y}</b>: %{text}<extra></extra>",
    ))
    if ind.comparacao != "parte":
        fig.add_vline(x=cidade[chave], line=dict(color=TEXTO, width=1.5, dash="dot"),
                      annotation=dict(text=f"Cidade: {ind.formatar(cidade[chave])}", yref="paper", y=1.0,
                                      yanchor="bottom", xanchor="center", font=dict(color=TEXTO_2, size=13)))
    fig.update_xaxes(visible=False, range=[0, t[chave].max() * 1.02], fixedrange=True)
    fig.update_yaxes(fixedrange=True, ticksuffix="  ", automargin=True)
    fig.update_layout(bargap=0.3)
    estilo(fig, 500)
    return fig.update_layout(margin_t=30)


def idades(faixas: pd.DataFrame, bairros: pd.DataFrame, cidade: pd.Series, escolhido: str | None) -> go.Figure:
    def parcela(codigo, total):
        recorte = faixas[faixas["codigo"] == codigo]
        return recorte["faixa"], recorte["pessoas"] / total * 100

    series = [("Cidade", CIDADE, cidade["populacao"], CINZA if escolhido else AZUL)]
    if escolhido:
        series.insert(0, (bairros.at[escolhido, "nome"], escolhido, bairros.at[escolhido, "populacao"], AZUL))
    fig = go.Figure()
    for nome, codigo, total, cor in series:
        x, y = parcela(codigo, total)
        fig.add_trace(go.Bar(x=x, y=y, name=nome, marker=dict(color=cor, cornerradius=4),
                             hovertemplate="%{y:.1f}%"))
    fig.update_xaxes(title="Idade (anos)", type="category", automargin=True, fixedrange=True)
    fig.update_yaxes(ticksuffix="%", gridcolor="#ececec", automargin=True, zeroline=False, fixedrange=True)
    estilo(fig, 500)
    return fig.update_layout(
        bargap=0.25, bargroupgap=0.08, hovermode="x unified", showlegend=bool(escolhido), margin_t=30,
        legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0))


def ao_clicar_no_mapa():
    """Leva o clique no mapa para o seletor de bairro."""
    pontos = st.session_state["mapa"]["selection"]["points"]
    codigo = next((p["location"] for p in pontos if p.get("location")), None)
    st.session_state["bairro"] = codigo or TODA_CIDADE


st.set_page_config(page_title="São Caetano do Sul em números", page_icon=":bar_chart:", layout="wide")
bairros, cidade, faixas, malha = carregar()

st.title("São Caetano do Sul em números")
st.markdown("Os 15 bairros da cidade no Censo 2022 do IBGE. Escolha um indicador e clique num bairro "
            "para compará-lo com a cidade.")

col1, col2 = st.columns(2)
chave = col1.selectbox("Indicador", list(INDICADORES), index=1, format_func=lambda c: INDICADORES[c].nome,
                       key="indicador")
opcoes = [TODA_CIDADE, *bairros.sort_values("nome", key=lambda s: s.str.normalize("NFKD")).index]
bairro = col2.selectbox("Bairro", opcoes, key="bairro",
                        format_func=lambda c: c if c == TODA_CIDADE else bairros.at[c, "nome"])
escolhido = None if bairro == TODA_CIDADE else bairro
ind = INDICADORES[chave]

esquerda, direita = st.columns([3, 2], gap="large")
with esquerda:
    st.subheader(ind.nome)
    st.caption(f"{ind.explicacao} Quanto mais escuro, maior o valor.")
    st.plotly_chart(mapa(bairros, malha, chave, escolhido), key="mapa", on_select=ao_clicar_no_mapa,
                    selection_mode="points", theme=None, width="stretch",
                    config={"displayModeBar": False, "topojsonURL": FUNDO_VAZIO})
with direita:
    dados = bairros.loc[escolhido] if escolhido else cidade
    st.subheader(dados["nome"])
    st.caption("Bairro comparado com a cidade" if escolhido else "Resumo da cidade")
    resumo = RESUMO if chave in RESUMO else [chave, *RESUMO[:5]]
    for i, c in enumerate(resumo):
        if i % 2 == 0:
            colunas = st.columns(2)
        with colunas[i % 2].container(border=True, height=172 if escolhido else "content"):
            st.metric(INDICADORES[c].nome, INDICADORES[c].formatar(dados[c]))
            if escolhido:
                st.caption(comparar(c, dados[c], cidade[c]))
    if escolhido and chave == "densidade" and dados["nome"] in ("Barcelona", "Mauá"):
        st.info("Corrigimos o contorno de Barcelona e Mauá no mapa do IBGE. Veja em “Sobre os dados”.")

col1, col2 = st.columns(2, gap="large")
with col1:
    st.subheader(f"{ind.nome} por bairro")
    st.plotly_chart(ranking(bairros, cidade, chave, escolhido), key="ranking", theme=None, width="stretch",
                    config={"displayModeBar": False})
with col2:
    st.subheader("População por faixa de idade")
    st.plotly_chart(idades(faixas, bairros, cidade, escolhido), key="idades", theme=None, width="stretch",
                    config={"displayModeBar": False})
    st.caption("As faixas até 29 anos têm 5 anos cada. De 30 a 69 têm 10 anos, por isso reúnem mais gente.")

with st.expander("Tabela com todos os bairros"):
    tabela = pd.concat([bairros.sort_values("nome", key=lambda s: s.str.normalize("NFKD")), cidade.to_frame().T])
    exibir = pd.DataFrame({"Bairro": tabela["nome"]} | {
        i.nome: tabela[c].map(i.formatar) for c, i in INDICADORES.items()})
    st.dataframe(exibir, hide_index=True, width="stretch", height="content")
    baixar = tabela[["nome", "area_km2", *INDICADORES]].rename_axis("codigo").reset_index()
    st.download_button("Baixar em CSV", baixar.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       "sao_caetano_bairros_censo2022.csv", "text/csv")

with st.expander("Sobre os dados"):
    st.markdown("""
- **Fonte:** IBGE, Censo Demográfico 2022, agregados por bairro e malha de bairros. O Censo acontece a cada
  dez anos, então estes números retratam 2022.
- **População:** a soma dos bairros dá 165.513 pessoas, 142 a menos que o total oficial da cidade (165.655).
- **Idade:** em alguns bairros, as faixas somam um pouco menos que a população total.
- **Renda:** é o rendimento da pessoa responsável pelo domicílio, não a renda da família nem a renda por pessoa.
  Os valores da cidade vêm do arquivo do IBGE por município.
- **Contorno de Barcelona e Mauá:** o mapa do IBGE traz um pedaço de Barcelona (0,16 km²) isolado, a 2,7 km do
  bairro e colado ao Mauá. Tratamos como erro e passamos esse pedaço para o Mauá. Se houver moradores ali, o IBGE
  os conta em Barcelona, o que afeta um pouco a densidade dos dois bairros.
""")
