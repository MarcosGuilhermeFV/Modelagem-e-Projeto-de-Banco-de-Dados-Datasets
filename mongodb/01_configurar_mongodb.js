// =============================================================
// Benchmark MySQL vs MongoDB - configuracao do MongoDB
// Executar no mongosh (ou na aba "Mongosh" do MongoDB Compass)
// ANTES de ativar a autenticacao (veja o README):
//     mongosh mongodb://localhost:27017 mongodb/01_configurar_mongodb.js
// =============================================================

// 1) Usuario administrador: usado so para manutencao e backup (mongodump)
const admin = db.getSiblingDB("admin");
if (!admin.getUser("admin")) {
  admin.createUser({
    user: "admin",
    pwd: "Admin_Ecom2026",
    roles: [{ role: "root", db: "admin" }],
  });
}

// 2) Banco da aplicacao, colecao e indices
const ecommerce = db.getSiblingDB("ecommerce");
if (!ecommerce.getCollectionNames().includes("vendas")) {
  ecommerce.createCollection("vendas");
}
// Os mesmos campos que tem indice no MySQL (chaves estrangeiras da tabela venda)
ecommerce.vendas.createIndex({ "produto.categoria": 1 });
ecommerce.vendas.createIndex({ "cliente.cidade": 1 });
ecommerce.vendas.createIndex({ fornecedor: 1 });

// 3) Usuario da aplicacao: so le e escreve no banco ecommerce (role nativa readWrite)
if (!ecommerce.getUser("app_ecommerce")) {
  ecommerce.createUser({
    user: "app_ecommerce",
    pwd: "App_Ecom2026",
    roles: [{ role: "readWrite", db: "ecommerce" }],
  });
}

print("Usuarios criados:");
printjson(admin.getUser("admin").roles);
printjson(ecommerce.getUser("app_ecommerce").roles);
print("Indices da colecao vendas:");
printjson(ecommerce.vendas.getIndexes().map((i) => i.name));
