// =============================================================
// As 5 operacoes do benchmark no MongoDB (as mesmas que o benchmark.py executa)
// Use este arquivo para demonstrar as operacoes no video.
//     mongosh "mongodb://app_ecommerce:App_Ecom2026@localhost:27017/ecommerce?authSource=ecommerce"
// =============================================================
const vendas = db.getSiblingDB("ecommerce").vendas;

// 1) Insercao em massa (o benchmark.py usa insert_many com todos os documentos):
// vendas.insertMany([ { sku: "P6879", produto: { nome: "Jacket", categoria: "Apparel" }, ... }, ... ]);

// 2) Consulta simples
print("Total de documentos:", vendas.find({}).toArray().length);

// 3) Consulta complexa: faturamento por categoria (pipeline de agregacao)
printjson(
  vendas.aggregate([
    {
      $group: {
        _id: "$produto.categoria",
        qtd_vendas: { $sum: 1 },
        faturamento: {
          $sum: { $multiply: ["$preco", { $subtract: [1, { $divide: ["$desconto", 100] }] }] },
        },
        preco_medio: { $avg: "$preco" },
      },
    },
    {
      $project: {
        qtd_vendas: 1,
        faturamento: { $round: ["$faturamento", 2] },
        preco_medio: { $round: ["$preco_medio", 2] },
      },
    },
    { $sort: { faturamento: -1 } },
  ]).toArray()
);

// 4) Atualizacao em lote: aumenta 10% o preco de todos os produtos de Electronics
printjson(vendas.updateMany({ "produto.categoria": "Electronics" }, { $mul: { preco: 1.1 } }));

// 5) Exclusao em lote: remove todas as vendas de clientes de Tokyo
printjson(vendas.deleteMany({ "cliente.cidade": "Tokyo" }));
