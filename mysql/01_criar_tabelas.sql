-- =============================================================
-- Benchmark MySQL vs MongoDB - criacao do banco (MySQL 8)
-- Executar como root no MySQL Workbench
-- (ou no terminal: mysql -u root -p < mysql/01_criar_tabelas.sql)
-- =============================================================

DROP DATABASE IF EXISTS ecommerce;
CREATE DATABASE ecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE ecommerce;

-- Categoria do produto (Apparel, Books, Electronics...)
CREATE TABLE categoria (
    id_categoria INT AUTO_INCREMENT PRIMARY KEY,
    nome         VARCHAR(30) NOT NULL UNIQUE
);

-- Produto (Jacket, Camera, Fiction...). Cada produto pertence a uma categoria.
CREATE TABLE produto (
    id_produto   INT AUTO_INCREMENT PRIMARY KEY,
    nome         VARCHAR(50) NOT NULL UNIQUE,
    id_categoria INT NOT NULL,
    CONSTRAINT fk_produto_categoria
        FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria)
);

-- Fornecedor. O dataset so traz o codigo (ex.: S535).
CREATE TABLE fornecedor (
    codigo_fornecedor VARCHAR(10) PRIMARY KEY
);

-- Cidade/pais do cliente (ex.: New York / USA)
CREATE TABLE localizacao (
    id_localizacao INT AUTO_INCREMENT PRIMARY KEY,
    cidade         VARCHAR(50) NOT NULL,
    pais           VARCHAR(50) NOT NULL,
    UNIQUE KEY uk_localizacao (cidade, pais)
);

-- Venda: cada linha do CSV vira uma venda
CREATE TABLE venda (
    id_venda            INT AUTO_INCREMENT PRIMARY KEY,
    sku                 VARCHAR(10)      NOT NULL,  -- "Product ID" original (nao e unico)
    id_produto          INT              NOT NULL,
    codigo_fornecedor   VARCHAR(10)      NOT NULL,
    id_localizacao      INT              NOT NULL,
    preco               DECIMAL(10,2)    NOT NULL,
    desconto            TINYINT UNSIGNED NOT NULL,  -- em %
    taxa_imposto        TINYINT UNSIGNED NOT NULL,  -- em %
    estoque             INT              NOT NULL,
    faixa_etaria        VARCHAR(10)      NOT NULL,
    genero              VARCHAR(15)      NOT NULL,
    custo_frete         DECIMAL(8,2)     NOT NULL,
    metodo_envio        VARCHAR(15)      NOT NULL,
    taxa_devolucao      DECIMAL(5,2)     NOT NULL,  -- em %
    sazonal             BOOLEAN          NOT NULL,
    indice_popularidade TINYINT UNSIGNED NOT NULL,  -- 0 a 100
    CONSTRAINT fk_venda_produto
        FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CONSTRAINT fk_venda_fornecedor
        FOREIGN KEY (codigo_fornecedor) REFERENCES fornecedor (codigo_fornecedor),
    CONSTRAINT fk_venda_localizacao
        FOREIGN KEY (id_localizacao) REFERENCES localizacao (id_localizacao)
);
-- Indices: o MySQL cria um indice automatico para cada chave estrangeira
-- (id_produto, codigo_fornecedor e id_localizacao). Eles sao usados nos JOINs,
-- na atualizacao por categoria e na exclusao por cidade.

-- Tabela de auditoria, preenchida pelo trigger (arquivo 02)
CREATE TABLE log_exclusao (
    id_log        INT AUTO_INCREMENT PRIMARY KEY,
    id_venda      INT           NOT NULL,
    sku           VARCHAR(10)   NOT NULL,
    preco         DECIMAL(10,2) NOT NULL,
    usuario       VARCHAR(100)  NOT NULL,
    data_exclusao DATETIME      NOT NULL
);
