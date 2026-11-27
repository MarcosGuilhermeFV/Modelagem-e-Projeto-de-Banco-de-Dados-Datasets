-- =============================================================
-- Seguranca: usuario da aplicacao com privilegios restritos
-- Executar como root, depois dos arquivos 01 e 02
-- =============================================================
-- O benchmark usa este usuario (e nao o root) para todas as operacoes medidas.
-- Ele so acessa o banco ecommerce e nao pode criar/apagar tabelas nem criar usuarios.

DROP USER IF EXISTS 'app_ecommerce'@'localhost';
CREATE USER 'app_ecommerce'@'localhost' IDENTIFIED BY 'App_Ecom2026';

-- Tabelas de apoio: so ler e inserir
GRANT SELECT, INSERT ON ecommerce.categoria   TO 'app_ecommerce'@'localhost';
GRANT SELECT, INSERT ON ecommerce.produto     TO 'app_ecommerce'@'localhost';
GRANT SELECT, INSERT ON ecommerce.fornecedor  TO 'app_ecommerce'@'localhost';
GRANT SELECT, INSERT ON ecommerce.localizacao TO 'app_ecommerce'@'localhost';

-- Vendas: CRUD completo
GRANT SELECT, INSERT, UPDATE, DELETE ON ecommerce.venda TO 'app_ecommerce'@'localhost';

-- Auditoria: a aplicacao so pode LER o log (nao pode apagar nem alterar)
GRANT SELECT ON ecommerce.log_exclusao TO 'app_ecommerce'@'localhost';

SHOW GRANTS FOR 'app_ecommerce'@'localhost';

-- Evidencia para o relatorio: conectado como app_ecommerce, os comandos
-- abaixo devem FALHAR com "command denied to user":
--   DROP TABLE ecommerce.venda;
--   DELETE FROM ecommerce.log_exclusao;
--   CREATE USER 'teste'@'localhost';
