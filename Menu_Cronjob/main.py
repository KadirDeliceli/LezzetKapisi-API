from google.cloud.firestore_v1 import Increment

from firebase_connect import db
import requests
from fastapi import HTTPException
import warnings
warnings.filterwarnings("ignore")

def menu_classify_comments():
    try:
        docs=db.collection("Menu_comments").where("classified","==",False).stream()

        for doc in docs:
            data=doc.to_dict()
            comment_id=data["comment_id"]
            comment=data["comment"]
            menu_id=data["menu_id"]

            response=requests.post(url="http://10.188.206.102:5758/nlp/classify_comment",
                          json={"text":comment})

            if response.ok:
                result = response.json()
                labels = result["labels"]

                # Firestore güncelle
                db.collection("Menu_comments").document(comment_id).update({
                    "classified": True,
                    "labels": labels
                })


                menu_ref=db.collection("Business_Menu").document(menu_id)
                menu_doc=menu_ref.get()

                menu_data=menu_doc.to_dict()
                menu_label=menu_data["menu_statistic"]

                flag = True

                for label in labels:
                    if flag == True and label < 6:
                        flag = False
                        menu_label[0] = menu_label[0] + 1
                    elif label == 6:
                        menu_label[1] = menu_label[1] + 1
                    else:  # Belirsiz durumu
                        menu_label[2] = menu_label[2] + 1

                menu_ref.update({
                    "menu_statistic":menu_label
                })

            else:
                print(f"NLP servisi hatası: {response.text}")
    except Exception as e:
        raise HTTPException(status_code=500,detail=f"Firestore hatası: {str(e)}")

def menu_calculate_avg_star():
    try:
        business_docs = db.collection("Business_Menu").get()

        for business_doc in business_docs:
            data = business_doc.to_dict()
            menu_id = data["menu_id"]
            menu_count_star = data.get("count_star", 0)
            menu_total_star = data.get("total_star", 0.0)

            #print(f"{business_id} - Total Star -{business_total_star} - {business_count}")

            # Business_stars'tan calculate=False olanları say
            query = db.collection("Menu_stars") \
                .where("menu_id", "==", menu_id) \
                .where("calculate", "==", False)

            result = query.count().get()
            uncalculated_count = result[0][0].value  # kaç tane hesaplanmamış yıldız var

            if uncalculated_count == 0:
                #print("erdem")
                continue

            # Hesaplanmamış yıldızların toplamını al
            uncalculated_docs = query.get()

            batch = db.batch()
            add_star = 0.0


            count_star_for_business=0
            for star_doc in uncalculated_docs:
                star_data = star_doc.to_dict()
                add_star += star_data["star_value"]

                # calculate=True yap
                star_ref = db.collection("Menu_stars").document(star_data["star_id"])
                batch.update(star_ref, {"calculate": True})
                count_star_for_business+=1

            # Yeni avg hesapla
            new_count = menu_count_star + count_star_for_business
            new_total = menu_total_star + add_star
            new_avg = new_total / new_count if new_count > 0 else 0.0

            business_ref = db.collection("Business_Menu").document(menu_id)
            batch.update(business_ref, {
                "count_star": Increment(uncalculated_count),
                "total_star": Increment(add_star),
                "average_star": new_avg
            })

            batch.commit()

        return {"status": True}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")

def menu_calculate_avg_price_performance():
    try:
        business_menu_docs = db.collection("Business_Menu").get()

        for business_menu_doc in business_menu_docs:
            data = business_menu_doc.to_dict()
            menu_id = data["menu_id"]
            menu_count_price_performance = data.get("count_price_performance", 0)
            menu_total_price_performance = data.get("total_price_performance", 0.0)

            #print(f"{business_id} - Total Star -{business_total_star} - {business_count}")

            # Business_stars'tan calculate=False olanları say
            query = db.collection("Menu_price_performance") \
                .where("menu_id", "==", menu_id) \
                .where("calculate", "==", False)

            result = query.count().get()
            uncalculated_count = result[0][0].value  # kaç tane hesaplanmamış yıldız var

            if uncalculated_count == 0:
                #print("erdem")
                continue

            # Hesaplanmamış yıldızların toplamını al
            uncalculated_docs = query.get()

            batch = db.batch()
            add_price_performance = 0.0


            count_price_performance_for_menu=0
            for price_performance_doc in uncalculated_docs:
                price_performance_data = price_performance_doc.to_dict()
                add_price_performance += price_performance_data["price_performance_value"]

                # calculate=True yap
                price_performance_ref = db.collection("Menu_price_performance").document(price_performance_data["price_performance_id"])
                batch.update(price_performance_ref, {"calculate": True})
                count_price_performance_for_menu+=1

            # Yeni avg hesapla
            new_count = menu_count_price_performance + count_price_performance_for_menu
            new_total = menu_total_price_performance + add_price_performance
            new_avg = new_total / new_count if new_count > 0 else 0.0

            business_ref = db.collection("Business_Menu").document(menu_id)
            batch.update(business_ref, {
                "count_price_performance": Increment(uncalculated_count),
                "total_price_performance": Increment(add_price_performance),
                "average_price_performance": new_avg
            })

            batch.commit()

        return {"status": True}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")






menu_calculate_avg_price_performance()
menu_calculate_avg_star()
menu_classify_comments()