"""
Lezzet Kapısı — LangChain ChromaDB'ye kaydet
export OPENAI_API_KEY='sk-...'
python kaydet.py
"""

import os
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENAI_API_KEY")

# ── Her chunk'a ilgili bağlam eklendi, cross-reference ile retrieval güçlendirildi ──
documents_raw = [
    {
        "id": "lezzet_kapisi_genel_001",
        "metin": (
            "Lezzet Kapısı, Bartın Üniversitesi Mühendislik, Mimarlık ve Tasarım Fakültesi "
            "Bilgisayar Mühendisliği Bölümü bünyesinde geliştirilmiş bir bitirme projesidir. "
            "Projeyi geliştiren öğrenciler Kadir Deliceli ve Erdem Kılıç'tır. "
            "Danışman hoca Doç. Dr. Evrim Güler'dir. "
            "Proje, modern mobil uygulama trendleri ile yapay zekayı gastronomi alanında "
            "birleştiren yenilikçi bir platform olarak tasarlanmıştır."
        ),
        "metadata": {
            "kategori": "proje_genel",
            "konu": "proje tanımı",
            "etiketler": "lezzet kapısı, bitirme projesi, bartın üniversitesi, gastronomi, mobil uygulama",
        },
    },
    {
        "id": "lezzet_kapisi_genel_002",
        "metin": (
            "Lezzet Kapısı projesi geleneksel sipariş uygulamalarının ötesine geçerek tamamen "
            "yemek, menü ve restoran keşfi ile objektif değerlendirme süreçlerine odaklanan "
            "kapsamlı bir gastronomi inceleme platformudur. Platform; restoran işletmelerinin "
            "menülerini dinamik biçimde entegre edebildiği, kullanıcıların mekanları, menüleri "
            "ve tabakları detaylıca analiz edebildiği bir gösterge paneli (dashboard) ve mobil "
            "arayüz mimarisine sahiptir."
        ),
        "metadata": {
            "kategori": "proje_genel",
            "konu": "platform amacı ve mimarisi",
            "etiketler": "gastronomi platformu, restoran keşfi, menü değerlendirme, dashboard",
        },
    },
    {
        "id": "ekip_danisман_001",
        "metin": (
            "Lezzet Kapısı projesinin danışmanı Doç. Dr. Evrim Güler'dir. "
            "Proje, Doç. Dr. Evrim Güler danışmanlığında yürütülmüştür. "
            "Danışman hocası Evrim Güler'dir. "
            "Proje Bartın Üniversitesi Bilgisayar Mühendisliği Bölümü'nde yapılmıştır."
        ),
        "metadata": {
            "kategori": "ekip",
            "konu": "danışman",
            "kisi": "Doç. Dr. Evrim Güler",
            "etiketler": "danışman, evrim güler, akademik danışman, hoca",
        },
    },
    {
        "id": "ekip_ogrenciler_001",
        "metin": (
            "Lezzet Kapısı projesini geliştiren öğrenciler Kadir Deliceli ve Erdem Kılıç'tır. "
            "Proje ekibi iki bilgisayar mühendisliği öğrencisinden oluşmaktadır: Kadir Deliceli ve Erdem Kılıç. "
            "Projeyi yapan, geliştiren kişiler Kadir Deliceli ile Erdem Kılıç'tır. "
            "Bu proje Bartın Üniversitesi'nde Doç. Dr. Evrim Güler danışmanlığında tamamlanmıştır."
        ),
        "metadata": {
            "kategori": "ekip",
            "konu": "geliştirici öğrenciler",
            "kisiler": "Kadir Deliceli, Erdem Kılıç",
            "etiketler": "öğrenci, geliştirici, kadir deliceli, erdem kılıç, proje ekibi",
        },
    },
    {
        "id": "ekip_universite_001",
        "metin": (
            "Lezzet Kapısı projesi Bartın Üniversitesi'nde geliştirilmiştir. "
            "Proje, Bartın Üniversitesi Mühendislik, Mimarlık ve Tasarım Fakültesi "
            "Bilgisayar Mühendisliği Bölümü'nün bitirme projesidir. "
            "Projeyi yapanlar Kadir Deliceli ve Erdem Kılıç'tır. "
            "Danışman hoca Doç. Dr. Evrim Güler'dir."
        ),
        "metadata": {
            "kategori": "ekip",
            "konu": "üniversite ve bölüm",
            "etiketler": "bartın üniversitesi, bilgisayar mühendisliği, fakülte, bölüm",
        },
    },
    {
        "id": "kullanici_arama_001",
        "metin": (
            "Kullanıcılar platformda restoran aramak için ana ekrandaki Arama (Search) butonuna "
            "tıklar ve istedikleri restoran adına göre arama yapabilirler. Ekranın sağ üst "
            "köşesindeki şehir filtresi ile aramayı belirli bir lokasyona göre daraltmak mümkündür."
        ),
        "metadata": {
            "kategori": "kullanici_akisi",
            "konu": "restoran arama ve filtreleme",
            "etiketler": "arama, search, şehir filtresi, restoran arama, lokasyon",
        },
    },
    {
        "id": "kullanici_yorum_001",
        "metin": (
            "Kullanıcılar bir restoranı veya menüyü inceledikten sonra yorum bırakmak için "
            "ilgili sayfanın en altına inerek restoran veya menüye özel yorum yazabilirler. "
            "Yıldız puanlama sistemi ile puan da verilebilir. İncelenen içerik bir menü ise "
            "kullanıcılar 'fiyat-performans' alanından yemeğin ödenen ücreti hak edip etmediğini "
            "ayrıca oylayabilirler."
        ),
        "metadata": {
            "kategori": "kullanici_akisi",
            "konu": "yorum ve puanlama",
            "etiketler": "yorum, puan, yıldız, fiyat performans, değerlendirme, rating",
        },
    },
    {
        "id": "kullanici_hesap_001",
        "metin": (
            "Kullanıcılar şifre, profil fotoğrafı veya kullanıcı adı gibi hesap bilgilerini "
            "güncellemek için Ayarlar (Settings) butonuna basarak ilgili alanları değiştirip "
            "kaydedebilirler. Bu özellik hem standart kullanıcılar hem de işletme hesapları "
            "için geçerlidir."
        ),
        "metadata": {
            "kategori": "kullanici_akisi",
            "konu": "hesap ve profil güncelleme",
            "etiketler": "ayarlar, settings, profil fotoğrafı, şifre, kullanıcı adı, hesap güncelleme",
        },
    },
    {
        "id": "isletme_menu_ekleme_001",
        "metin": (
            "İşletmeler restoranlarına yeni menü (yemek) eklemek için menü simgesine tıklar. "
            "Yeni menü eklerken yemeğin resmi, kategorisi ve fiyat bilgisi gibi zorunlu alanlar "
            "doldurulur. Bu adımlar tamamlandıktan sonra yeni menü sisteme hızlıca kaydedilir."
        ),
        "metadata": {
            "kategori": "isletme_akisi",
            "konu": "menü ekleme",
            "etiketler": "menü ekle, yemek ekle, restoran yönetimi, fiyat, kategori",
        },
    },
    {
        "id": "isletme_menu_yonetim_001",
        "metin": (
            "İşletmeler mevcut menülerini yönetmek, güncellemek veya silmek için 'Menü' butonuna "
            "basar. Bu ekranda tüm menüler toplu görüntülenebilir; fiyat veya içerik değişikliği "
            "yapılabilir ya da menü tamamen listeden kaldırılabilir."
        ),
        "metadata": {
            "kategori": "isletme_akisi",
            "konu": "menü yönetimi ve güncelleme",
            "etiketler": "menü güncelle, menü sil, menü yönetimi, fiyat güncelleme",
        },
    },
    {
        "id": "ai_lezzet_dedektifi_genel_001",
        "metin": (
            "Lezzet Dedektifi, Lezzet Kapısı uygulamasına entegre edilmiş yapay zeka destekli "
            "akıllı yemek asistanıdır. Uygulamanın en yenilikçi ve ayırt edici özelliğini "
            "oluşturmaktadır. Lezzet Dedektifi aynı anda hem uygulama içi rehber hem de canlı "
            "gastronomi danışmanı olarak çalışır."
        ),
        "metadata": {
            "kategori": "yapay_zeka",
            "konu": "lezzet dedektifi genel tanım",
            "etiketler": "lezzet dedektifi, yapay zeka, AI asistan, akıllı asistan",
        },
    },
    {
        "id": "ai_lezzet_dedektifi_navigasyon_001",
        "metin": (
            "Lezzet Dedektifi kullanıcıların sistem hakkındaki sorularını yanıtlar. "
            "Örneğin 'Profil resmimi nereden değiştirebilirim?' gibi sorularda Ayarlar (Settings) "
            "menüsüne yönelik dinamik navigasyon yönlendirmeleri sunarak kullanıcı deneyimini "
            "(UX) en üst seviyeye çıkarır."
        ),
        "metadata": {
            "kategori": "yapay_zeka",
            "konu": "navigasyon yönlendirme",
            "etiketler": "lezzet dedektifi, navigasyon, kullanıcı yönlendirme, UX, rehber",
        },
    },
    {
        "id": "ai_lezzet_dedektifi_yemek_arama_001",
        "metin": (
            "Lezzet Dedektifi semantik arama ve doğal dil işleme (NLP) yetenekleri sayesinde "
            "'Ben mantı yemek istiyorum' gibi soyut kullanıcı taleplerini analiz eder ve sisteme "
            "kayıtlı restoranlar içindeki en uygun menüleri listeler. Farklı işletmelerin menü "
            "varyasyonlarını fiyat, içerik ve kullanıcı puanları bazında karşılaştırabilir."
        ),
        "metadata": {
            "kategori": "yapay_zeka",
            "konu": "semantik yemek arama ve karşılaştırma",
            "etiketler": "semantik arama, NLP, doğal dil işleme, yemek önerisi, menü karşılaştırma",
        },
    },
    {
        "id": "ai_lezzet_dedektifi_yonlendirme_001",
        "metin": (
            "Lezzet Dedektifi kullanıcıları doğrudan ilgili menü veya restoran detay sayfalarına "
            "yönlendirir ve karar verme süreçlerini hızlandırır. Asistan, menü veya restoran "
            "sayfalarına köprü (link) kurarak kullanıcıların tek tıkla ilgili içeriğe ulaşmasını sağlar."
        ),
        "metadata": {
            "kategori": "yapay_zeka",
            "konu": "sayfa yönlendirme ve köprüleme",
            "etiketler": "lezzet dedektifi, yönlendirme, link, detay sayfası, karar destek",
        },
    },
    {
        "id": "teknik_mimari_001",
        "metin": (
            "Lezzet Kapısı teknik açıdan veri tutarlılığı sağlayan bir arka plan mimarisine, "
            "net kullanıcı ve işletme iş akışlarına ve Lezzet Dedektifi'nin sunduğu canlı asistan "
            "konseptine sahiptir. Platform ölçeklenebilir ve yüksek katma değerli bir yazılım "
            "çözümü olarak tasarlanmıştır."
        ),
        "metadata": {
            "kategori": "teknik",
            "konu": "mimari ve ölçeklenebilirlik",
            "etiketler": "mimari, backend, ölçeklenebilir, yazılım, teknik altyapı",
        },
    },
]

# LangChain Document nesnelerine çevir
docs = [
    Document(page_content=d["metin"], metadata=d["metadata"], id=d["id"])
    for d in documents_raw
]

# Embedding + Chroma'ya kaydet
embeddings = OpenAIEmbeddings(model="text-embedding-3-large", api_key=key)

vectorstore = Chroma.from_documents(
    documents=docs,
    embedding=embeddings,
    collection_name="lezzet_kapisi",
    persist_directory="./lezzet_kapisi_db",
)

print(f"✅ {len(docs)} döküman ChromaDB'ye kaydedildi.")