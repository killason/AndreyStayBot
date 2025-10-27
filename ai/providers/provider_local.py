from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import torch.nn.functional as F

class LocalSentiment:
    def __init__(self, model_id: str = "cointegrated/rubert-tiny2-russian-sentiment"):
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_id)
        self.labels = ["negative", "neutral", "positive"]

    @torch.inference_mode()
    def analyze(self, text: str) -> dict:
        t = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
        logits = self.model(**t).logits
        probs = F.softmax(logits, dim=-1)[0]
        idx = int(torch.argmax(probs))
        return {
            "label": self.labels[idx],
            "score": float(probs[idx]),
            "model": self.model.config._name_or_path
        }
