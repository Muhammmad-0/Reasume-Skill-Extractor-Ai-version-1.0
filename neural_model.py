"""
neural_model.py
A small neural network WRITTEN FROM SCRATCH with NumPy.

Task: read a sentence word by word and give every word one tag:
    O       = not a skill
    B-TECH  = first word of a technical skill     I-TECH = next word of it
    B-SOFT  = first word of a soft skill          I-SOFT = next word of it

How the network decides about one word:
    1. Look at the word and its 2 neighbours on each side (5 words).
    2. Turn each word into a list of numbers (its "embedding", learned in training)
       and add 6 clues about how it looks (capital letters, digits...).
    3. Pass all those numbers through one hidden layer (ReLU).
    4. Output 5 scores (one per tag), turn them into probabilities (softmax).
Training = repeat: predict -> measure the error -> backpropagation -> adjust weights.
"""

import json
from pathlib import Path

import numpy as np

from tokenizer import NUM_FEATURES, token_features, tokenize

TAGS = ["O", "B-TECH", "I-TECH", "B-SOFT", "I-SOFT"]
TAG_TO_ID = {tag: i for i, tag in enumerate(TAGS)}
WINDOW = 2                       # words looked at on each side
WINDOW_SIZE = 2 * WINDOW + 1     # 5 words in total
PAD_ID, UNK_ID = 0, 1            # special word ids: padding and unknown word


# ----------------------------------------------------------------------
# Turning text into numbers
# ----------------------------------------------------------------------
def build_vocab(token_lists, min_count=2):
    """Give every word seen at least `min_count` times a number. Rare words -> UNK."""
    counts = {}
    for tokens in token_lists:
        for token in tokens:
            word = token.lower()
            counts[word] = counts.get(word, 0) + 1
    vocab = {"<PAD>": PAD_ID, "<UNK>": UNK_ID}
    for word, count in sorted(counts.items()):
        if count >= min_count:
            vocab[word] = len(vocab)
    return vocab


def make_windows(tokens, vocab):
    """
    For every word build its 5-word window.
    Returns ids (n, 5) and shape features (n, 5, NUM_FEATURES).
    """
    n = len(tokens)
    ids = np.array([vocab.get(t.lower(), UNK_ID) for t in tokens], dtype=np.int64)
    feats = np.array([token_features(t) for t in tokens], dtype=np.float64).reshape(n, NUM_FEATURES)

    padded_ids = np.concatenate([np.full(WINDOW, PAD_ID), ids, np.full(WINDOW, PAD_ID)])
    padded_feats = np.concatenate([np.zeros((WINDOW, NUM_FEATURES)), feats,
                                   np.zeros((WINDOW, NUM_FEATURES))])
    window_ids = np.stack([padded_ids[k:k + n] for k in range(WINDOW_SIZE)], axis=1)
    window_feats = np.stack([padded_feats[k:k + n] for k in range(WINDOW_SIZE)], axis=1)
    return window_ids, window_feats


def example_to_tokens_and_tags(text, entities):
    """
    Turn (text, [(start, end, label)]) into tokens and one tag per token.
    Returns None if a skill does not line up with word boundaries.
    """
    tokens = tokenize(text)
    tags = ["O"] * len(tokens)
    for start, end, label in entities:
        inside = [i for i, (_, s, e) in enumerate(tokens) if s >= start and e <= end]
        if not inside or tokens[inside[0]][1] != start or tokens[inside[-1]][2] != end:
            return None
        tags[inside[0]] = f"B-{label}"
        for i in inside[1:]:
            tags[i] = f"I-{label}"
    return [t[0] for t in tokens], tags


def tags_to_spans(tags):
    """Convert a tag list to [(first_token, last_token, 'TECH'/'SOFT')]."""
    spans, start, label = [], None, None
    for i, tag in enumerate(list(tags) + ["O"]):
        kind = tag.split("-")[1] if tag != "O" else None
        begins = tag.startswith("B-") or (tag.startswith("I-") and kind != label)
        if start is not None and (tag == "O" or begins):
            spans.append((start, i - 1, label))
            start, label = None, None
        if tag != "O" and start is None:
            start, label = i, kind
    return spans


# ----------------------------------------------------------------------
# The neural network
# ----------------------------------------------------------------------
class SkillNet:
    def __init__(self, vocab_size, emb_dim=32, hidden=64, seed=0):
        rng = np.random.default_rng(seed)
        in_dim = WINDOW_SIZE * (emb_dim + NUM_FEATURES)
        self.emb_dim = emb_dim
        self.params = {
            "E": rng.normal(0, 0.1, (vocab_size, emb_dim)),             # word embeddings
            "W1": rng.normal(0, np.sqrt(2 / in_dim), (in_dim, hidden)),  # hidden layer
            "b1": np.zeros(hidden),
            "W2": rng.normal(0, np.sqrt(2 / hidden), (hidden, len(TAGS))),  # output layer
            "b2": np.zeros(len(TAGS)),
        }
        self.params["E"][PAD_ID] = 0.0
        # Adam optimizer memory
        self.m = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.step_count = 0

    def forward(self, ids, feats):
        """Compute tag probabilities for a batch of windows."""
        p = self.params
        batch = len(ids)
        x = np.concatenate([p["E"][ids], feats], axis=2).reshape(batch, -1)
        z1 = x @ p["W1"] + p["b1"]
        h = np.maximum(0.0, z1)                       # ReLU
        logits = h @ p["W2"] + p["b2"]
        logits -= logits.max(axis=1, keepdims=True)   # for numerical stability
        exp = np.exp(logits)
        probs = exp / exp.sum(axis=1, keepdims=True)  # softmax
        return probs, (x, z1, h)

    def train_step(self, ids, feats, labels, learning_rate=0.005):
        """One learning step on a small batch. Returns the loss (error)."""
        p = self.params
        batch = len(ids)
        probs, (x, z1, h) = self.forward(ids, feats)
        loss = -np.log(probs[np.arange(batch), labels] + 1e-9).mean()

        # ----- backpropagation: work backwards to find each weight's share of the error
        d_logits = probs.copy()
        d_logits[np.arange(batch), labels] -= 1.0
        d_logits /= batch
        grads = {"W2": h.T @ d_logits, "b2": d_logits.sum(axis=0)}
        d_z1 = (d_logits @ p["W2"].T) * (z1 > 0)      # gradient through ReLU
        grads["W1"] = x.T @ d_z1
        grads["b1"] = d_z1.sum(axis=0)
        d_x = d_z1 @ p["W1"].T
        d_emb = d_x.reshape(batch, WINDOW_SIZE, -1)[:, :, : self.emb_dim]
        grads["E"] = np.zeros_like(p["E"])
        np.add.at(grads["E"], ids, d_emb)
        grads["E"][PAD_ID] = 0.0

        # ----- Adam: update every weight a little in the direction that lowers the error
        self.step_count += 1
        for name, grad in grads.items():
            self.m[name] = 0.9 * self.m[name] + 0.1 * grad
            self.v[name] = 0.999 * self.v[name] + 0.001 * grad ** 2
            m_hat = self.m[name] / (1 - 0.9 ** self.step_count)
            v_hat = self.v[name] / (1 - 0.999 ** self.step_count)
            p[name] -= learning_rate * m_hat / (np.sqrt(v_hat) + 1e-8)
        return loss

    def predict_tags(self, ids, feats):
        probs, _ = self.forward(ids, feats)
        return [TAGS[i] for i in probs.argmax(axis=1)]

    # ----- saving and loading (plain numbers and JSON, nothing executable)
    def save(self, folder, vocab):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        np.savez(folder / "weights.npz", **self.params)
        with open(folder / "vocab.json", "w", encoding="utf-8") as file:
            json.dump({"vocab": vocab, "emb_dim": self.emb_dim}, file)

    @classmethod
    def load(cls, folder):
        folder = Path(folder)
        with open(folder / "vocab.json", "r", encoding="utf-8") as file:
            info = json.load(file)
        weights = np.load(folder / "weights.npz", allow_pickle=False)
        net = cls(len(info["vocab"]), emb_dim=info["emb_dim"],
                  hidden=weights["b1"].shape[0])
        net.params = {name: weights[name] for name in net.params}
        return net, info["vocab"]


def evaluate(net, vocab, sentences):
    """
    Entity-level precision / recall / F1.
    A skill counts as correct only if its position AND type are exactly right.
    `sentences` is a list of (tokens, gold_tags).
    """
    correct = predicted_total = gold_total = 0
    for tokens, gold_tags in sentences:
        ids, feats = make_windows(tokens, vocab)
        predicted = set(tags_to_spans(net.predict_tags(ids, feats)))
        gold = set(tags_to_spans(gold_tags))
        correct += len(predicted & gold)
        predicted_total += len(predicted)
        gold_total += len(gold)
    precision = correct / predicted_total if predicted_total else 0.0
    recall = correct / gold_total if gold_total else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1
