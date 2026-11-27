"""
Gera os 3 recortes do dataset (pequeno, medio e grande) a partir do CSV original do Kaggle.

Dataset: https://www.kaggle.com/datasets/malaiarasugraj/e-commerce-dataset

Uso (na pasta do projeto):
    python dados/preparar_dados.py caminho/do/diversified_ecommerce_dataset.csv
"""
import sys
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent
TAMANHOS = {"pequeno": 1_000, "medio": 100_000, "grande": 300_000}


def main():
    if len(sys.argv) < 2:
        print("Informe o caminho do CSV original.")
        print("Exemplo: python dados/preparar_dados.py diversified_ecommerce_dataset.csv")
        sys.exit(1)

    original = pd.read_csv(sys.argv[1])
    print(f"Arquivo original: {len(original):,} linhas".replace(",", "."))

    # Sorteia 300 mil linhas com semente fixa (o resultado e sempre o mesmo)
    amostra = original.sample(n=TAMANHOS["grande"], random_state=42)

    # Os datasets menores sao as primeiras linhas da amostra
    for nome, quantidade in TAMANHOS.items():
        recorte = amostra.head(quantidade)
        destino = PASTA / f"ecommerce_{nome}.csv"
        recorte.to_csv(destino, index=False)
        print(f"{destino.name}: {len(recorte):,} linhas".replace(",", "."))


if __name__ == "__main__":
    main()
