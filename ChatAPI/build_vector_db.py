import warnings
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.schema import Document

warnings.filterwarnings("ignore")

load_dotenv(dotenv_path=r".env")

# model
llm = ChatOpenAI(model="gpt-3.5-turbo")

# dokümanlar
docs = [
    Document(
        page_content="""Lezzet Kapısı, modern yapay zeka teknolojileri kullanılarak geliştirilen akıllı bir yemek ve tarif platformudur. 
Bu proje Bartın Üniversitesi Bilgisayar Mühendisliği Öğrencileri Erdem Kılıç ve Kadir Deliceli tarafından geliştirilmiştir. 
Projenin akademik danışmanlığını Dr. Evrim Güler üstlenmektedir. 
Projenin temel amacı kullanıcıların yalnızca klasik tariflere ulaşmasını sağlamak değil, aynı zamanda yapay zeka destekli sistemlerle 
kişiselleştirilmiş yemek önerileri, akıllı tarif arama, yorum analizi ve semantik benzerlik tabanlı içerik keşfi sunmaktır.""",
        metadata={"bolum": "Genel Tanıtım", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Projenin Amacı: Lezzet Kapısı projesi, geleneksel yemek uygulamalarının ötesine geçerek kullanıcı deneyimini 
yapay zeka destekli sistemlerle geliştirmeyi amaçlamaktadır. Kullanıcılar uygulama içerisinde:
- Yemek tarifleri paylaşabilir
- Tariflere yorum yapabilir
- Tarifleri beğenebilir
- Tarif kaydedebilir
- Kişiselleştirilmiş öneriler alabilir
- Yapay zeka destekli yemek aramaları gerçekleştirebilir.
Bu sistem modern mikroservis mimarisi ile geliştirilmektedir.""",
        metadata={"bolum": "Projenin Amacı", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Kullanılan Teknolojiler: Projede birçok modern yazılım teknolojisi birlikte kullanılmaktadır. 
Backend tarafında: Python, FastAPI, Firebase, ChromaDB, Docker, Kubernetes, Jenkins, YOLO tabanlı görüntü işleme servisleri kullanılmaktadır. 
Mobil uygulama tarafında ise: Kotlin, Jetpack Compose, MVVM mimarisi, Room Database, ViewModel yapıları tercih edilmektedir.""",
        metadata={"bolum": "Kullanılan Teknolojiler", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""RAG Mimarisi ve Yapay Zeka Entegrasyonu: Lezzet Kapısı projesinin en önemli özelliklerinden biri 
RAG yani Retrieval Augmented Generation mimarisini kullanmasıdır. Bu yapı sayesinde sistem yalnızca sabit verilerle değil, 
aynı zamanda kullanıcı tarafından yüklenen içerikler, tarif açıklamaları ve yorumlar üzerinden semantik arama gerçekleştirebilmektedir. 
RAG sistemi şu aşamalardan oluşmaktadır: veri toplama, chunking işlemi, embedding oluşturma, ChromaDB içerisine kayıt, similarity search, LLM context üretimi. 
Bu sayede kullanıcılar doğal dil ile arama yapabilmektedir.""",
        metadata={"bolum": "RAG Mimarisi", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""ChromaDB Kullanımı: Projede vector database olarak ChromaDB tercih edilmiştir. ChromaDB sayesinde 
tarif embeddingleri, kullanıcı yorumları, yemek açıklamaları, restoran içerikleri vektör formatında saklanmaktadır. 
Örneğin kullanıcı 'Protein ağırlıklı tavuk yemeği öner' şeklinde arama yaptığında sistem semantik similarity kullanarak 
en uygun tarifleri kullanıcıya sunabilmektedir.""",
        metadata={"bolum": "ChromaDB Kullanımı", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Mikroservis Mimarisi: Lezzet Kapısı sistemi monolitik yapı yerine mikroservis mimarisi ile geliştirilmektedir. 
Sistem içerisinde yorum analiz servisi, görüntü sınıflandırma servisi, tarif yönetim servisi, kullanıcı yönetim servisi, 
recommendation servisi gibi bağımsız servisler bulunmaktadır. Bu yaklaşım sistemin ölçeklenebilirliğini artırmaktadır.""",
        metadata={"bolum": "Mikroservis Mimarisi", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Kubernetes ve DevOps Süreçleri: Projede deployment süreçleri Kubernetes altyapısı üzerinden gerçekleştirilmektedir. 
Kubernetes sayesinde pod yönetimi, autoscaling, container orchestration, service discovery, ingress yönetimi sağlanmaktadır. 
CI/CD süreçlerinde Jenkins kullanılmaktadır. Kaniko ile container image build işlemleri gerçekleştirilmektedir.""",
        metadata={"bolum": "Kubernetes ve DevOps", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Yapay Zeka Destekli Özellikler: Sistem içerisinde birçok yapay zeka özelliği bulunmaktadır. 
Bunlardan bazıları: otomatik yorum sınıflandırma, toksik içerik tespiti, yemek görseli sınıflandırma, benzer tarif önerme, 
semantik arama, kullanıcı davranışı analizi. YOLO tabanlı görüntü işleme sistemleri sayesinde yemek görselleri analiz edilebilmektedir.""",
        metadata={"bolum": "Yapay Zeka Özellikleri", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Mobil Uygulama Yapısı: Mobil uygulama modern Android geliştirme standartlarına uygun şekilde geliştirilmektedir. 
Jetpack Compose kullanılarak reactive UI yapısı oluşturulmuştur. MVVM mimarisi ile maintainable kod yapısı hedeflenmiştir. 
Kullanıcılar mobil uygulama üzerinden tarif görüntüleme, tarif paylaşımı, favori kaydetme, yorum yapma, AI destekli arama işlemlerini gerçekleştirebilmektedir.""",
        metadata={"bolum": "Mobil Uygulama", "kaynak": "lezzet_kapisi"}
    ),
    Document(
        page_content="""Akademik Katkı ve Gelecek Hedefleri: Bu proje Bartın Üniversitesi öğrencileri Erdem Kılıç ve Kadir Deliceli 
tarafından geliştirilmekte olup danışmanlığını Dr. Evrim Güler yürütmektedir. Proje RAG sistemleri, vector database kullanımı, 
recommendation system, mikroservis mimarisi, cloud-native deployment alanlarında uygulamalı deneyim sunmaktadır. 
İlerleyen aşamalarda gerçek zamanlı öneri sistemleri, AI chatbot entegrasyonu, çoklu dil desteği, gelişmiş recommendation engine, 
kullanıcı alışkanlığı analizi, restoran entegrasyonları gibi özelliklerle geliştirilmesi planlanmaktadır.""",
        metadata={"bolum": "Akademik Katkı ve Gelecek", "kaynak": "lezzet_kapisi"}
    ),
]

# chunklara ayır
text_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=100)
splits = text_splitter.split_documents(docs)
print(f"{len(splits)} chunk oluşturuldu.")

# chromaya kaydet
vector_store = Chroma.from_documents(
    documents=splits,
    embedding=OpenAIEmbeddings()
)
print("Vector store hazır.")

# prompt
prompt = ChatPromptTemplate.from_template("""
Sen Lezzet Kapısı projesi hakkında bilgi veren yardımcı bir asistansın. 
Aşağıdaki bağlamı kullanarak soruyu Türkçe olarak yanıtla.
Eğer bağlamda cevap yoksa "Bu bilgi dokümanda yer almıyor." de, uydurma.

Bağlam:
{context}

Soru:
{question}

Cevap:
""")

if __name__ == "__main__":
    while True:
        question = input("\n> Sorunuzu giriniz: ")

        if question.lower() in ["çıkış", "exit", "quit"]:
            print("Görüşürüz!")
            break

        similarity_docs = vector_store.similarity_search(query=question, k=3)

        context = ""
        for doc in similarity_docs:
            context += " " + doc.page_content

        prompt_val = prompt.invoke({
            "question": question,
            "context": context
        })

        response = llm.invoke(prompt_val)
        print(response.content)