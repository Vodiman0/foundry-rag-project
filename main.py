from foundry_local_sdk import Configuration, FoundryLocalManager
import db

# Foundry Local'i başlat
config = Configuration(app_name="rag-assistant")
FoundryLocalManager.initialize(config)
manager = FoundryLocalManager.instance

# Embedding modelini yükle
embedding_model = manager.catalog.get_model("qwen3-embedding-0.6b")
if not embedding_model.is_cached:
    embedding_model.download()
embedding_model.load()

# Chat modelini yükle
chat_model = manager.catalog.get_model("phi-3.5-mini")
if not chat_model.is_cached:
    chat_model.download()
chat_model.load()

# Veritabanı tablolarını hazırla
db.create_tables()

# Belgeleri işle (zaten işlenmişse otomatik atlanır)
db.ingest_documents("data/documents", embedding_model)

print("\nSistem hazır! Sorularınızı yazın. Çıkmak için 'exit' yazın.\n")

# Ana döngü
while True:
    query = input("Soru: ")

    if query.lower() == "exit":
        print("Görüşürüz!")
        break

    answer = db.answer_query(query, embedding_model, chat_model)
    print(f"Cevap: {answer}\n")