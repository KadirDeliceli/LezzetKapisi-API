from connect_firebase import db
import json

def serialize(obj):
    if hasattr(obj, "isoformat"):  # datetime türleri
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [serialize(i) for i in obj]
    return obj

def export_firebase_schema(sample_count: int = 2):
    schema = {}
    collections = db.collections()

    for col in collections:
        col_name = col.id
        docs = col.limit(sample_count).get()
        samples = [serialize(doc.to_dict()) for doc in docs]
        schema[col_name] = samples

    print(json.dumps(schema, ensure_ascii=False, indent=2))

export_firebase_schema()