import torch
import torch.nn as nn
from transformers import BertModel

class BertMultiLabel(nn.Module):  #Modelin temel yapısı
    def __init__(self, n_labels=8):
        super().__init__()
        self.bert = BertModel.from_pretrained("dbmdz/bert-base-turkish-cased")

        for param in self.bert.parameters():
            param.requires_grad = False

        for param in self.bert.encoder.layer[-2:].parameters():
            param.requires_grad = True

        self.dropout = nn.Dropout(0.3)
        self.fc = nn.Linear(self.bert.config.hidden_size, n_labels)

    def forward(self, input_ids, attention_mask):
        out = self.bert(input_ids=input_ids, attention_mask=attention_mask)
        pooled = out.pooler_output
        x = self.dropout(pooled)
        return torch.sigmoid(self.fc(x))