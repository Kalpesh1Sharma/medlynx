"""The only network operation here is an explicit download of pinned model files."""

from hashlib import sha256
from pathlib import Path

import httpx

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_DIR = Path(".medlynx/models") / REVISION
FILES = {
    "config.json": "953f9c0d463486b10a6871cc2fd59f223b2c70184f49815e7efbcab5d8908b41",
    "config_sentence_transformers.json": "061ca9d39661d6c6d6de5ba27f79a1cd5770ea247f8d46412a68a498dc5ac9f3",
    "model.safetensors": "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db",
    "modules.json": "84e40c8e006c9b1d6c122e02cba9b02458120b5fb0c87b746c41e0207cf642cf",
    "sentence_bert_config.json": "fc1993fde0a95c24ec6c022539d41cf6e2f7c9721e5415d6fb6897472a9cd4b7",
    "special_tokens_map.json": "303df45a03609e4ead04bc3dc1536d0ab19b5358db685b6f3da123d05ec200e3",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "tokenizer_config.json": "acb92769e8195aabd29b7b2137a9e6d6e25c476a4f15aa4355c233426c61576b",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
    "1_Pooling/config.json": "4be450dde3b0273bb9787637cfbd28fe04a7ba6ab9d36ac48e92b11e350ffc23",
}


def prepare_model(download: bool = False) -> None:
    for name, digest in FILES.items():
        path = MODEL_DIR / name
        if path.is_file() and sha256(path.read_bytes()).hexdigest() == digest:
            continue
        if not download:
            raise ValueError("Missing or changed model file. Run medlynx model first.")
        response = httpx.get(
            f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}",
            follow_redirects=True,
            timeout=120,
        )
        response.raise_for_status()
        if sha256(response.content).hexdigest() != digest:
            raise ValueError("Model download failed integrity check")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)


class Encoder:
    def __init__(self):
        prepare_model()
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(
            str(MODEL_DIR.resolve()), local_files_only=True, trust_remote_code=False, device="cpu"
        )
        self.dimension = self.model.get_embedding_dimension()
        self.limit = self.model.max_seq_length

    def lengths(self, texts: list[str]) -> list[int]:
        tokens = self.model.tokenizer(
            texts, add_special_tokens=True, truncation=False, padding=False, verbose=False
        )
        lengths = [len(ids) for ids in tokens["input_ids"]]
        if max(lengths) > self.limit:
            raise ValueError(f"Input exceeds {self.limit} tokens. Refusing to truncate.")
        return lengths

    def encode(self, texts: list[str]):
        self.lengths(texts)
        vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        if vectors.shape != (len(texts), self.dimension):
            raise ValueError("Unexpected embedding shape")
        return vectors
