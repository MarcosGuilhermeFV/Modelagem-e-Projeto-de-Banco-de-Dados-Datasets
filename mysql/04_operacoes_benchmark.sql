-- =============================================================
-- As 5 operacoes do benchmark (as mesmas que o benchmark.py executa)
-- Use este arquivo para demonstrar as operacoes no video.
-- =============================================================
USE ecommerce;

-- 1) Insercao em massa (o benchmark.py envia lotes de 1.000 linhas assim):
-- INSERT INTO venda (sku, id_produto, codigo_fornecedor, id_localizacao, preco, desconto,
--                    taxa_imposto, estoque, faixa_etaria, genero, custo_frete, metodo_envio,
--                    taxa_devolucao, sazonal, indice_popularidade)
-- VALUES ('P6879', 18, 'S535', 9, 53.85, 5, 15, 150, '35-44', 'Male', 23.32, 'Standard', 4.49, 1, 56),
--        (18 = id do produto Jacket; 9 = id da localizacao New York)
--        (...), (...);

-- 2) Consulta simples
SELECT * FROM venda;

-- 3) Consulta complexa: faturamento por categoria (2 JOINs + GROUP BY)
SELECT c.nome AS categoria,
       COUNT(*) AS qtd_vendas,
       ROUND(SUM(v.preco * (1 - v.desconto / 100)), 2) AS faturamento,
       ROUND(AVG(v.preco), 2) AS preco_medio
FROM venda v
JOIN produto p   ON p.id_produto = v.id_produto
JOIN categoria c ON c.id_categoria = p.id_categoria
GROUP BY c.nome
ORDER BY faturamento DESC;

-- 4) Atualizacao em lote: aumenta 10% o preco de todos os produtos de Electronics
UPDATE venda v
JOIN produto p   ON p.id_produto = v.id_produto
JOIN categoria c ON c.id_categoria = p.id_categoria
SET v.preco = v.preco * 1.10
WHERE c.nome = 'Electronics';

-- 5) Exclusao em lote: remove todas as vendas de clientes de Tokyo
--    (o trigger grava cada linha removida em log_exclusao)
DELETE v
FROM venda v
JOIN localizacao l ON l.id_localizacao = v.id_localizacao
WHERE l.cidade = 'Tokyo';

SELECT COUNT(*) AS linhas_no_log FROM log_exclusao;
