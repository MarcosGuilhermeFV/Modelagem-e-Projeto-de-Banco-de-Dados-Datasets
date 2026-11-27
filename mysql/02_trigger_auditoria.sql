-- =============================================================
-- Auditoria: toda venda excluida e registrada em log_exclusao
-- Executar como root, depois do arquivo 01
-- =============================================================
USE ecommerce;

DROP TRIGGER IF EXISTS trg_venda_auditoria_exclusao;

CREATE TRIGGER trg_venda_auditoria_exclusao
AFTER DELETE ON venda
FOR EACH ROW
    INSERT INTO log_exclusao (id_venda, sku, preco, usuario, data_exclusao)
    VALUES (OLD.id_venda, OLD.sku, OLD.preco, USER(), NOW());

-- Teste (depois de rodar o benchmark, com dados na tabela):
-- DELETE FROM venda WHERE id_venda = 1;
-- SELECT * FROM log_exclusao ORDER BY id_log DESC LIMIT 5;
