import random

from firebase_admin import firestore
from langchain.tools import tool
from sqlalchemy.sql.traversals import compare

from connect_firebase import db


# ****************** FOOD TOOLS ********************************************
def build_food_item(data: dict) -> dict:


    # Firestore Timestamp → Kotlin uyumlu dict

    return {
        "active": data.get("active", False),
        "average_star": data.get("average_star", 0.0),
        "business_id": data.get("business_id"),
        "category_ids": data.get("category_ids", []),
        "count_command": data.get("count_command", 0),
        "food_description": data.get("food_description"),
        "food_name": data.get("food_name"),
        "food_photo_url": data.get("food_photo_url"),
        "food_price": data.get("food_price", 0.0),
        "menu_id": data.get("menu_id"),
        "average_price_performance": data.get("average_price_performance", 0.0)
    }


@tool
def get_all_food_categories() -> dict:
    """
    Tüm yemek kategorilerini getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı mevcut kategorileri sormak istediğinde
    - Diğer tool'lar için category_id bulmak gerektiğinde
    """
    docs = db.collection("Food").get()
    categories = []
    for doc in docs:
        data = doc.to_dict()
        categories.append({
            "category_id": data.get("food_id"),
            "category_name": data.get("food_name")
        })
    return {"type": "category_list", "data": categories}

@tool
def get_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategorideki yemekleri sormak istediğinde
    - Örn: 'Döner kategorisindeki yemekler neler?'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    random.shuffle(result)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_foods_by_price_range(min_price: float, max_price: float, k: int = 2) -> dict:  # Değiştir
    """
    Fiyat aralığına göre aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bütçesine göre yemek aradığında
    - Örn: '100-200 TL arası yemekler', '50 TL altı menüler'

    Parametreler:
        - min_price (float): Minimum fiyat
        - max_price (float): Maximum fiyat
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("food_price", ">=", min_price)
        .where("food_price", "<=", max_price)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    random.shuffle(result)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_foods_by_price_range_and_category(category_id: int, min_price: float, max_price: float, k: int = 2) -> dict:
    """
    Verilen kategori ID'si ve fiyat aralığına göre aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride bütçesine göre yemek aradığında
    - Örn: '100-200 TL arası burgerler', '50 TL altı pizzalar'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - min_price (float): Minimum fiyat
        - max_price (float): Maximum fiyat
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        price = data.get("food_price", 0)
        if not (min_price <= price <= max_price):
            continue
        result.append(build_food_item(data))
    random.shuffle(result)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_top_rated_foods(k: int = 2) -> dict:
    """
    En yüksek yıldız(Beğeni) puanına sahip aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en yüksek puanlı/yıldızlı yemekleri sormak istediğinde
    - Örn: 'En yüksek puanlı yemekler', 'En yıldızlı menüler'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .order_by("average_star", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    return {"type": "food_list", "data": result}


@tool
def get_top_rated_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre en yüksek yıldız puanlı aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride en yıldızlı yemekleri sormak istediğinde
    - Örn: 'En iyi yıldızlı patates kızartması', 'En yüksek puanlı dönerler'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    result.sort(key=lambda x: x["average_star"], reverse=True)
    return {"type": "food_list", "data": result[:k]}


@tool
def get_cheapest_foods(k: int = 2) -> dict:
    """
    En ucuz aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en uygun fiyatlı yemekleri sormak istediğinde
    - Örn: 'En ucuz yemekler', 'Bütçeme uygun ne var'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .order_by("food_price")
        .limit(k)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    return {"type": "food_list", "data": result}


@tool
def get_most_expensive_foods(k: int = 2) -> dict:
    """
    En pahalı aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en premium yemekleri sormak istediğinde
    - Örn: 'En pahalı yemekler', 'Premium menüler'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .order_by("food_price", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    return {"type": "food_list", "data": result}

@tool
def get_cheapest_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre en ucuz aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride en ucuz yemekleri sormak istediğinde
    - Örn: 'En ucuz pizzalar', 'En uygun fiyatlı dönerler'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    result.sort(key=lambda x: x["food_price"])
    return {"type": "food_list", "data": result[:k]}


@tool
def get_most_expensive_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre en pahalı aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride en pahalı/premium yemekleri sormak istediğinde
    - Örn: 'En pahalı burgerler', 'Premium pizza menüleri'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    result.sort(key=lambda x: x["food_price"], reverse=True)
    return {"type": "food_list", "data": result[:k]}


@tool
def get_most_commented_foods(k: int = 2) -> dict:
    """
    En çok yorum alan aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en çok yorum alan yemekleri sormak istediğinde
    - Örn: 'En çok yorum alan yemekler', 'En popüler menüler'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .order_by("count_command", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    return {"type": "food_list", "data": result}

@tool
def get_most_commented_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre en çok yorum alan aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride en çok yorum alan yemekleri sormak istediğinde
    - Örn: 'En çok yorum alan burgerler', 'Hakkında en çok konuşulan pizzalar'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    result.sort(key=lambda x: x["count_command"], reverse=True)
    return {"type": "food_list", "data": result[:k]}


@tool
def get_best_price_performance_foods(k: int = 2) -> dict:
    """
    En iyi fiyat/performans oranına sahip aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı uygun fiyatlı ama kaliteli yemek aradığında
    - Örn: 'En iyi fiyat performanslı yemekler', 'Paranın karşılığını veren yemekler'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .order_by("average_price_performance", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    return {"type": "food_list", "data": result}


@tool
def get_best_price_performance_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre en iyi fiyat/performans oranına sahip aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride uygun fiyatlı ama kaliteli yemek aradığında
    - Örn: 'En iyi fiyat performanslı burgerler', 'Paranın karşılığını veren pizzalar'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    result.sort(key=lambda x: x["average_price_performance"], reverse=True)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_random_foods(k: int = 2) -> dict: # Degistir.
    """
    Rastgele aktif yemekler getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı ne yiyeceğine karar veremediğinde
    - Örn: 'Ne yesem bilmiyorum', 'Rastgele bir şeyler öner', 'Sürpriz yap'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .limit(150)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    random.shuffle(result)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_random_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre rastgele aktif yemekler getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride ne yiyeceğine karar veremediğinde
    - Örn: 'Burger kategorisinden bir şeyler öner', 'Pizza çeşitlerinden sürpriz yap'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    random.shuffle(result)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_new_foods(k: int = 2) -> dict:
    """
    En yeni eklenen aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı yeni eklenen yemekleri sormak istediğinde
    - Örn: 'Yeni eklenen yemekler', 'Son eklenen menüler', 'Yenilikler neler'

    Parametreler:
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("active", "==", True)
        .order_by("createdDate", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append(build_food_item(data))
    return {"type": "food_list", "data": result}

@tool
def get_new_foods_by_category(category_id: int, k: int = 2) -> dict:
    """
    Verilen kategori ID'sine göre en yeni eklenen aktif yemekleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir kategoride yeni eklenen yemekleri sormak istediğinde
    - Örn: 'Yeni eklenen burgerler', 'Son eklenen pizza menüleri'

    Parametreler:
        - category_id (int): Food koleksiyonundan alınan category_id
        - k (int): Kaç yemek getirileceği (default: 2)
    """
    docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .limit(50)
        .get()
    )
    result = []
    for doc in docs:
        data = doc.to_dict()
        if not data.get("active", False):
            continue
        result.append(build_food_item(data))
    result.sort(key=lambda x: x["createdDate"] or "", reverse=True)
    return {"type": "food_list", "data": result[:k]}

@tool
def get_foods_by_business_id(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin menüsündeki aktif yemekleri getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmenin menüsünü görmek istediğinde
    - Örn: 'X restoranının menüsü nedir?', 'A ve B restoranında ne var?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi (tek işletme için de liste kullan)
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .limit(50)
            .get()
        )
        items = [build_food_item(doc.to_dict()) for doc in docs]
        random.shuffle(items)
        result.extend(items[:k])
    return {"type": "food_list", "data": result}

@tool
def get_top_rated_foods_by_business(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin en yüksek puanlı yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede en iyi yemeği sormak istediğinde
    - Örn: 'X restoranının en beğenilen yemeği?', 'A ve B'nin en iyi yemekleri?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .order_by("average_star", direction=firestore.Query.DESCENDING)
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}

@tool
def get_cheapest_foods_by_business(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin en ucuz yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede bütçeye uygun yemek aradığında
    - Örn: 'X restoranının en ucuz yemeği?', 'A ve B'nin en ucuz menüleri?'
    - KARŞİLAŞTIRMA: 'Aspava ile Köfteci Yusuf'un en ucuz menülerini karşılaştır'
      → business_ids=["aspava_id","kofteci_id"] ver, sonra compare_foods ile karşılaştır
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .order_by("food_price")
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}

@tool
def get_most_expensive_foods_by_business(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin en pahalı yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede premium yemek aradığında
    - Örn: 'X restoranının en pahalı yemeği?', 'A ve B'nin en pahalı menüleri?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .order_by("food_price", direction=firestore.Query.DESCENDING)
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}

@tool
def get_most_commented_foods_by_business(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin en çok yorum alan yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede en popüler yemeği sormak istediğinde
    - Örn: 'X restoranının en çok sipariş edileni?', 'A ve B'de ne çok sipariş veriliyor?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .order_by("count_command", direction=firestore.Query.DESCENDING)
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}

@tool
def get_best_price_performance_foods_by_business(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin en iyi fiyat/performans oranına sahip yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede paranın karşılığını veren yemek aradığında
    - Örn: 'X restoranında en iyi fiyat performanslı yemek?', 'A ve B'de hangisi daha iyi F/P?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .order_by("average_price_performance", direction=firestore.Query.DESCENDING)
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}

@tool
def get_new_foods_by_business(business_ids: list[str], k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin en yeni eklenen yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede yeni eklenen yemekleri sormak istediğinde
    - Örn: 'X restoranında yeni ne eklendi?', 'A ve B'de yenilik var mı?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .order_by("createdDate", direction=firestore.Query.DESCENDING)
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}

@tool
def get_foods_by_price_range_and_business(business_ids: list[str], min_price: float, max_price: float, k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin fiyat aralığına göre yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı bir veya birden fazla işletmede bütçesine göre yemek aradığında
    - Örn: 'X restoranında 100-200 TL arası yemekler?', 'A ve B'de 50 TL altı ne var?'
    - Birden fazla işletme için liste ver: ["id1", "id2"]

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - min_price (float): Minimum fiyat
        - max_price (float): Maximum fiyat
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("active", "==", True)
            .limit(50)
            .get()
        )
        items = []
        for doc in docs:
            data = doc.to_dict()
            price = data.get("food_price", 0)
            if not (min_price <= price <= max_price):
                continue
            items.append(build_food_item(data))
        random.shuffle(items)
        result.extend(items[:k])
    return {"type": "food_list", "data": result}


# ************************** BUSINESS TOOL ****************************************
def build_business_item(data: dict) -> dict:
    return {
        "business_id": data.get("business_id"),
        "business_name": data.get("business_name"),
        "business_name_lower": data.get("business_name_lower"),
        "profile_photo": data.get("profile_photo"),
        "description": data.get("description"),
        "city": data.get("city"),
        "email": data.get("email"),
        "average_star": data.get("average_star", 0.0),
        "count_comments": data.get("count_comments", 0),
        "count_star": data.get("count_star", 0),
        "total_star": data.get("total_star", 0.0),
    }

@tool
def get_all_cities() -> dict:
    """
    Tüm şehirleri ve plaka kodlarını getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı şehir bazlı herhangi bir şey istemeden ÖNCE plaka kodunu öğrenmek için
    - Örn: Kullanıcı 'Ankara'daki restoranlar' dediğinde önce bu tool'u çağır,
      Ankara'nın plaka kodunu bul (06), sonra şehre göre işletme tool'unu çağır.
    """
    docs = db.collection("Cities").get()
    cities = []
    for doc in docs:
        data = doc.to_dict()
        cities.append({
            "plate": data.get("plate"),
            "city_name": data.get("city_name")
        })
    return {"type": "city_list", "data": cities}

@tool
def get_all_businesses(k: int = 3) -> dict:
    """
    Tüm işletmeleri rastgele sırayla getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı mevcut işletmeleri sormak istediğinde
    - Örn: 'Hangi restoranlar var?', 'İşletmeleri listele', 'Restoranları göster'

    Parametreler:
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = db.collection("Business").get()  # hepsini çek
    result = [build_business_item(doc.to_dict()) for doc in docs]
    random.shuffle(result)
    return {"type": "business_list", "data": result[:k]}


@tool
def get_businesses_by_city(city: str, k: int = 3) -> dict:
    """
    Verilen şehir plaka koduna göre rastgele işletmeler getirir.
    ÖNEMLİ: city parametresi için önce get_all_cities tool'unu çağırarak doğru plaka kodunu bul.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirdeki işletmeleri sormak istediğinde
    - Örn: 'Ankara'daki restoranlar', 'İstanbul'da ne var'

    Parametreler:
        - city (str): Şehir plaka kodu — get_all_cities'den alınır
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = db.collection("Business").where("city", "==", city).get()  # şehirdeki hepsini çek
    result = [build_business_item(doc.to_dict()) for doc in docs]
    random.shuffle(result)
    return {"type": "business_list", "data": result[:k]}


@tool
def get_top_rated_businesses(k: int = 1) -> dict:
    """
    En yüksek ortalama yıldız puanına sahip işletmeleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en kaliteli/iyi işletmeleri sormak istediğinde
    - Örn: 'En iyi restoranlar', 'En yüksek puanlı işletmeler', 'Nereye gitsem'

    Parametreler:
        - k (int): Kaç işletme getirileceği (default: 1)
    """
    docs = (
        db.collection("Business")
        .order_by("average_star", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}


@tool
def get_top_rated_businesses_by_city(city: str, k: int = 3) -> dict:
    """
    Verilen şehirdeki en yüksek ortalama yıldız puanına sahip işletmeleri getirir.
    ÖNEMLİ: city parametresi için önce get_all_cities tool'unu çağırarak doğru plaka kodunu bul.


    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde en iyi işletmeleri sormak istediğinde
    - Örn: 'Ankara'nın en iyi restoranları', 'İstanbul'da en yüksek puanlı yerler'

    Parametreler:
        - city (str): Şehir plaka kodu — get_all_cities'den alınır
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .where("city", "==", city)
        .order_by("average_star", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}

@tool
def get_most_commented_businesses(k: int = 3) -> dict:
    """
    En çok yorum alan işletmeleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en popüler işletmeleri sormak istediğinde
    - Örn: 'En çok yorum alan restoranlar', 'En popüler işletmeler'

    Parametreler:
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .order_by("count_comments", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}


@tool
def get_most_commented_businesses_by_city(city: str, k: int = 3) -> dict:
    """
    Verilen şehirdeki en çok yorum alan işletmeleri getirir.
    ÖNEMLİ: city parametresi için önce get_all_cities tool'unu çağırarak doğru plaka kodunu bul.
    NOT: Bu sorgu için Firestore'da (city ASC, count_comments DESC) composite index gereklidir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde popüler işletmeleri sormak istediğinde
    - Örn: 'Ankara'da en çok yorum alan restoranlar', 'İstanbul'un popüler yerleri'

    Parametreler:
        - city (str): Şehir plaka kodu — get_all_cities'den alınır
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .where("city", "==", city)
        .order_by("count_comments", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}

@tool
def get_most_starred_businesses(k: int = 3) -> dict:
    """
    En çok yıldız oyu alan işletmeleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı en fazla oylanan işletmeleri sormak istediğinde
    - Örn: 'En çok oylanan restoranlar', 'En fazla değerlendirilen işletmeler'

    Parametreler:
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .order_by("count_star", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}

@tool
def get_most_starred_businesses_by_city(city: str, k: int = 3) -> dict:
    """
    Verilen şehirdeki en çok yıldız oyu alan işletmeleri getirir.
    ÖNEMLİ: city parametresi için önce get_all_cities tool'unu çağırarak doğru plaka kodunu bul.
    NOT: Bu sorgu için Firestore'da (city ASC, count_star DESC) composite index gereklidir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde en fazla oylanan işletmeleri sormak istediğinde
    - Örn: 'Ankara'da en fazla oylanan restoranlar', 'İzmir'de en çok değerlendirilen yerler'

    Parametreler:
        - city (str): Şehir plaka kodu — get_all_cities'den alınır
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .where("city", "==", city)
        .order_by("count_star", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}


@tool
def get_new_businesses(k: int = 3) -> dict:
    """
    En yeni eklenen işletmeleri getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı yeni açılan işletmeleri sormak istediğinde
    - Örn: 'Yeni açılan restoranlar', 'Son eklenen işletmeler'

    Parametreler:
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .order_by("created_date", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}

@tool
def get_new_businesses_by_city(city: str, k: int = 3) -> dict:
    """
    Verilen şehirdeki en yeni eklenen işletmeleri getirir.
    ÖNEMLİ: city parametresi için önce get_all_cities tool'unu çağırarak doğru plaka kodunu bul.
    NOT: Bu sorgu için Firestore'da (city ASC, created_date DESC) composite index gereklidir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde yeni açılan işletmeleri sormak istediğinde
    - Örn: 'Ankara'da yeni açılan restoranlar', 'İstanbul'daki yeni yerler'

    Parametreler:
        - city (str): Şehir plaka kodu — get_all_cities'den alınır
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = (
        db.collection("Business")
        .where("city", "==", city)
        .order_by("created_date", direction=firestore.Query.DESCENDING)
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}


@tool
def get_random_businesses(k: int = 3) -> dict:
    """
    Rastgele işletmeler getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı nereye gideceğine karar veremediğinde
    - Örn: 'Rastgele bir restoran öner', 'Nereye gitsem bilmiyorum', 'Sürpriz yap'

    Parametreler:
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = db.collection("Business").get()
    result = [build_business_item(doc.to_dict()) for doc in docs]
    random.shuffle(result)
    return {"type": "business_list", "data": result[:k]}

@tool
def get_random_businesses_by_city(city: str, k: int = 3) -> dict:
    """
    Verilen şehirden rastgele işletmeler getirir.
    ÖNEMLİ: city parametresi için önce get_all_cities tool'unu çağırarak doğru plaka kodunu bul.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde rastgele yer denemek istediğinde
    - Örn: 'Ankara'da rastgele bir yer öner', 'İstanbul'da nereye gitsem'

    Parametreler:
        - city (str): Şehir plaka kodu — get_all_cities'den alınır
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    docs = db.collection("Business").where("city", "==", city).get()
    result = [build_business_item(doc.to_dict()) for doc in docs]
    random.shuffle(result)
    return {"type": "business_list", "data": result[:k]}

@tool
def search_business_by_name(name: str, k: int = 3) -> dict:
    """
    İşletme adına göre prefix arama yapar.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir işletmeyi ismiyle aradığında
    - Örn: 'Aspava restoranını bul', 'X isimli işletme var mı'

    Parametreler:
        - name (str): Aranacak işletme adı (büyük/küçük harf fark etmez)
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    name_lower = name.lower().strip()
    docs = (
        db.collection("Business")
        .where("business_name_lower", ">=", name_lower)
        .where("business_name_lower", "<=", name_lower + "\uf8ff")
        .limit(k)
        .get()
    )
    return {"type": "business_list", "data": [build_business_item(doc.to_dict()) for doc in docs]}

@tool
def get_business_by_id(business_id: str) -> dict:
    """
    Belirli bir işletmenin detay bilgilerini getirir.
    ÖNEMLİ: business_id için önce get_business_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Belirli bir işletmenin bilgilerini göstermek gerektiğinde
    - Örn: 'X restoranı hakkında bilgi ver'

    Parametreler:
        - business_id (str): get_business_id_by_name'den alınan ID
    """
    docs = (
        db.collection("Business")
        .where("business_id", "==", business_id)
        .limit(1)
        .get()
    )
    result = []
    for doc in docs:
        result.append(build_business_item(doc.to_dict()))
    return {"type": "business_list", "data": result}

@tool
def get_businesses_by_city_and_category(city: str, category_id: int, k: int = 3) -> dict:
    """
    Belirli bir şehirde belirli kategoride yemeği olan işletmeleri getirir.
    ÖNEMLİ: city için get_city_plate_by_name, category_id için get_category_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde belirli yemek kategorisi aradığında
    - Örn: 'Ankara'da pizza yerleri', 'İstanbul'da döner restoranları'

    Parametreler:
        - city (str): Şehir plaka kodu
        - category_id (int): Yemek kategorisi ID'si
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    menu_docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .where("active", "==", True)
        .limit(100)
        .get()
    )
    business_ids = list({
        doc.to_dict().get("business_id")
        for doc in menu_docs
        if doc.to_dict().get("business_id")
    })

    result = []
    for bid in business_ids:
        sub = (
            db.collection("Business")
            .where("business_id", "==", bid)
            .where("city", "==", city)
            .limit(1)
            .get()
        )
        for doc in sub:
            result.append(build_business_item(doc.to_dict()))
        if len(result) >= k:
            break

    random.shuffle(result)
    return {"type": "business_list", "data": result[:k]}

@tool
def get_top_rated_businesses_by_city_and_category(city: str, category_id: int, k: int = 3) -> dict:
    """
    Belirli bir şehirde belirli kategoride en yüksek puanlı işletmeleri getirir.
    ÖNEMLİ: city için get_city_plate_by_name, category_id için get_category_id_by_name tool'unu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir şehirde belirli kategoride en iyi işletmeleri sormak istediğinde
    - Örn: 'Ankara'nın en iyi pizza restoranları', 'İstanbul'un en iyi döner yerleri'

    Parametreler:
        - city (str): Şehir plaka kodu
        - category_id (int): Yemek kategorisi ID'si
        - k (int): Kaç işletme getirileceği (default: 3)
    """
    menu_docs = (
        db.collection("Business_Menu")
        .where("category_ids", "array_contains", category_id)
        .where("active", "==", True)
        .limit(100)
        .get()
    )
    business_ids = list({
        doc.to_dict().get("business_id")
        for doc in menu_docs
        if doc.to_dict().get("business_id")
    })

    result = []
    for bid in business_ids:
        sub = (
            db.collection("Business")
            .where("business_id", "==", bid)
            .where("city", "==", city)
            .limit(1)
            .get()
        )
        for doc in sub:
            result.append(build_business_item(doc.to_dict()))

    result.sort(key=lambda x: x["average_star"], reverse=True)
    return {"type": "business_list", "data": result[:k]}


# ******************************* UTİL TOOLS *************************
@tool
def get_business_id_by_name(names: list[str]) -> dict:
    """
    Bir veya birden fazla işletme adından business_id getirir.
    Diğer tool'lara business_id parametresi gerektiğinde önce bunu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı işletme adıyla bir şey sorduğunda, önce bu tool ile business_id bul
    - Örn: 'Aspava restoranının menüsü nedir?' → önce bu tool → sonra get_foods_by_business_id
    - Örn: 'Aspava ile Köfteci Yusuf'u karşılaştır' → names=["Aspava","Köfteci Yusuf"] → tek çağrıda ikisinin de ID'sini al
    - PARALEL KULLANIM: Birden fazla işletmeyi tek çağrıda sorgula, ayrı ayrı çağırma!

    Parametreler:
        - names (list[str]): İşletme adları listesi (tek işletme için de liste kullan: ["Aspava"])
    """
    result = []
    for name in names:
        name_lower = name.lower().strip()
        docs = (
            db.collection("Business")
            .where("business_name_lower", ">=", name_lower)
            .where("business_name_lower", "<=", name_lower + "\uf8ff")
            .limit(3)
            .get()
        )
        for doc in docs:
            item = build_business_item(doc.to_dict())
            if item not in result:  # duplicate önle
                result.append(item)
    return {"type": "business_id_list", "data": result}


@tool
def get_category_id_by_name(name: str) -> dict:
    """
    Kategori adından category_id getirir. Diğer tool'lara category_id parametresi gerektiğinde önce bunu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı kategori adıyla bir şey sorduğunda, önce bu tool ile category_id bul
    - Örn: 'En iyi pizzalar?' → önce bu tool → sonra get_top_rated_foods_by_category
    - Örn: 'Döner kategorisinde ucuz yemek?' → önce bu tool → sonra get_cheapest_foods_by_category

    Parametreler:
        - name (str): Kategori adı (büyük/küçük harf fark etmez)
    """
    name_lower = name.lower().strip()
    docs = db.collection("Food").get()
    result = []
    for doc in docs:
        data = doc.to_dict()
        if name_lower in data.get("food_name", "").lower():
            result.append({
                "category_id": data.get("food_id"),
                "category_name": data.get("food_name")
            })
    return {"type": "category_id_list", "data": result}


@tool
def get_city_plate_by_name(city_name: str) -> dict:
    """
    Şehir adından plaka kodunu getirir. Diğer tool'lara city parametresi gerektiğinde önce bunu çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı şehir adıyla bir şey sorduğunda, önce bu tool ile plaka kodunu bul
    - Örn: 'Ankara'daki restoranlar?' → önce bu tool → sonra get_businesses_by_city

    Parametreler:
        - city_name (str): Şehir adı (büyük/küçük harf fark etmez)
    """
    name_lower = city_name.lower().strip()
    docs = db.collection("Cities").get()
    result = []
    for doc in docs:
        data = doc.to_dict()
        if name_lower in data.get("city_name", "").lower():
            result.append({
                "plate": data.get("plate"),
                "city_name": data.get("city_name")
            })
    return {"type": "city_plate_list", "data": result}


# ****************************** COMPARE TOOLS ***************************

@tool
def compare_businesses(business_ids: list[str]) -> dict:
    """
    Birden fazla işletmeyi karşılaştırmak için detaylı bilgilerini getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı 2 veya daha fazla işletmeyi kıyaslamak / karşılaştırmak istediğinde
    - Örn: 'Aspava ile Memo'yu karşılaştır', 'Bu 3 restoranın farkı ne', 'Hangisi daha iyi'

    ÖNEMLİ:
    - business_ids parametresi için önce get_business_id_by_name tool'unu çağır.
    - Listede en az 2 ID olmalıdır.

    Parametreler:
        - business_ids (list[str]): Karşılaştırılacak işletmelerin ID listesi (min 2, max sınır yok)
    """
    result = []
    for bid in business_ids:
        docs = (
            db.collection("Business")
            .where("business_id", "==", bid)
            .limit(1)
            .get()
        )
        for doc in docs:
            result.append(build_business_item(doc.to_dict()))

    return {"type": "comparison_business", "data": result}


@tool
def compare_foods(menu_ids: list[str]) -> dict:
    """
    Birden fazla yemeği karşılaştırmak için detaylı bilgilerini getirir.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı 2 veya daha fazla yemeği kıyaslamak / karşılaştırmak istediğinde
    - Örn: 'Bu iki burgeri karşılaştır', 'Hangi pizza daha iyi', 'Şu yemekleri kıyasla'

    ÖNEMLİ:
    - menu_ids parametresi için önce ilgili yemek listesi tool'larından menu_id'leri al.
    - Listede en az 2 ID olmalıdır.

    Parametreler:
        - menu_ids (list[str]): Karşılaştırılacak yemeklerin menu_id listesi (min 2, max sınır yok)
    """
    result = []
    for mid in menu_ids:
        docs = (
            db.collection("Business_Menu")
            .where("menu_id", "==", mid)
            .limit(1)
            .get()
        )
        for doc in docs:
            result.append(build_food_item(doc.to_dict()))

    return {"type": "comparison_food", "data": result}


@tool
def get_foods_by_business_and_category(business_ids: list[str], category_id: int, k: int = 3) -> dict:
    """
    Bir veya birden fazla işletmenin belirli kategorideki aktif yemeklerini getirir.
    ÖNEMLİ: business_ids için önce get_business_id_by_name, category_id için get_category_id_by_name çağır.

    Bu toolu şu durumlarda kullan:
    - Kullanıcı belirli bir işletmede belirli kategoriden yemek aradığında
    - Örn: 'Aspava'nın pizzaları', 'X ve Y restoranının burgerleri'

    Parametreler:
        - business_ids (list[str]): get_business_id_by_name'den alınan ID listesi
        - category_id (int): get_category_id_by_name'den alınan kategori ID'si
        - k (int): Her işletmeden kaç yemek getirileceği (default: 3)
    """
    result = []
    for business_id in business_ids:
        docs = (
            db.collection("Business_Menu")
            .where("business_id", "==", business_id)
            .where("category_ids", "array_contains", category_id)
            .where("active", "==", True)
            .limit(k)
            .get()
        )
        result.extend([build_food_item(doc.to_dict()) for doc in docs])
    return {"type": "food_list", "data": result}


tools_list = [
    # ── UTIL ──────────────────────────────
    get_business_id_by_name,
    get_category_id_by_name,
    get_city_plate_by_name,

    # ── FOOD ──────────────────────────────
    get_all_food_categories,
    get_foods_by_category,
    get_foods_by_price_range,
    get_foods_by_price_range_and_category,
    get_foods_by_business_id,
    get_foods_by_price_range_and_business,
    get_top_rated_foods,
    get_top_rated_foods_by_category,
    get_top_rated_foods_by_business,
    get_cheapest_foods,
    get_cheapest_foods_by_category,
    get_cheapest_foods_by_business,
    get_most_expensive_foods,
    get_most_expensive_foods_by_category,
    get_most_expensive_foods_by_business,
    get_most_commented_foods,
    get_most_commented_foods_by_category,
    get_most_commented_foods_by_business,
    get_best_price_performance_foods,
    get_best_price_performance_foods_by_category,
    get_best_price_performance_foods_by_business,
    get_random_foods,
    get_random_foods_by_category,
    get_new_foods,
    get_new_foods_by_category,
    get_new_foods_by_business,
    get_foods_by_business_and_category,

    # ── BUSINESS ──────────────────────────
    get_business_by_id,
    get_all_businesses,
    get_all_cities,
    get_businesses_by_city,
    get_businesses_by_city_and_category,
    get_top_rated_businesses,
    get_top_rated_businesses_by_city,
    get_top_rated_businesses_by_city_and_category,
    get_most_commented_businesses,
    get_most_commented_businesses_by_city,
    get_most_starred_businesses,
    get_most_starred_businesses_by_city,
    get_new_businesses,
    get_new_businesses_by_city,
    get_random_businesses,
    get_random_businesses_by_city,
    search_business_by_name,
    compare_businesses,
    compare_foods
]
tools_by_name = {tool.name: tool for tool in tools_list}