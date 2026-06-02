from google.cloud.firestore_v1 import Increment

from firebase_connect import db
import requests
from fastapi import HTTPException
import warnings
warnings.filterwarnings("ignore")

def classify_comments():
    try:
        docs=db.collection("Business_comments").where("classified","==",False).stream()

        for doc in docs:
            data=doc.to_dict()
            comment_id=data["comment_id"]
            comment=data["comment"]
            business_id = data["business_id"]

            response=requests.post(url="http://10.113.158.102:5758/nlp/classify_comment",
                          json={"text":comment})

            if response.ok:
                result = response.json()
                labels = result["labels"]


                # Firestore güncelle
                db.collection("Business_comments").document(comment_id).update({
                    "classified": True,
                    "labels": labels
                })

                bus_ref = db.collection("Business").document(business_id)
                bus_doc = bus_ref.get()

                bus_data = bus_doc.to_dict()
                bus_label = bus_data.get("labels", [0] * 8)



                for label in labels:
                    if label == 0:
                        bus_label[0] = bus_label[0] + 1
                    elif label == 1:
                        bus_label[1] = bus_label[1] + 1
                    elif label == 2:
                        bus_label[2] = bus_label[2] + 1
                    elif label == 3:
                        bus_label[3] = bus_label[3] + 1
                    elif label == 4:
                        bus_label[4] = bus_label[4] + 1
                    elif label == 5:
                        bus_label[5] = bus_label[5] + 1
                    elif label == 6:
                        bus_label[6] = bus_label[6] + 1
                    else:  # Belirsiz durumu
                        bus_label[7] = bus_label[7] + 1

                bus_ref.update({
                    "labels": bus_label
                })

            else:
                print(f"NLP servisi hatası: {response.text}")
    except Exception as e:
        raise HTTPException(status_code=500,detail=f"Firestore hatası: {str(e)}")


def calculate_avg_star():
    try:
        business_docs = db.collection("Business").get()

        for business_doc in business_docs:
            data = business_doc.to_dict()
            business_id = data["business_id"]
            business_count = data.get("count_star", 0)
            business_total_star = data.get("total_star", 0.0)

            #print(f"{business_id} - Total Star -{business_total_star} - {business_count}")

            # Business_stars'tan calculate=False olanları say
            query = db.collection("Business_stars") \
                .where("business_id", "==", business_id) \
                .where("calculate", "==", False)

            result = query.count().get()
            uncalculated_count = result[0][0].value  # kaç tane hesaplanmamış yıldız var

            if uncalculated_count == 0:
                print("erdem")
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
                star_ref = db.collection("Business_stars").document(star_data["star_id"])
                batch.update(star_ref, {"calculate": True})
                count_star_for_business+=1

            # Yeni avg hesapla
            new_count = business_count + count_star_for_business
            new_total = business_total_star + add_star
            new_avg = new_total / new_count if new_count > 0 else 0.0

            business_ref = db.collection("Business").document(business_id)
            batch.update(business_ref, {
                "count_star": Increment(uncalculated_count),
                "total_star": Increment(add_star),
                "average_star": new_avg
            })

            batch.commit()

        return {"status": True}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")



classify_comments()
calculate_avg_star()