# Benchmark: MySQL vs MongoDB

Trabalho da disciplina **Modelagem e Projeto de Banco de Dados** (2026/2, EAD), professor Alexandre Barbosa de Souza.

**Integrantes:** Marcos Guilherme Ferreira Vitório, Rodolfo Stein Morellato Rubim e Davi Nunes de Lima Pinto.

O projeto compara o MySQL (relacional) e o MongoDB (documental) em 5 operações
(inserção em massa, consulta simples, consulta complexa, atualização em lote e exclusão em lote),
usando um dataset de e-commerce em 3 tamanhos: 1 mil, 100 mil e 300 mil registros.

| Item | Configuração |
| --- | --- |
| Processador | Intel Core i5-8350U, 1,70 GHz (4 núcleos, 8 threads) |
| Memória RAM | 8 GB (7,8 GB utilizáveis) |
| Armazenamento | SSD SATA 256 GB (LITEON CV3-8D256) |
| Sistema operacional | Windows 10 22H2 (build 19045) |
| MySQL | 8.0.46 (WampServer) |
| MongoDB | 8.0.38 (autenticação ativada) |
| Python | 3.12.6 |

Resultados: mediana de 3 rodadas, execução final em 27/11/2026.

## Estrutura do repositório

```
benchmark-mysql-mongodb/
├── dados/
│   ├── preparar_dados.py          # gera os 3 recortes a partir do CSV original do Kaggle
│   ├── ecommerce_pequeno.csv      # 1.000 registros
│   ├── ecommerce_medio.csv        # 100.000 registros
│   └── ecommerce_grande.csv       # 300.000 registros
├── mysql/
│   ├── 01_criar_tabelas.sql       # banco, tabelas, chaves e índices
│   ├── 02_trigger_auditoria.sql   # trigger de log de exclusão
│   ├── 03_usuario_aplicacao.sql   # usuário restrito (CREATE USER + GRANT)
│   └── 04_operacoes_benchmark.sql # as 5 operações em SQL (para demonstração)
├── mongodb/
│   ├── 01_configurar_mongodb.js   # usuários (roles), coleção e índices
│   ├── 02_operacoes_benchmark.js  # as 5 operações no MongoDB (para demonstração)
│   └── exemplo_documento.json     # exemplo de documento da coleção vendas
├── benchmark/
│   ├── config.py                  # senhas e parâmetros
│   ├── benchmark.py               # executa e mede as operações
│   └── gerar_graficos.py          # médias, tabela comparativa e gráficos
├── docs/
│   ├── der_conceitual.png         # DER conceitual
│   └── modelo_logico.png          # modelo lógico (MySQL)
├── resultados/                    # gerado pelo benchmark (CSV, ambiente.txt e gráficos)
├── backup/                        # backups do mysqldump e do mongodump
└── requirements.txt
```


```powershell
Get-PhysicalDisk | Select-Object FriendlyName, MediaType, BusType, Size
Get-ComputerInfo | Select-Object OsName, OsVersion
```

## Passo a passo (Windows)

### 1. Instalar o que falta

- **MongoDB Community Server 8.0** (MSI): https://www.mongodb.com/try/download/community
  Na instalação, deixe marcado "Install MongoD as a Service". Pode instalar o **Compass** junto.
- **MongoDB Shell (mongosh)**: https://www.mongodb.com/try/download/shell
  (ou use a aba "Mongosh" que fica dentro do Compass)
- **MongoDB Database Tools** (traz o `mongodump`): https://www.mongodb.com/try/download/database-tools
- Bibliotecas Python, na pasta do projeto:

```powershell
pip install -r requirements.txt
```

### 2. Preparar o MySQL

No MySQL Workbench, conectado como **root**, abra e execute os scripts nesta ordem:

1. `mysql/01_criar_tabelas.sql`
2. `mysql/02_trigger_auditoria.sql`
3. `mysql/03_usuario_aplicacao.sql`

### 3. Preparar o MongoDB

1. Rode o script de configuração (cria os usuários, a coleção e os índices):

   ```powershell
   mongosh mongodb://localhost:27017 mongodb/01_configurar_mongodb.js
   ```

   Pelo Compass: abra a aba "Mongosh", cole o conteúdo do arquivo e aperte Enter.

2. Ative a autenticação. Abra o Bloco de Notas **como Administrador** e edite o arquivo
   `C:\Program Files\MongoDB\Server\8.0\bin\mongod.cfg`. Troque a linha `#security:` por:

   ```yaml
   security:
     authorization: enabled
   ```

   (2 espaços antes de `authorization`, sem tab.)

3. Reinicie o serviço, no PowerShell **como Administrador**:

   ```powershell
   Restart-Service MongoDB
   ```

4. Teste o login do usuário da aplicação:

   ```powershell
   mongosh "mongodb://app_ecommerce:App_Ecom2026@localhost:27017/ecommerce?authSource=ecommerce"
   ```

### 4. Configurar o benchmark

Abra `benchmark/config.py` e troque `SUA_SENHA_DO_ROOT` pela senha do root do MySQL.

### 5. Rodar o benchmark

Feche o navegador e outros programas. Abra o terminal **como Administrador**
(necessário para medir CPU e RAM dos servidores) e, na pasta do projeto:

```powershell
# teste rápido (uns segundos), para ver se está tudo certo
python benchmark/benchmark.py --rodadas 1 --datasets pequeno

# benchmark completo (3 datasets x 3 rodadas)
python benchmark/benchmark.py

# médias, tabela comparativa e gráficos
python benchmark/gerar_graficos.py
```

Os resultados ficam em `resultados/`. No final, o benchmark deixa os dois bancos
carregados com o dataset grande completo, pronto para o backup.

### 6. Backup

No PowerShell, na pasta do projeto:

```powershell
mysqldump -u root -p --databases ecommerce --triggers --result-file=backup/mysql_ecommerce.sql
mongodump --uri="mongodb://admin:Admin_Ecom2026@localhost:27017/?authSource=admin" --db=ecommerce --gzip --out=backup/mongodb
```

Se o Windows não achar o `mysqldump`, use o caminho completo, por exemplo
`& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe" ...` (a pasta muda conforme a versão).

Para restaurar:

```powershell
mysql -u root -p -e "source backup/mysql_ecommerce.sql"
mongorestore --uri="mongodb://admin:Admin_Ecom2026@localhost:27017/?authSource=admin" --gzip backup/mongodb
```


## Datasets

- Fonte: [E-Commerce Dataset (Kaggle)](https://www.kaggle.com/datasets/malaiarasugraj/e-commerce-dataset/data), arquivo `diversified_ecommerce_dataset.csv` (1.000.000 de linhas).
- O arquivo original (104 MB) não está no repositório porque passa do limite de 100 MB do GitHub.
  Para refazer os recortes: `python dados/preparar_dados.py caminho/do/diversified_ecommerce_dataset.csv`.

## Observações

- As senhas dos scripts (`App_Ecom2026`, `Admin_Ecom2026`) são só para ambientes de testes.
- A limpeza das tabelas entre as rodadas é feita pelo root e não entra na medição. Todas as operações medidas
  são feitas pelo usuário restrito `app_ecommerce`.

#Resultados dos 3 testes gerados no ambiente de testes:

Sistema operacional: Windows-10-10.0.19045-SP0
Processador: Intel64 Family 6 Model 142 Stepping 10, GenuineIntel
Nucleos fisicos / logicos: 4 / 8
Memoria RAM total: 7.8 GB
Python: 3.12.6
MySQL: 8.0.46
MongoDB: 8.0.38

=== Dataset pequeno (1000 registros) - rodada 1 ===
  MySQL    insercao               0.125 s  CPU   4.7%  RAM    72.4 MB  (1000 linhas)
  MySQL    consulta_simples       0.013 s  CPU   0.0%  RAM    72.5 MB  (1000 linhas)
  MySQL    consulta_complexa      0.053 s  CPU   9.4%  RAM    73.7 MB  (5 linhas)
  MySQL    atualizacao            0.093 s  CPU   1.8%  RAM    75.3 MB  (205 linhas)
  MySQL    exclusao               0.080 s  CPU   2.1%  RAM    76.6 MB  (65 linhas)
  MongoDB  insercao               0.056 s  CPU   0.0%  RAM    32.3 MB  (1000 linhas)
  MongoDB  consulta_simples       0.034 s  CPU   0.0%  RAM    32.6 MB  (1000 linhas)
  MongoDB  consulta_complexa      0.296 s  CPU   1.3%  RAM    35.7 MB  (5 linhas)
  MongoDB  atualizacao            0.043 s  CPU   0.0%  RAM    36.1 MB  (205 linhas)
  MongoDB  exclusao               0.020 s  CPU   0.0%  RAM    36.3 MB  (65 linhas)

=== Dataset pequeno (1000 registros) - rodada 2 ===
  MySQL    insercao               0.090 s  CPU   6.2%  RAM    79.6 MB  (1000 linhas)
  MySQL    consulta_simples       0.013 s  CPU   0.0%  RAM    79.6 MB  (1000 linhas)
  MySQL    consulta_complexa      0.006 s  CPU   0.0%  RAM    79.9 MB  (5 linhas)
  MySQL    atualizacao            0.016 s  CPU  13.0%  RAM    79.9 MB  (205 linhas)
  MySQL    exclusao               0.022 s  CPU   6.3%  RAM    80.1 MB  (65 linhas)
  MongoDB  insercao               0.022 s  CPU   6.3%  RAM    38.2 MB  (1000 linhas)
  MongoDB  consulta_simples       0.007 s  CPU   0.0%  RAM    38.2 MB  (1000 linhas)
  MongoDB  consulta_complexa      0.005 s  CPU   0.0%  RAM    38.2 MB  (5 linhas)
  MongoDB  atualizacao            0.006 s  CPU   0.0%  RAM    38.3 MB  (205 linhas)
  MongoDB  exclusao               0.005 s  CPU  12.2%  RAM    38.3 MB  (65 linhas)

=== Dataset pequeno (1000 registros) - rodada 3 ===
  MySQL    insercao               0.072 s  CPU   9.3%  RAM    81.8 MB  (1000 linhas)
  MySQL    consulta_simples       0.009 s  CPU   0.0%  RAM    81.8 MB  (1000 linhas)
  MySQL    consulta_complexa      0.006 s  CPU   0.0%  RAM    81.9 MB  (5 linhas)
  MySQL    atualizacao            0.013 s  CPU  12.2%  RAM    82.0 MB  (205 linhas)
  MySQL    exclusao               0.010 s  CPU  13.0%  RAM    82.1 MB  (65 linhas)
  MongoDB  insercao               0.028 s  CPU   8.3%  RAM    39.8 MB  (1000 linhas)
  MongoDB  consulta_simples       0.008 s  CPU   0.0%  RAM    39.8 MB  (1000 linhas)
  MongoDB  consulta_complexa      0.005 s  CPU   0.0%  RAM    39.8 MB  (5 linhas)
  MongoDB  atualizacao            0.007 s  CPU  12.2%  RAM    39.8 MB  (205 linhas)
  MongoDB  exclusao               0.004 s  CPU   0.0%  RAM    39.8 MB  (65 linhas)

=== Dataset medio (100000 registros) - rodada 1 ===
  MySQL    insercao               5.409 s  CPU   7.3%  RAM   117.8 MB  (100000 linhas)
  MySQL    consulta_simples       0.856 s  CPU   3.0%  RAM   118.4 MB  (100000 linhas)
  MySQL    consulta_complexa      0.245 s  CPU  11.7%  RAM   120.2 MB  (5 linhas)
  MySQL    atualizacao            0.478 s  CPU  12.5%  RAM   122.6 MB  (19864 linhas)
  MySQL    exclusao               0.535 s  CPU  12.1%  RAM   125.5 MB  (6626 linhas)
  MongoDB  insercao               2.265 s  CPU   7.3%  RAM   130.0 MB  (100000 linhas)
  MongoDB  consulta_simples       1.449 s  CPU   0.7%  RAM   130.0 MB  (100000 linhas)
  MongoDB  consulta_complexa      0.178 s  CPU  11.3%  RAM   130.1 MB  (5 linhas)
  MongoDB  atualizacao            0.499 s  CPU  12.5%  RAM   135.0 MB  (19864 linhas)
  MongoDB  exclusao               0.207 s  CPU  12.5%  RAM   138.1 MB  (6626 linhas)

=== Dataset medio (100000 registros) - rodada 2 ===
  MySQL    insercao               5.092 s  CPU   8.6%  RAM   145.9 MB  (100000 linhas)
  MySQL    consulta_simples       0.957 s  CPU   3.7%  RAM   146.3 MB  (100000 linhas)
  MySQL    consulta_complexa      0.259 s  CPU  12.5%  RAM   148.0 MB  (5 linhas)
  MySQL    atualizacao            0.502 s  CPU  12.5%  RAM   149.7 MB  (19864 linhas)
  MySQL    exclusao               0.550 s  CPU  12.5%  RAM   152.7 MB  (6626 linhas)
  MongoDB  insercao               2.288 s  CPU   8.3%  RAM   193.7 MB  (100000 linhas)
  MongoDB  consulta_simples       1.188 s  CPU   2.8%  RAM   202.7 MB  (100000 linhas)
  MongoDB  consulta_complexa      0.160 s  CPU  12.4%  RAM   202.7 MB  (5 linhas)
  MongoDB  atualizacao            0.439 s  CPU  12.5%  RAM   202.8 MB  (19864 linhas)
  MongoDB  exclusao               0.232 s  CPU  12.5%  RAM   202.8 MB  (6626 linhas)

=== Dataset medio (100000 registros) - rodada 3 ===
  MySQL    insercao              11.069 s  CPU   4.1%  RAM   165.6 MB  (100000 linhas)
  MySQL    consulta_simples       0.823 s  CPU   3.5%  RAM   165.9 MB  (100000 linhas)
  MySQL    consulta_complexa      0.246 s  CPU  10.9%  RAM   167.9 MB  (5 linhas)
  MySQL    atualizacao            0.471 s  CPU  12.9%  RAM   168.7 MB  (19864 linhas)
  MySQL    exclusao               0.549 s  CPU  12.1%  RAM   170.6 MB  (6626 linhas)
  MongoDB  insercao               4.582 s  CPU   3.7%  RAM   207.1 MB  (100000 linhas)
  MongoDB  consulta_simples       0.999 s  CPU   0.8%  RAM   207.1 MB  (100000 linhas)
  MongoDB  consulta_complexa      0.187 s  CPU  12.5%  RAM   207.1 MB  (5 linhas)
  MongoDB  atualizacao            0.556 s  CPU  12.5%  RAM   207.1 MB  (19864 linhas)
  MongoDB  exclusao               0.155 s  CPU  11.3%  RAM   207.1 MB  (6626 linhas)

=== Dataset grande (300000 registros) - rodada 1 ===
  MySQL    insercao              14.783 s  CPU   8.7%  RAM   191.1 MB  (300000 linhas)
  MySQL    consulta_simples       2.455 s  CPU   3.9%  RAM   191.4 MB  (300000 linhas)
  MySQL    consulta_complexa      4.480 s  CPU   2.4%  RAM   196.0 MB  (5 linhas)
  MySQL    atualizacao            1.982 s  CPU  10.2%  RAM   201.3 MB  (60060 linhas)
  MySQL    exclusao               1.759 s  CPU  12.9%  RAM   197.3 MB  (20049 linhas)
  MongoDB  insercao              10.067 s  CPU   5.7%  RAM   307.4 MB  (300000 linhas)
  MongoDB  consulta_simples       5.838 s  CPU   1.0%  RAM   318.7 MB  (300000 linhas)
  MongoDB  consulta_complexa      0.477 s  CPU  12.1%  RAM   318.7 MB  (5 linhas)
  MongoDB  atualizacao            1.281 s  CPU  12.7%  RAM   318.7 MB  (60060 linhas)
  MongoDB  exclusao               0.597 s  CPU  12.5%  RAM   318.7 MB  (20049 linhas)

=== Dataset grande (300000 registros) - rodada 2 ===
  MySQL    insercao              16.003 s  CPU   8.4%  RAM   210.6 MB  (300000 linhas)
  MySQL    consulta_simples       3.123 s  CPU   3.4%  RAM   182.7 MB  (300000 linhas)
  MySQL    atualizacao            3.420 s  CPU   6.2%  RAM   191.8 MB  (60060 linhas)
  MySQL    exclusao               1.791 s  CPU  12.2%  RAM   191.7 MB  (20049 linhas)
  MongoDB  insercao               9.778 s  CPU   5.5%  RAM   342.8 MB  (300000 linhas)
  MongoDB  consulta_simples       6.494 s  CPU   0.7%  RAM   351.5 MB  (300000 linhas)
  MongoDB  consulta_complexa      0.533 s  CPU  12.1%  RAM   351.5 MB  (5 linhas)
  MongoDB  exclusao               0.661 s  CPU   9.0%  RAM   352.0 MB  (20049 linhas)
  MySQL    insercao              14.628 s  CPU   8.4%  RAM   192.7 MB  (300000 linhas)
  MySQL    consulta_simples       4.540 s  CPU   2.1%  RAM   193.0 MB  (300000 linhas)
  MySQL    atualizacao            3.256 s  CPU   7.0%  RAM   198.0 MB  (60060 linhas)
  MySQL    exclusao               2.145 s  CPU  12.6%  RAM   190.0 MB  (20049 linhas)
  MongoDB  insercao               9.327 s  CPU   5.9%  RAM   350.4 MB  (300000 linhas)
  MongoDB  consulta_simples       6.221 s  CPU   0.5%  RAM   328.0 MB  (300000 linhas)
  MongoDB  consulta_complexa      0.400 s  CPU  12.5%  RAM   328.9 MB  (5 linhas)
  MongoDB  atualizacao            1.985 s  CPU  12.6%  RAM   329.2 MB  (60060 linhas)
  MongoDB  exclusao               0.444 s  CPU  13.4%  RAM   329.3 MB  (20049 linhas)
