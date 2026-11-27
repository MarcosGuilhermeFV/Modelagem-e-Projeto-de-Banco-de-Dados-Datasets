"""
Configuracoes do benchmark. Troque Sua senha aqui pela senha do root do MySQL.
"""

# root: usado SO para limpar a tabela entre as rodadas (fora da medicao)
MYSQL_ADMIN = {
    "host": "localhost",
    "user": "root",
    "password": "Sua senha aqui",
    "database": "ecommerce",
}

# Usuario da aplicacao (privilegios restritos): executa todas as operacoes medidas
MYSQL_APP = {
    "host": "localhost",
    "user": "app_ecommerce",
    "password": "App_Ecom2026",
    "database": "ecommerce",
}

# Usuario da aplicacao no MongoDB
MONGO_APP_URI = "mongodb://app_ecommerce:App_Ecom2026@localhost:27017/ecommerce?authSource=ecommerce"

# Quantas vezes cada operacao e repetida (o resultado final e a media)
RODADAS = 3

# Parametros das operacoes em lote
CATEGORIA_ATUALIZACAO = "Electronics"  # aumenta 10% o preco desta categoria
CIDADE_EXCLUSAO = "Tokyo"              # remove as vendas desta cidade
