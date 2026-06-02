import torch
from transformers import BertTokenizer
from BertMultiLabel import BertMultiLabel
from preprocess import clean_text
from Labels import LABELS



model = BertMultiLabel(n_labels=len(LABELS))
state_dict = torch.load('best_model.pt', map_location="cpu")
model.load_state_dict(state_dict)


tokenizer = BertTokenizer.from_pretrained("dbmdz/bert-base-turkish-cased")


def predict(text):
    text = clean_text(text)

    inputs = tokenizer(
        text,
        padding="max_length",
        truncation=True,
        max_length=128,
        return_tensors="pt"
    )

    inputs = {k: v for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model(
            input_ids=inputs["input_ids"],
            attention_mask=inputs["attention_mask"]
        )

    return outputs.numpy().tolist()[0]