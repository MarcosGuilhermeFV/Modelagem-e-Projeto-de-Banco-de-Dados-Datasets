"""
Le resultados/resultados.csv, calcula as medianas e gera os graficos comparativos.

Usa a mediana das rodadas (e nao a media) para que um pico isolado, causado por
algum processo do Windows rodando em segundo plano, nao distorca o resultado.

Saidas (pasta resultados/):
    resumo.csv            mediana de tempo, CPU e RAM por banco, dataset e operacao
    comparativo.csv       tempo MySQL x MongoDB lado a lado, com o mais rapido
    grafico_tempo.png     tempo medio por operacao
    grafico_cpu.png       uso medio de CPU do servidor de banco
    grafico_ram.png       memoria RAM do servidor de banco

Use esse script no terminal do projeto (na pasta do projeto):
    python benchmark/gerar_graficos.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PASTA_RESULTADOS = Path(__file__).resolve().parent.parent / "resultados"

DATASETS = {"pequeno": "Pequeno (1 mil)", "medio": "Médio (100 mil)", "grande": "Grande (300 mil)"}
OPERACOES = {
    "insercao": "Inserção\nem massa",
    "consulta_simples": "Consulta\nsimples",
    "consulta_complexa": "Consulta\ncomplexa",
    "atualizacao": "Atualização\nem lote",
    "exclusao": "Exclusão\nem lote",
}
CORES = {"MySQL": "#2a78d6", "MongoDB": "#eb6834"}
TEXTO = "#0b0b0b"
TEXTO_SECUNDARIO = "#52514e"


def numero_br(valor, casas):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_tempo(segundos):
    if segundos < 1:
        return f"{numero_br(segundos * 1000, 0 if segundos >= 0.1 else 1)} ms"
    return f"{numero_br(segundos, 2 if segundos < 10 else 1)} s"


def formatar_cpu(valor):
    return f"{numero_br(valor, 1)}%"


def formatar_ram(valor):
    return f"{numero_br(valor, 0)} MB"


def grafico(resumo, coluna, titulo, formatar, arquivo):
    """Grade 3 x 5: uma linha por dataset, uma coluna por operacao, 2 barras (MySQL e MongoDB)."""
    figura, eixos = plt.subplots(3, 5, figsize=(13, 8.2))
    for i, (dataset, nome_dataset) in enumerate(DATASETS.items()):
        for j, (operacao, nome_operacao) in enumerate(OPERACOES.items()):
            eixo = eixos[i][j]
            dados = resumo[(resumo["dataset"] == dataset) & (resumo["operacao"] == operacao)]
            valores = [dados.loc[dados["banco"] == banco, coluna].mean() for banco in CORES]
            barras = eixo.bar([0, 1], valores, width=0.62, color=list(CORES.values()))
            maior = max(valores) if max(valores) > 0 else 1
            for barra, valor in zip(barras, valores):
                eixo.text(barra.get_x() + barra.get_width() / 2, valor + maior * 0.03,
                          formatar(valor), ha="center", va="bottom", fontsize=8.5, color=TEXTO)
            eixo.set_ylim(0, maior * 1.25)
            eixo.set_xlim(-0.6, 1.6)
            eixo.set_xticks([])
            eixo.set_yticks([])
            for lado in ("top", "right", "left"):
                eixo.spines[lado].set_visible(False)
            eixo.spines["bottom"].set_color("#b5b4ae")
            if i == 0:
                eixo.set_title(nome_operacao, fontsize=10, color=TEXTO, pad=10)
            if j == 0:
                eixo.set_ylabel(nome_dataset, fontsize=10, color=TEXTO, labelpad=8)

    legenda = [plt.Rectangle((0, 0), 1, 1, color=cor) for cor in CORES.values()]
    figura.legend(legenda, list(CORES.keys()), loc="upper right", ncol=2, frameon=False, fontsize=10)
    figura.suptitle(titulo, x=0.02, ha="left", fontsize=13, color=TEXTO, fontweight="bold")
    figura.text(0.02, 0.935, "Mediana das rodadas. Cada quadro tem sua própria escala, que começa em zero.",
                fontsize=9, color=TEXTO_SECUNDARIO)
    figura.tight_layout(rect=(0, 0, 1, 0.92))
    figura.savefig(PASTA_RESULTADOS / arquivo, dpi=150, facecolor="white")
    plt.close(figura)
    print(f"Gerado: resultados/{arquivo}")


def main():
    resultados = pd.read_csv(PASTA_RESULTADOS / "resultados.csv")

    # Media das rodadas (menos sensivel a picos isolados do que a media)
    resumo = (resultados
              .groupby(["banco", "dataset", "operacao"], as_index=False)
              [["tempo_s", "cpu_pct", "ram_mb", "linhas"]].median()
              .round({"tempo_s": 4, "cpu_pct": 1, "ram_mb": 1, "linhas": 0}))
    resumo.to_csv(PASTA_RESULTADOS / "resumo.csv", index=False)
    print("Gerado: resultados/resumo.csv")

    # Tabela comparativa de tempo
    tabela = resumo.pivot_table(index=["dataset", "operacao"], columns="banco", values="tempo_s").reset_index()
    if {"MySQL", "MongoDB"} <= set(tabela.columns):
        tabela["mais_rapido"] = tabela.apply(
            lambda r: ("MySQL" if r["MySQL"] < r["MongoDB"] else "MongoDB" if r["MongoDB"] < r["MySQL"] else "Empate"),
            axis=1)
        tabela["quantas_vezes"] = (tabela[["MySQL", "MongoDB"]].max(axis=1)
                                   / tabela[["MySQL", "MongoDB"]].min(axis=1)).round(1)
    tabela["ordem_d"] = tabela["dataset"].map({d: i for i, d in enumerate(DATASETS)})
    tabela["ordem_o"] = tabela["operacao"].map({o: i for i, o in enumerate(OPERACOES)})
    tabela = tabela.sort_values(["ordem_d", "ordem_o"]).drop(columns=["ordem_d", "ordem_o"])
    tabela.to_csv(PASTA_RESULTADOS / "comparativo.csv", index=False)
    print("Gerado: resultados/comparativo.csv")

    grafico(resumo, "tempo_s", "Tempo de resposta por operação", formatar_tempo, "grafico_tempo.png")
    grafico(resumo, "cpu_pct", "Uso de CPU do servidor de banco durante a operação",
            formatar_cpu, "grafico_cpu.png")
    grafico(resumo, "ram_mb", "Memória RAM do servidor de banco ao fim da operação",
            formatar_ram, "grafico_ram.png")


if __name__ == "__main__":
    main()