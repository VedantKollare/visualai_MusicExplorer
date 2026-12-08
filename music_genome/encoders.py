"""Small model adapters; corpus and query encoding share these methods."""
import numpy as np
from collections import defaultdict

from .audio import audio_windows, load_audio
from .settings import MODELS, REVISIONS
from .similarity import normalise


class AudioEncoder:
    def __init__(self, name, device="cpu", window_batch_size=1):
        if name not in MODELS:
            raise ValueError(f"Unknown model: {name}")
        import torch
        from transformers import (
            AutoModel,
            ClapModel,
            ClapProcessor,
            Wav2Vec2FeatureExtractor,
        )

        self.name, self.device, self.torch = name, device, torch
        if not 1 <= window_batch_size <= 8:
            raise ValueError("Use 1–8 windows per inference batch.")
        self.window_batch_size = window_batch_size
        # Load only the requested model. MERT uses its published custom architecture.
        if name == "CLAP":
            self.processor = ClapProcessor.from_pretrained(MODELS[name], revision=REVISIONS[name])
            self.model = ClapModel.from_pretrained(MODELS[name], revision=REVISIONS[name]).to(device).eval()
        else:
            self.processor = Wav2Vec2FeatureExtractor.from_pretrained(MODELS[name], revision=REVISIONS[name])
            self.model = AutoModel.from_pretrained(MODELS[name], revision=REVISIONS[name],
                                                  trust_remote_code=True).to(device).eval()
        self.rate = self.processor.feature_extractor.sampling_rate if name == "CLAP" else self.processor.sampling_rate

    @property
    def config(self):
        return {"model": self.name, "checkpoint": MODELS[self.name],
                "revision": self.model.config._commit_hash,
                "sample_rate": self.rate, "window_seconds": 10,
                "pooling": "duration-weighted window mean; MERT last-layer frame mean",
                "normalisation": "L2", "version": 1}

    def encode_audio(self, path):
        """Pool deterministic ten-second windows from the canonical excerpt."""
        audio, rate = load_audio(path, self.rate)
        windows = audio_windows(audio, rate)
        vectors, weights = [None] * len(windows), [len(window) for window in windows]
        groups = defaultdict(list)
        for index, window in enumerate(windows):
            groups[len(window)].append(index)
        with self.torch.inference_mode():
            # Batch only equal-length windows, so pooling never includes padded MERT frames.
            for indices in groups.values():
                for offset in range(0, len(indices), self.window_batch_size):
                    batch_ids = indices[offset:offset + self.window_batch_size]
                    batch = [windows[index] for index in batch_ids]
                    if self.name == "CLAP":
                        inputs = self.processor(audio=batch, sampling_rate=rate, return_tensors="pt",
                                                padding="repeatpad", truncation="rand_trunc")
                        encoded = self.model.get_audio_features(**inputs.to(self.device))
                    else:
                        inputs = self.processor(batch, sampling_rate=rate, return_tensors="pt")
                        encoded = self.model(**inputs.to(self.device)).last_hidden_state.mean(dim=1)
                    for index, vector in zip(batch_ids, encoded.cpu().numpy()):
                        vectors[index] = vector
        return normalise(np.average(vectors, axis=0, weights=weights))

    def encode_text(self, query):
        """CLAP alone has aligned text and audio vectors."""
        if self.name != "CLAP":
            raise ValueError("Text retrieval requires CLAP. MERT supports audio queries only.")
        if not query.strip():
            raise ValueError("Enter a music description.")
        inputs = self.processor(text=[query.strip()], return_tensors="pt", padding=True, truncation=True)
        with self.torch.inference_mode():
            vector = self.model.get_text_features(**inputs.to(self.device))[0].cpu().numpy()
        return normalise(vector)

