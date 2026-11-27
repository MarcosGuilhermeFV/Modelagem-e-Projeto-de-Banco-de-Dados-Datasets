# Benchmark: MySQL vs MongoDB

Trabalho da disciplina **Modelagem e Projeto de Banco de Dados** (2026/2, EAD), professor Alexandre Barbosa de Souza.

**Integrantes:** Marcos Guilherme Ferreira Vitório, Rodolfo Stein Morellato Rubim e Davi Nunes de Lima Pinto.

O projeto compara o MySQL (relacional) e o MongoDB (documental) em 5 operações
(inserção em massa, consulta simples, consulta complexa, atualização em lote e exclusão em lote),
usando um dataset de e-commerce em 3 tamanhos: 1 mil, 100 mil e 300 mil registros.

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
