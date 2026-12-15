"""Classical baselines on the exact same splits: BoW, uni+bigrams, DisCoCat tensor, BiGRU (D6)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import random

import numpy as np
from lambeq import AtomicType, PytorchModel, TensorAnsatz
from lambeq.backend.tensor import Dim
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import torch
from torch import nn

from qnlp_ptbr.dataset.generate import DatasetItem
from qnlp_ptbr.evaluate import balanced_accuracy, binary_log_loss
from qnlp_ptbr.grammar import Lexicon, ParseRejection, load_lexicon, parse_sentence, to_diagram

BASELINE_NAMES: tuple[str, ...] = (
    "bow_unigram",
    "ngram_12",
    "discocat_tensor",
    "bigru",
)


@dataclass(frozen=True)
class BaselineEvaluation:
    """Prediction outputs from evaluating a classical baseline."""

    y_true: list[int]
    y_pred: list[int]
    y_prob: list[float]
    par_ids: list[str]
    families: list[str]
    origem: str
    backend: str
    shots: int | None
    post_selection_rate: float | None
    post_selection_by_family: dict[str, float]
    n_params: int
    train_balanced_accuracy: float | None = None
    train_loss: float | None = None


def _seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def _run_tfidf_logistic(
    train_items: Sequence[DatasetItem],
    test_items: Sequence[DatasetItem],
    *,
    ngram_range: tuple[int, int],
    seed: int,
    backend_name: str,
) -> BaselineEvaluation:
    vectorizer = TfidfVectorizer(
        ngram_range=ngram_range,
        lowercase=True,
        token_pattern=r"(?u)\b\w+\b",
    )
    x_train = vectorizer.fit_transform([item.frase for item in train_items])
    y_train = np.asarray([item.rotulo for item in train_items], dtype=np.int64)

    clf = LogisticRegression(max_iter=1000, random_state=seed)
    clf.fit(x_train, y_train)

    tr_probs = clf.predict_proba(x_train)[:, 1]
    tr_preds = [1 if float(p) >= 0.5 else 0 for p in tr_probs]
    tr_bacc = balanced_accuracy(y_train.tolist(), tr_preds)
    tr_loss = binary_log_loss(y_train.tolist(), [float(p) for p in tr_probs])

    x_test = vectorizer.transform([item.frase for item in test_items])
    probs = clf.predict_proba(x_test)[:, 1]
    preds = [1 if float(p) >= 0.5 else 0 for p in probs]
    n_params = int(clf.coef_.size + clf.intercept_.size)

    return BaselineEvaluation(
        y_true=[int(item.rotulo) for item in test_items],
        y_pred=preds,
        y_prob=[float(p) for p in probs],
        par_ids=[item.par_id for item in test_items],
        families=[item.familia for item in test_items],
        origem="exato",
        backend=backend_name,
        shots=None,
        post_selection_rate=None,
        post_selection_by_family={},
        n_params=n_params,
        train_balanced_accuracy=float(tr_bacc),
        train_loss=float(tr_loss),
    )


def _items_to_tensor_diagrams(
    items: Sequence[DatasetItem],
    lexicon: Lexicon,
    ansatz: TensorAnsatz,
) -> list[object]:
    diagrams = []
    for item in items:
        parsed = parse_sentence(item.frase, lexicon)
        if isinstance(parsed, ParseRejection):
            raise ValueError(f"Failed to parse dataset sentence {item.frase!r}: {parsed.reason}")
        # Use the raw pregroup diagram (cups are contracted directly as tensors;
        # avoids lambeq 0.5.0 + torch 2.15 moveaxis issue on adjoint boxes after RemoveCups).
        diagrams.append(ansatz(to_diagram(parsed, lexicon)))
    return diagrams


def _run_discocat_tensor(
    train_items: Sequence[DatasetItem],
    val_items: Sequence[DatasetItem],
    test_items: Sequence[DatasetItem],
    *,
    lexicon: Lexicon,
    seed: int,
    epochs: int,
    lr: float,
    batch_size: int = 16,
) -> BaselineEvaluation:
    _seed_everything(seed)
    ansatz = TensorAnsatz({AtomicType.NOUN: Dim(2), AtomicType.SENTENCE: Dim(2)})

    train_diags = _items_to_tensor_diagrams(train_items, lexicon, ansatz)
    val_diags = _items_to_tensor_diagrams(val_items, lexicon, ansatz) if val_items else []
    test_diags = _items_to_tensor_diagrams(test_items, lexicon, ansatz)

    _seed_everything(seed)
    model = PytorchModel.from_diagrams(train_diags + val_diags + test_diags)
    model.initialise_weights()

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    rng = random.Random(seed)

    train_y = [int(item.rotulo) for item in train_items]
    val_y = torch.tensor([int(item.rotulo) for item in val_items], dtype=torch.long)

    best_val_loss = float("inf")
    best_state: dict[str, torch.Tensor] | None = None
    indices = list(range(len(train_diags)))

    for _epoch in range(epochs):
        model.train()
        rng.shuffle(indices)
        for start in range(0, len(indices), batch_size):
            batch_idx = indices[start : start + batch_size]
            b_diags = [train_diags[i] for i in batch_idx]
            b_y = torch.tensor([train_y[i] for i in batch_idx], dtype=torch.long)

            optimizer.zero_grad()
            logits = model(b_diags)
            loss = criterion(logits, b_y)
            loss.backward()
            optimizer.step()

        if val_diags:
            model.eval()
            with torch.no_grad():
                v_loss = float(criterion(model(val_diags), val_y).item())
            if v_loss < best_val_loss:
                best_val_loss = v_loss
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)

    model.eval()
    with torch.no_grad():
        tr_logits = model(train_diags)
        tr_y_t = torch.tensor(train_y, dtype=torch.long)
        tr_loss = float(criterion(tr_logits, tr_y_t).item())
        tr_p1 = torch.softmax(tr_logits, dim=-1)[:, 1].detach().cpu().numpy()
        tr_preds = [1 if float(p) >= 0.5 else 0 for p in tr_p1]
        tr_bacc = balanced_accuracy(train_y, tr_preds)

        test_logits = model(test_diags)
        probs = torch.softmax(test_logits, dim=-1)[:, 1].detach().cpu().numpy()

    preds = [1 if float(p) >= 0.5 else 0 for p in probs]
    n_params = sum(p.numel() for p in model.parameters())

    return BaselineEvaluation(
        y_true=[int(item.rotulo) for item in test_items],
        y_pred=preds,
        y_prob=[float(p) for p in probs],
        par_ids=[item.par_id for item in test_items],
        families=[item.familia for item in test_items],
        origem="exato",
        backend="lambeq-tensor-dim2-cpu",
        shots=None,
        post_selection_rate=None,
        post_selection_by_family={},
        n_params=int(n_params),
        train_balanced_accuracy=float(tr_bacc),
        train_loss=tr_loss,
    )


class _SmallBiGRU(nn.Module):
    """Order-sensitive small BiGRU classifier (~200-500 parameters, research D6)."""

    def __init__(self, vocab_size: int, emb_dim: int = 6, hidden_dim: int = 4) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.gru = nn.GRU(emb_dim, hidden_dim, batch_first=True, bidirectional=True)
        self.head = nn.Linear(hidden_dim * 2, 2)

    def forward(self, token_ids: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        emb = self.embedding(token_ids)
        packed = nn.utils.rnn.pack_padded_sequence(
            emb, lengths.cpu(), batch_first=True, enforce_sorted=False
        )
        _, hidden = self.gru(packed)
        # Concatenate final forward and backward hidden states
        feat = torch.cat([hidden[0], hidden[1]], dim=-1)
        return self.head(feat)


def _encode_batch(
    items: Sequence[DatasetItem],
    vocab: dict[str, int],
) -> tuple[torch.Tensor, torch.Tensor]:
    unk_id = vocab["<unk>"]
    seqs = [[vocab.get(tok.lower(), unk_id) for tok in item.palavras] for item in items]
    lengths = torch.tensor([len(s) for s in seqs], dtype=torch.long)
    max_len = max(len(s) for s in seqs)
    padded = torch.zeros((len(seqs), max_len), dtype=torch.long)
    for row_idx, seq in enumerate(seqs):
        padded[row_idx, : len(seq)] = torch.tensor(seq, dtype=torch.long)
    return padded, lengths


def _run_bigru(
    train_items: Sequence[DatasetItem],
    val_items: Sequence[DatasetItem],
    test_items: Sequence[DatasetItem],
    *,
    seed: int,
    epochs: int,
    lr: float,
    batch_size: int = 16,
) -> BaselineEvaluation:
    _seed_everything(seed)
    vocab: dict[str, int] = {"<pad>": 0, "<unk>": 1}
    for item in train_items:
        for tok in item.palavras:
            key = tok.lower()
            if key not in vocab:
                vocab[key] = len(vocab)

    model = _SmallBiGRU(vocab_size=len(vocab), emb_dim=6, hidden_dim=4)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    rng = random.Random(seed)

    val_x, val_len = _encode_batch(val_items, vocab) if val_items else (None, None)
    val_y = torch.tensor([int(item.rotulo) for item in val_items], dtype=torch.long)

    best_val_loss = float("inf")
    best_state: dict[str, torch.Tensor] | None = None
    indices = list(range(len(train_items)))

    for _epoch in range(epochs):
        model.train()
        rng.shuffle(indices)
        for start in range(0, len(indices), batch_size):
            batch_idx = indices[start : start + batch_size]
            b_items = [train_items[i] for i in batch_idx]
            bx, blen = _encode_batch(b_items, vocab)
            by = torch.tensor([int(item.rotulo) for item in b_items], dtype=torch.long)

            optimizer.zero_grad()
            logits = model(bx, blen)
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()

        if val_x is not None and val_len is not None:
            model.eval()
            with torch.no_grad():
                v_loss = float(criterion(model(val_x, val_len), val_y).item())
            if v_loss < best_val_loss:
                best_val_loss = v_loss
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)

    train_x, train_len = _encode_batch(train_items, vocab)
    train_y_list = [int(item.rotulo) for item in train_items]
    train_y_t = torch.tensor(train_y_list, dtype=torch.long)
    test_x, test_len = _encode_batch(test_items, vocab)
    model.eval()
    with torch.no_grad():
        tr_logits = model(train_x, train_len)
        tr_loss = float(criterion(tr_logits, train_y_t).item())
        tr_p1 = torch.softmax(tr_logits, dim=-1)[:, 1].detach().cpu().numpy()
        tr_preds = [1 if float(p) >= 0.5 else 0 for p in tr_p1]
        tr_bacc = balanced_accuracy(train_y_list, tr_preds)

        probs = torch.softmax(model(test_x, test_len), dim=-1)[:, 1].detach().cpu().numpy()

    preds = [1 if float(p) >= 0.5 else 0 for p in probs]
    n_params = sum(p.numel() for p in model.parameters())

    return BaselineEvaluation(
        y_true=[int(item.rotulo) for item in test_items],
        y_pred=preds,
        y_prob=[float(p) for p in probs],
        par_ids=[item.par_id for item in test_items],
        families=[item.familia for item in test_items],
        origem="exato",
        backend="pytorch-bigru-cpu",
        shots=None,
        post_selection_rate=None,
        post_selection_by_family={},
        n_params=int(n_params),
        train_balanced_accuracy=float(tr_bacc),
        train_loss=tr_loss,
    )


def run_baseline(
    name: str,
    train_items: Sequence[DatasetItem],
    val_items: Sequence[DatasetItem],
    test_items: Sequence[DatasetItem],
    *,
    lexicon: Lexicon | None = None,
    seed: int = 42,
    epochs: int = 40,
    lr: float = 0.05,
    batch_size: int = 16,
) -> BaselineEvaluation:
    """Train and evaluate a named classical baseline on the given split."""
    if name == "bow_unigram":
        return _run_tfidf_logistic(
            train_items,
            test_items,
            ngram_range=(1, 1),
            seed=seed,
            backend_name="sklearn-tfidf-unigram-logreg",
        )
    if name == "ngram_12":
        return _run_tfidf_logistic(
            train_items,
            test_items,
            ngram_range=(1, 2),
            seed=seed,
            backend_name="sklearn-tfidf-ngram12-logreg",
        )
    if name == "discocat_tensor":
        lex = lexicon if lexicon is not None else load_lexicon()
        return _run_discocat_tensor(
            train_items,
            val_items,
            test_items,
            lexicon=lex,
            seed=seed,
            epochs=epochs,
            lr=lr,
            batch_size=batch_size,
        )
    if name == "bigru":
        return _run_bigru(
            train_items,
            val_items,
            test_items,
            seed=seed,
            epochs=epochs,
            lr=lr,
            batch_size=batch_size,
        )
    raise ValueError(f"Unknown baseline {name!r}. Valid baselines: {BASELINE_NAMES}")
