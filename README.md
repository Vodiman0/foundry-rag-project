# Offline RAG Belge Soru-Cevap Asistanı

Microsoft Foundry Local kullanılarak geliştirilmiş, tamamen çevrimdışı çalışan bir RAG (Retrieval-Augmented Generation) tabanlı belge soru-cevap sistemi. Bu proje, Microsoft'un yaz okulu programı kapsamında geliştirilmiştir.

## Proje Hakkında

Sistem, yerel bir belge kümesi üzerinde kullanıcıların sorduğu soruları yanıtlar. Tüm işlem cihaz üzerinde gerçekleşir; hiçbir aşamada internet bağlantısına veya bulut servisine ihtiyaç duyulmaz.

Çalışma mantığı üç adımdan oluşur:
1. **Retrieval:** Kullanıcının sorusuyla en alakalı belge parçaları bulunur.
2. **Augmentation:** Bulunan parçalar, dil modeline bağlam olarak sunulur.
3. **Generation:** Model, yalnızca verilen bağlama dayanarak cevap üretir.

## Özellikler

- Tamamen çevrimdışı çalışır, internet gerektirmez
- Belgeleri otomatik olarak parçalara böler (chunking) ve embedding üretir
- SQLite ile kalıcı veri saklama — aynı belge birden fazla kez işlenmez (idempotent ingestion)
- Kosinüs benzerliği ile en alakalı belge parçalarını bulur
- Bağlamda bulunmayan sorularda halüsinasyon yapmadan "Bu bilgi elimdeki belgelerde yok." cevabı verir
- Basit, etkileşimli komut satırı (CLI) arayüzü

## Kullanılan Teknolojiler

| Teknoloji | Amaç |
|---|---|
| Microsoft Foundry Local | Yerel LLM ve embedding modeli çalıştırma |
| Python | Ana geliştirme dili |
| SQLite | Belge ve embedding verilerinin kalıcı saklanması |
| NumPy | Kosinüs benzerliği hesaplama |
| `qwen3-embedding-0.6b` | Embedding modeli |
| `phi-3.5-mini` | Cevap üretme (chat) modeli |

## Kurulum

### Gereksinimler
- Python 3.11+
- [Foundry Local](https://learn.microsoft.com/azure/ai-foundry/foundry-local/) kurulu olmalı

### Adımlar

1. Bu depoyu klonlayın veya indirin.

2. Sanal ortam oluşturun ve aktive edin:
   ```
   python -m venv venv
   venv\Scripts\activate
   ```

3. Gerekli paketleri kurun:
   ```
   pip install -r requirements.txt
   ```

4. `data/documents` klasörüne kendi `.txt` belgelerinizi ekleyin (proje, örnek olarak kendi geliştirme planını anlatan 5 belge içerir).

## Kullanım

Programı başlatmak için:
```
python main.py
```

İlk çalıştırmada modeller indirilir ve belgeler işlenir (bu işlem birkaç dakika sürebilir, sonraki çalıştırmalarda modeller önbellekten yüklenir ve belgeler zaten işlenmiş olduğu için atlanır). Sistem hazır olduğunda sorularınızı yazabilirsiniz:

```
Soru: Faz 1'de neler öğreniliyor?
Cevap: RAG kavramının öğrenilmesi, Microsoft Foundry Local'in kurulumu, "Hello Model"
testi yapılması ve temel bir Python proje iskeletinin oluşturulması.

Soru: Fransa'nın başkenti neresidir?
Cevap: Bu bilgi elimdeki belgelerde yok.
```

Çıkmak için `exit` yazmanız yeterlidir.

## Proje Yapısı

```
foundry-rag-project/
  main.py              # Uygulamanın giriş noktası, model yükleme ve CLI döngüsü
  db.py                # Veritabanı, chunking, embedding, retrieval ve LLM entegrasyonu
  data/
    documents/         # İşlenecek .txt belgeleri
  rag.database.db       # SQLite veritabanı (otomatik oluşur)
  requirements.txt
  README.md
```

## Nasıl Çalışıyor?

1. **Ingestion:** `data/documents` klasöründeki her `.txt` belgesi okunur, ~150 kelimelik parçalara (chunk) bölünür (parçalar arasında 30 kelimelik örtüşme bırakılarak cümlelerin bölünmesi önlenir), her parça için embedding üretilir ve SQLite'a kaydedilir. Bir belge zaten işlenmişse tekrar işlenmez.
2. **Retrieval:** Kullanıcı bir soru sorduğunda, sorunun embedding'i üretilir ve veritabanındaki tüm parçaların embedding'leriyle kosinüs benzerliği hesaplanır. En yüksek benzerlik skoruna sahip 3 parça seçilir.
3. **Generation:** Seçilen parçalar bir bağlam (context) metni olarak birleştirilir ve modele, yalnızca bu bağlamı kullanmasını, bağlamda cevap yoksa "Bu bilgi elimdeki belgelerde yok." demesini söyleyen bir sistem talimatıyla birlikte gönderilir.

## Bilinen Sınırlamalar

- Kullanılan `phi-3.5-mini` modeli küçük boyutlu olduğu için, cevapların dil akıcılığı zaman zaman istenen seviyede olmayabilir.
- Chunking stratejisi sabit kelime sayısına dayalıdır; anlamsal bölümleme (örneğin paragraf bazlı) kullanılmamıştır.
- Sistem yalnızca `.txt` formatındaki belgeleri işleyebilir.

## Geliştirme Süreci

Proje, Foundry Local kurulumu ve model seçimiyle başlayıp; embedding üretimi, SQLite entegrasyonu, chunking, kosinüs benzerliği ile retrieval, ve son olarak LLM tabanlı cevap üretimi olacak şekilde adım adım geliştirilmiştir.

Süreç boyunca karşılaşılan başlıca zorluklardan biri, küçük dil modellerinin bazen bağlam dışı bilgi üretme (halüsinasyon) eğilimiydi. Bu sorun, sistem talimatının (system prompt) net, numaralandırılmış kurallar ve bir örnek (few-shot) içerecek şekilde güçlendirilmesiyle çözülmüştür. Ayrıca ilk sürümde belgelerin her program çalıştırmasında yeniden işlenip veritabanında yinelenmesi tespit edilmiş; bu, ingestion fonksiyonuna bir "belge zaten var mı" kontrolü eklenerek kalıcı olarak giderilmiştir.
