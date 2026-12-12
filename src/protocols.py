"""Cross-validation protocols used to separate three different questions.

A single CV score cannot answer all of them, and conflating them is the most
common methodological error in equipment-data studies:

* **random K-fold (pooled)** - "can the model fit this table?"  Runs of the same
  tool appear in both train and test, so the score includes the ability to
  recognise a machine.  Useful only as an upper bound and as a leakage
  demonstration.
* **leave-one-tool-out (pooled)** - "does it transfer to a machine that did not
  contribute training data?"  The hardest question, and the one that matters
  when a line buys a new tool.
* **within-tool K-fold** - "can the model predict the next run of a tool it was
  trained on?"  This is the realistic deployment pattern: a tool accumulates
  history and is monitored against its own past.

The two custom splitters below implement the last protocol, once with training
restricted to the same tool and once with the other tools added as a pooled
prior.
"""

from __future__ import annotations

from typing import Iterator, Tuple

import numpy as np
from sklearn.model_selection import KFold

from . import config


class WithinToolKFold:
    """K-fold inside every tool; a fold never sees another tool's data."""

    def __init__(self, n_splits: int = config.N_SPLITS, shuffle: bool = True, random_state: int = config.RANDOM_SEED):
        self.n_splits = n_splits
        self.shuffle = shuffle
        self.random_state = random_state

    def split(self, X, y=None, groups=None) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
        if groups is None:
            raise ValueError("WithinToolKFold requires the groups argument")
        groups = np.asarray(groups)

        for tool in np.unique(groups):
            positions = np.flatnonzero(groups == tool)
            # A tool with fewer runs than folds cannot be split; skipping it is
            # preferable to silently borrowing data from another tool.
            if len(positions) < self.n_splits:
                continue
            splitter = KFold(
                n_splits=self.n_splits,
                shuffle=self.shuffle,
                random_state=self.random_state,
            )
            for train_relative, test_relative in splitter.split(positions):
                yield positions[train_relative], positions[test_relative]

    def get_n_splits(self, X=None, y=None, groups=None) -> int:
        return self.n_splits


class WithinToolKFoldPooled(WithinToolKFold):
    """Within-tool test folds, but training also uses every other tool.

    This is partial pooling: the process relationship is estimated from all
    available history while the tool-specific level is absorbed by the tool
    fixed effects in the model.  It only makes sense together with a model that
    knows the tool identity.
    """

    def split(self, X, y=None, groups=None) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
        if groups is None:
            raise ValueError("WithinToolKFoldPooled requires the groups argument")
        groups = np.asarray(groups)

        for tool in np.unique(groups):
            positions = np.flatnonzero(groups == tool)
            other_positions = np.flatnonzero(groups != tool)
            if len(positions) < self.n_splits:
                continue
            splitter = KFold(
                n_splits=self.n_splits,
                shuffle=self.shuffle,
                random_state=self.random_state,
            )
            for train_relative, test_relative in splitter.split(positions):
                train_index = np.concatenate([positions[train_relative], other_positions])
                yield train_index, positions[test_relative]


PROTOCOL_LABELS = {
    "random_pooled": "Random K-fold (pooled)",
    "leave_one_tool_out": "Leave-one-tool-out (pooled)",
    "within_tool": "Within-tool K-fold",
    "within_tool_pooled": "Within-tool, pooled prior",
}
