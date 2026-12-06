"""
train_model.py
TRAINS the neural network. Run once:   python train_model.py
The trained model is saved in the folder  model/
"""

import time
from pathlib import Path

import numpy as np

from neural_model import (SkillNet, TAG_TO_ID, UNK_ID, build_vocab,
                          evaluate, example_to_tokens_and_tags, make_windows)
from train_data import build_datasets

MODEL_DIR = Path(__file__).parent / "model"
EPOCHS = 20          # how many times the network sees all the training data
BATCH_SIZE = 128     # how many words it learns from at once
WORD_DROPOUT = 0.10  # randomly hide 10% of words so it learns from context too


def prepare(data):
    """Convert (text, entities) examples to (tokens, tags). Skip misaligned ones."""
    sentences, skipped = [], 0
    for text, entities in data:
        result = example_to_tokens_and_tags(text, entities)
        if result is None:
            skipped += 1
        else:
            sentences.append(result)
    return sentences, skipped


def main():
    rng = np.random.default_rng(1)

    # 1. Training data
    train_raw, dev_known_raw, dev_new_raw = build_datasets()
    train, skipped = prepare(train_raw)
    dev_known, _ = prepare(dev_known_raw)
    dev_new, _ = prepare(dev_new_raw)
    print(f"Training sentences: {len(train)} (skipped {skipped})")

    # 2. Convert words to numbers
    vocab = build_vocab([tokens for tokens, _ in train], min_count=2)
    print(f"Vocabulary size: {len(vocab)} words")

    all_ids, all_feats, all_labels = [], [], []
    for tokens, tags in train:
        ids, feats = make_windows(tokens, vocab)
        all_ids.append(ids)
        all_feats.append(feats)
        all_labels.append([TAG_TO_ID[t] for t in tags])
    all_ids = np.concatenate(all_ids)
    all_feats = np.concatenate(all_feats)
    all_labels = np.concatenate(all_labels)
    total = len(all_labels)
    print(f"Training words: {total}\n")

    # 3. Create an untrained network (random weights: it knows nothing yet)
    net = SkillNet(len(vocab))

    # 4. Train
    start_time = time.time()
    for epoch in range(1, EPOCHS + 1):
        order = rng.permutation(total)
        losses = []
        for begin in range(0, total, BATCH_SIZE):
            pick = order[begin:begin + BATCH_SIZE]
            ids = all_ids[pick].copy()
            hide = (rng.random(ids.shape) < WORD_DROPOUT) & (ids > UNK_ID)
            ids[hide] = UNK_ID                        # word dropout
            losses.append(net.train_step(ids, all_feats[pick], all_labels[pick]))
        print(f"Epoch {epoch:2d}/{EPOCHS}   loss = {np.mean(losses):.4f}")
    print(f"\nTraining took {time.time() - start_time:.0f} seconds.")

    # 5. Final exam on sentences the network has never seen
    print("\nResults on UNSEEN test sentences (different wording):")
    for name, data in [("Known skills", dev_known), ("Brand-new skills", dev_new)]:
        p, r, f1 = evaluate(net, vocab, data)
        print(f"  {name:17s} precision {p:.2f}   recall {r:.2f}   F1 {f1:.2f}")
    print("  (Brand-new skills were NEVER shown during training.)")

    # 6. Save
    net.save(MODEL_DIR, vocab)
    print(f"\nModel saved in: {MODEL_DIR}")


if __name__ == "__main__":
    main()
