import sqlite3
import json
import numpy as np
import os

DB_NAME = "rag.database.db"

def get_connection():
    connection = sqlite3.connect(DB_NAME)
    return connection

def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY,
            filename TEXT,
            full_text TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            document_id INTEGER,
            chunk_text TEXT,
            embedding TEXT
        )
    """)

    connection.commit()
    connection.close()
    print("Tablolar oluşturuldu (veya zaten vardı).")

def insert_document(file_name, full_text):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "INSERT INTO documents (filename, full_text) VALUES (?, ?)",
        (file_name, full_text)
    )

    connection.commit()
    document_id = cursor.lastrowid
    connection.close()
    return document_id

def document_exists(filename):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT id FROM documents WHERE filename = ?", (filename,))
    result = cursor.fetchone()
    connection.close()

    return result is not None

def insert_chunk(document_id, chunk_text, embedding):
    connection = get_connection()
    cursor = connection.cursor()

    embedding_json = json.dumps(embedding)

    cursor.execute(
        "INSERT INTO chunks (document_id, chunk_text, embedding) VALUES (?, ?, ?)",
        (document_id, chunk_text, embedding_json)
    )

    connection.commit()
    connection.close()


def get_all_chunks():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT id, document_id, chunk_text, embedding FROM chunks")
    rows = cursor.fetchall()
    connection.close()

    result = []
    for row in rows:
        chunk_id, document_id, chunk_text, embedding_json = row
        embedding = json.loads(embedding_json)
        result.append({
            "id": chunk_id,
            "document_id": document_id,
            "chunk_text": chunk_text,
            "embedding": embedding
        })

    return result

def chunk_text(text, chunk_size=150, overlap=30):
    words = text.split()
    chunks = []

    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def cosine_similarity(vec_a, vec_b):
    a = np.array(vec_a)
    b = np.array(vec_b)

    dot_product = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    return dot_product / (norm_a * norm_b)

def ingest_documents(folder_path, embedding_model):
    client = embedding_model.get_embedding_client()

    for filename in os.listdir(folder_path):
        if not filename.endswith(".txt"):
            continue

        if document_exists(filename):
            print(f"{filename} zaten işlenmiş, atlanıyor.")
            continue

        filepath = os.path.join(folder_path, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            full_text = f.read()

        document_id = insert_document(filename, full_text)

        chunks = chunk_text(full_text)
        for chunk in chunks:
            response = client.generate_embedding(chunk)
            embedding = response.data[0].embedding
            insert_chunk(document_id, chunk, embedding)

        print(f"{filename} işlendi: {len(chunks)} parça kaydedildi.")

def get_top_chunks(query, embedding_model, top_n=3):
    client = embedding_model.get_embedding_client()
    response = client.generate_embedding(query)
    query_embedding = response.data[0].embedding

    all_chunks = get_all_chunks()

    for chunk in all_chunks:
        similarity = cosine_similarity(query_embedding, chunk["embedding"])
        chunk["similarity"] = similarity

    all_chunks.sort(key=lambda c: c["similarity"], reverse=True)

    return all_chunks[:top_n]

def answer_query(query, embedding_model, chat_model, top_n=3):
    top_chunks = get_top_chunks(query, embedding_model, top_n)

    context = ""
    for chunk in top_chunks:
        context += f"[Kaynak: {chunk['chunk_text'][:30]}...]\n{chunk['chunk_text']}\n\n"

    system_prompt = (
    "Sen bir belge soru-cevap asistanısın. Sana bir BAĞLAM ve bir SORU verilecek. "
    "Kurallar:\n"
    "1. SADECE BAĞLAM içindeki bilgiyi kullan, kendi genel bilgini asla kullanma.\n"
    "2. Eğer BAĞLAM sorunun cevabını içermiyorsa, başka hiçbir açıklama yapmadan "
    "TAM OLARAK şunu yaz: 'Bu bilgi elimdeki belgelerde yok.'\n"
    "3. Cevabın bulunamadığında sebep açıklama, tahmin yapma, sadece o cümleyi yaz.\n\n"
    "Örnek:\n"
    "BAĞLAM: Kediler evcil hayvanlardır.\n"
    "SORU: Fransa'nın başkenti neresidir?\n"
    "CEVAP: Bu bilgi elimdeki belgelerde yok."
)

    user_prompt = f"BAĞLAM:\n{context}\n\nSORU: {query}"

    chat_client = chat_model.get_chat_client()
    response = chat_client.complete_chat([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ])

    return response.choices[0].message.content