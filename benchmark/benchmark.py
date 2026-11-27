"""
Benchmark MySQL vs MongoDB

Para cada dataset (pequeno, medio, grande) e cada rodada:
  1. limpa as vendas (fora da medicao)
  2. mede 5 operacoes: insercao em massa, consulta simples, consulta complexa,
     atualizacao em lote e exclusao em lote
Em cada operacao sao medidos: tempo (s), CPU (%) e RAM (MB) do servidor de banco.
Os resultados ficam em resultados/resultados.csv

Use esses scripts no terminal do projeto(na pasta do projeto):
    python benchmark/benchmark.py
    python benchmark/benchmark.py --rodadas 1 --datasets pequeno     (teste rapido)
"""
import argparse
import csv
import platform
import time
from datetime import datetime
from pathlib import Path

import mysql.connector
import pandas as pd
import psutil
from pymongo import MongoClient

import config

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "dados"
PASTA_RESULTADOS = RAIZ / "resultados"
DATASETS = ["pequeno", "medio", "grande"]
TAMANHO_LOTE = 1000  # linhas por INSERT no MySQL

# Nomes das colunas do CSV -> nomes usados no projeto
COLUNAS = {
    "Product ID": "sku",
    "Product Name": "produto",
    "Category": "categoria",
    "Price": "preco",
    "Discount": "desconto",
    "Tax Rate": "taxa_imposto",
    "Stock Level": "estoque",
    "Supplier ID": "fornecedor",
    "Customer Age Group": "faixa_etaria",
    "Customer Location": "localizacao",
    "Customer Gender": "genero",
    "Shipping Cost": "custo_frete",
    "Shipping Method": "metodo_envio",
    "Return Rate": "taxa_devolucao",
    "Seasonality": "sazonal",
    "Popularity Index": "indice_popularidade",
}

# Leitura e preparacao dos dados (nada disso entra na medicao)
def carregar_csv(nome):
    df = pd.read_csv(PASTA_DADOS / f"ecommerce_{nome}.csv").rename(columns=COLUNAS)
    df["sazonal"] = df["sazonal"] == "Yes"
    return df.to_dict("records")

def separar_cidade(localizacao):
    # "New York, USA" -> ("New York", "USA")  |  "Singapore" -> ("Singapore", "Singapore")
    if "," in localizacao:
        cidade, pais = localizacao.split(",", 1)
        return cidade.strip(), pais.strip()
    return localizacao, localizacao

def montar_tabelas_apoio(registros):
    """Cria os ids de categoria, produto e localizacao (sempre na mesma ordem)."""
    categorias = sorted({r["categoria"] for r in registros})
    produtos = sorted({(r["produto"], r["categoria"]) for r in registros})
    localizacoes = sorted({r["localizacao"] for r in registros})
    fornecedores = sorted({r["fornecedor"] for r in registros})
    return {
        "categoria": {nome: i + 1 for i, nome in enumerate(categorias)},
        "produto": {nome: i + 1 for i, (nome, _) in enumerate(produtos)},
        "produto_categoria": dict(produtos),
        "localizacao": {nome: i + 1 for i, nome in enumerate(localizacoes)},
        "fornecedor": fornecedores,
    }

def linhas_mysql(registros, apoio):
    """Converte cada registro em uma tupla para o INSERT da tabela venda."""
    return [
        (
            r["sku"], apoio["produto"][r["produto"]], r["fornecedor"],
            apoio["localizacao"][r["localizacao"]], r["preco"], r["desconto"],
            r["taxa_imposto"], r["estoque"], r["faixa_etaria"], r["genero"],
            r["custo_frete"], r["metodo_envio"], r["taxa_devolucao"], r["sazonal"],
            r["indice_popularidade"],
        )
        for r in registros
    ]

def documentos_mongo(registros):
    """Converte cada registro em um documento (produto e cliente embutidos)."""
    documentos = []
    for r in registros:
        cidade, pais = separar_cidade(r["localizacao"])
        documentos.append({
            "sku": r["sku"],
            "produto": {"nome": r["produto"], "categoria": r["categoria"]},
            "fornecedor": r["fornecedor"],
            "preco": r["preco"],
            "desconto": r["desconto"],
            "taxa_imposto": r["taxa_imposto"],
            "estoque": r["estoque"],
            "cliente": {
                "faixa_etaria": r["faixa_etaria"],
                "genero": r["genero"],
                "cidade": cidade,
                "pais": pais,
            },
            "envio": {"metodo": r["metodo_envio"], "custo": r["custo_frete"]},
            "taxa_devolucao": r["taxa_devolucao"],
            "sazonal": r["sazonal"],
            "indice_popularidade": r["indice_popularidade"],
        })
    return documentos

# Medicao de tempo, CPU e RAM
def encontrar_processo(nomes):
    """Procura o processo do servidor de banco (mysqld ou mongod).

    No Windows o MySQL 8 abre 2 processos mysqld: um monitor (pai), que so vigia
    e reinicia o servidor, e o servidor (filho). O monitor é descartado
    e so o servidor filho e medido.
    """
    candidatos = [p for p in psutil.process_iter(["name", "ppid"]) if p.info["name"] in nomes]
    if not candidatos:
        raise SystemExit(f"Processo {nomes} nao encontrado. O servidor de banco esta ligado?")
    pais = {p.info["ppid"] for p in candidatos}
    servidores = [p for p in candidatos if p.pid not in pais] or candidatos
    processo = servidores[0]
    try:
        processo.cpu_percent(None)
        processo.memory_info()
    except psutil.AccessDenied:
        raise SystemExit(
            f"Sem permissao para ler o processo {processo.info['name']}. "
            "Abra o terminal como Administrador e rode de novo."
        )
    print(f"Medindo {processo.info['name']} (PID {processo.pid})")
    return processo

def medir(processo, operacao):
    """Executa a operacao e devolve: tempo (s), CPU mediana (%), RAM (MB) e linhas afetadas."""
    processo.cpu_percent(None)#zera o contador de CPU do servidor
    inicio = time.perf_counter()
    linhas = operacao()
    tempo = time.perf_counter() - inicio
    cpu = processo.cpu_percent(None) / psutil.cpu_count()#0 a 100% da maquina toda
    ram = processo.memory_info().rss / (1024 * 1024)
    return tempo, cpu, ram, linhas

# Operacoes no MySQL
SQL_INSERCAO = """
INSERT INTO venda (sku, id_produto, codigo_fornecedor, id_localizacao, preco, desconto,
                   taxa_imposto, estoque, faixa_etaria, genero, custo_frete, metodo_envio,
                   taxa_devolucao, sazonal, indice_popularidade)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""

SQL_CONSULTA_SIMPLES = "SELECT * FROM venda"

SQL_CONSULTA_COMPLEXA = """
SELECT c.nome AS categoria,
       COUNT(*) AS qtd_vendas,
       ROUND(SUM(v.preco * (1 - v.desconto / 100)), 2) AS faturamento,
       ROUND(AVG(v.preco), 2) AS preco_medio
FROM venda v
JOIN produto p   ON p.id_produto = v.id_produto
JOIN categoria c ON c.id_categoria = p.id_categoria
GROUP BY c.nome
ORDER BY faturamento DESC"""

SQL_ATUALIZACAO = """
UPDATE venda v
JOIN produto p   ON p.id_produto = v.id_produto
JOIN categoria c ON c.id_categoria = p.id_categoria
SET v.preco = v.preco * 1.10
WHERE c.nome = %s"""

SQL_EXCLUSAO = """
DELETE v FROM venda v
JOIN localizacao l ON l.id_localizacao = v.id_localizacao
WHERE l.cidade = %s"""

def mysql_carregar_tabelas_apoio(conexao, apoio):
    cursor = conexao.cursor()
    cursor.executemany(
        "INSERT IGNORE INTO categoria (id_categoria, nome) VALUES (%s, %s)",
        [(i, nome) for nome, i in apoio["categoria"].items()],
    )
    cursor.executemany(
        "INSERT IGNORE INTO produto (id_produto, nome, id_categoria) VALUES (%s, %s, %s)",
        [(i, nome, apoio["categoria"][apoio["produto_categoria"][nome]])
         for nome, i in apoio["produto"].items()],
    )
    cursor.executemany(
        "INSERT IGNORE INTO localizacao (id_localizacao, cidade, pais) VALUES (%s, %s, %s)",
        [(i, *separar_cidade(nome)) for nome, i in apoio["localizacao"].items()],
    )
    cursor.executemany(
        "INSERT IGNORE INTO fornecedor (codigo_fornecedor) VALUES (%s)",
        [(codigo,) for codigo in apoio["fornecedor"]],
    )
    conexao.commit()

def mysql_limpar(conexao_admin):
    cursor = conexao_admin.cursor()
    cursor.execute("TRUNCATE TABLE venda")
    conexao_admin.commit()

def mysql_insercao(conexao, linhas):
    cursor = conexao.cursor()
    for i in range(0, len(linhas), TAMANHO_LOTE):
        cursor.executemany(SQL_INSERCAO, linhas[i:i + TAMANHO_LOTE])
    conexao.commit()
    return len(linhas)

def mysql_consulta_simples(conexao):
    cursor = conexao.cursor()
    cursor.execute(SQL_CONSULTA_SIMPLES)
    return len(cursor.fetchall())

def mysql_consulta_complexa(conexao):
    cursor = conexao.cursor()
    cursor.execute(SQL_CONSULTA_COMPLEXA)
    return len(cursor.fetchall())

def mysql_atualizacao(conexao):
    cursor = conexao.cursor()
    cursor.execute(SQL_ATUALIZACAO, (config.CATEGORIA_ATUALIZACAO,))
    conexao.commit()
    return cursor.rowcount

def mysql_exclusao(conexao):
    cursor = conexao.cursor()
    cursor.execute(SQL_EXCLUSAO, (config.CIDADE_EXCLUSAO,))
    conexao.commit()
    return cursor.rowcount

# Operacoes no MongoDB
PIPELINE_CONSULTA_COMPLEXA = [
    {"$group": {
        "_id": "$produto.categoria",
        "qtd_vendas": {"$sum": 1},
        "faturamento": {"$sum": {"$multiply": [
            "$preco", {"$subtract": [1, {"$divide": ["$desconto", 100]}]}]}},
        "preco_medio": {"$avg": "$preco"},
    }},
    {"$project": {
        "qtd_vendas": 1,
        "faturamento": {"$round": ["$faturamento", 2]},
        "preco_medio": {"$round": ["$preco_medio", 2]},
    }},
    {"$sort": {"faturamento": -1}},
]

def mongo_limpar(colecao):
    colecao.drop()
    colecao.create_index("produto.categoria")
    colecao.create_index("cliente.cidade")
    colecao.create_index("fornecedor")

def mongo_insercao(colecao, documentos):
    colecao.insert_many(documentos)
    return len(documentos)

def mongo_consulta_simples(colecao):
    return len(list(colecao.find({})))

def mongo_consulta_complexa(colecao):
    return len(list(colecao.aggregate(PIPELINE_CONSULTA_COMPLEXA)))

def mongo_atualizacao(colecao):
    resultado = colecao.update_many(
        {"produto.categoria": config.CATEGORIA_ATUALIZACAO}, {"$mul": {"preco": 1.10}}
    )
    return resultado.modified_count

def mongo_exclusao(colecao):
    resultado = colecao.delete_many({"cliente.cidade": config.CIDADE_EXCLUSAO})
    return resultado.deleted_count

# Registro do ambiente e dos resultados
def salvar_ambiente(conexao_mysql, cliente_mongo):
    cursor = conexao_mysql.cursor()
    cursor.execute("SELECT VERSION()")
    versao_mysql = cursor.fetchone()[0]
    versao_mongo = cliente_mongo.server_info()["version"]
    linhas = [
        f"Data do teste: {datetime.now():%d/%m/%Y %H:%M}",
        f"Sistema operacional: {platform.platform()}",
        f"Processador: {platform.processor()}",
        f"Nucleos fisicos / logicos: {psutil.cpu_count(logical=False)} / {psutil.cpu_count()}",
        f"Memoria RAM total: {psutil.virtual_memory().total / 1024 ** 3:.1f} GB",
        f"Python: {platform.python_version()}",
        f"MySQL: {versao_mysql}",
        f"MongoDB: {versao_mongo}",
    ]
    (PASTA_RESULTADOS / "ambiente.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))


def salvar_resultados(resultados):
    with open(PASTA_RESULTADOS / "resultados.csv", "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(resultados[0].keys()))
        escritor.writeheader()
        escritor.writerows(resultados)


def executar_operacoes(banco, dataset, rodada, processo, operacoes, resultados):
    for nome, funcao in operacoes:
        tempo, cpu, ram, linhas = medir(processo, funcao)
        resultados.append({
            "banco": banco,
            "dataset": dataset,
            "rodada": rodada,
            "operacao": nome,
            "tempo_s": round(tempo, 4),
            "cpu_pct": round(cpu, 1),
            "ram_mb": round(ram, 1),
            "linhas": linhas,
        })
        print(f"  {banco:8} {nome:18} {tempo:9.3f} s  CPU {cpu:5.1f}%  RAM {ram:7.1f} MB  ({linhas} linhas)")

# Programa principal
def main():
    parser = argparse.ArgumentParser(description="Benchmark MySQL vs MongoDB")
    parser.add_argument("--rodadas", type=int, default=config.RODADAS)
    parser.add_argument("--datasets", nargs="+", default=DATASETS, choices=DATASETS)
    args = parser.parse_args()

    PASTA_RESULTADOS.mkdir(exist_ok=True)

    conexao_admin = mysql.connector.connect(**config.MYSQL_ADMIN)
    conexao_app = mysql.connector.connect(**config.MYSQL_APP)
    cliente_mongo = MongoClient(config.MONGO_APP_URI)
    colecao = cliente_mongo["ecommerce"]["vendas"]

    processo_mysql = encontrar_processo({"mysqld.exe", "mysqld"})
    processo_mongo = encontrar_processo({"mongod.exe", "mongod"})

    salvar_ambiente(conexao_app, cliente_mongo)

    #Tabelas de apoio do MySQL (categoria, produto, localizacao, fornecedor)
    registros_grande = carregar_csv("grande")
    apoio = montar_tabelas_apoio(registros_grande)
    mysql_carregar_tabelas_apoio(conexao_app, apoio)

    resultados = []
    for dataset in args.datasets:
        registros = registros_grande if dataset == "grande" else carregar_csv(dataset)
        linhas = linhas_mysql(registros, apoio)

        for rodada in range(1, args.rodadas + 1):
            print(f"\n=== Dataset {dataset} ({len(registros)} registros) - rodada {rodada} ===")

            #MySQL 
            mysql_limpar(conexao_admin)
            executar_operacoes("MySQL", dataset, rodada, processo_mysql, [
                ("insercao", lambda: mysql_insercao(conexao_app, linhas)),
                ("consulta_simples", lambda: mysql_consulta_simples(conexao_app)),
                ("consulta_complexa", lambda: mysql_consulta_complexa(conexao_app)),
                ("atualizacao", lambda: mysql_atualizacao(conexao_app)),
                ("exclusao", lambda: mysql_exclusao(conexao_app)),
            ], resultados)

            #MongoDB 
            mongo_limpar(colecao)
            documentos = documentos_mongo(registros)

            executar_operacoes("MongoDB", dataset, rodada, processo_mongo, [
                ("insercao", lambda: mongo_insercao(colecao, documentos)),
                ("consulta_simples", lambda: mongo_consulta_simples(colecao)),
                ("consulta_complexa", lambda: mongo_consulta_complexa(colecao)),
                ("atualizacao", lambda: mongo_atualizacao(colecao)),
                ("exclusao", lambda: mongo_exclusao(colecao)),
            ], resultados)

        salvar_resultados(resultados)  # salva cada dataset, para nao perder nada

    # Deixa os dois bancos com o dataset grande completo para o backup
    print("\nCarregando o dataset grande completo nos dois bancos (para o backup)...")
    mysql_limpar(conexao_admin)
    mysql_insercao(conexao_app, linhas_mysql(registros_grande, apoio))
    mongo_limpar(colecao)
    mongo_insercao(colecao, documentos_mongo(registros_grande))

    print(f"\nPronto! Resultados em {PASTA_RESULTADOS / 'resultados.csv'}")
    print("Proximo passo: python benchmark/gerar_graficos.py")


if __name__ == "__main__":
    main()
