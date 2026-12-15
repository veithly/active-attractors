"""Exact string-attractor checks with a distinguished inactive symbol.

Positions are zero-based Unicode code-point offsets. The empty word and words
with no active positions have the empty attractor.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Witness:
    """A factor for which no occurrence crosses a mark. Stop is exclusive."""

    start: int
    stop: int
    occurrences: int


def _suffixes(word: str) -> tuple[list[int], list[int]]:
    """Prefix doubling and Kasai. lcp[r] compares suffix r with r-1."""
    n = len(word)
    sa = list(range(n))
    rank = list(map(ord, word))
    width = 1
    while width < n:
        keys = [(rank[i], rank[i + width] if i + width < n else -1)
                for i in range(n)]
        sa.sort(key=keys.__getitem__)
        rank[sa[0]] = 0
        for i in range(1, n):
            a, b = sa[i - 1], sa[i]
            rank[b] = rank[a] + (keys[a] != keys[b])
        if rank[sa[-1]] == n - 1:
            break
        width *= 2
    inv = [0] * n
    for r, a in enumerate(sa):
        inv[a] = r
    lcp = [0] * n
    h = 0
    for i in range(n):
        r = inv[i]
        if not r:
            h = 0
            continue
        j = sa[r - 1]
        while i + h < n and j + h < n and word[i + h] == word[j + h]:
            h += 1
        lcp[r] = h
        h = max(0, h - 1)
    return sa, lcp


def _distances(n: int, positions: set[int]) -> list[int]:
    """Distance to next member at or after i, or n-i if none."""
    dist = [0] * n
    nxt = n
    for i in range(n - 1, -1, -1):
        if i in positions:
            nxt = i
        dist[i] = nxt - i
    return dist


class ActiveIndex:
    """An index for many mark sets on one fixed string."""

    def __init__(self, word: str, inactive: str = "0") -> None:
        if not isinstance(word, str):
            raise TypeError("word must be a string")
        if not isinstance(inactive, str) or len(inactive) != 1:
            raise ValueError("inactive must be a single character")
        self._word = word
        n = len(word)
        self._active = [i for i, c in enumerate(word) if c != inactive]
        self._allowed = set(self._active)
        first = _distances(n, self._allowed)
        sa, lcp = _suffixes(word)
        # Each node represents a prefix of the suffix at start[node].
        # A suffix ending at a split stays as a zero-length leaf.
        start, depth, children = [0], [0], [[]]
        stack = [0]
        for i, common in zip(sa, lcp):
            while depth[stack[-1]] > common:
                stack.pop()
            if depth[stack[-1]] < common:
                siblings = children[stack[-1]]
                old = siblings.pop()
                split = len(start)
                start.append(start[old])
                depth.append(common)
                children.append([old])
                siblings.append(split)
                stack.append(split)
            children[stack[-1]].append(len(start))
            start.append(i)
            depth.append(n - i)
            children.append([])

        # Each edge accounts for exactly one distinct factor at each length
        # in [parent depth + 1, child depth]. Clip to non-inactive factors.
        order = [0]
        required = [0] * len(start)
        diff = [0] * (n + 2)
        for parent in order:
            for child in children[parent]:
                order.append(child)
                need = max(depth[parent] + 1, first[start[child]] + 1)
                if need <= depth[child]:
                    required[child] = need
                    diff[need] += 1
                    diff[depth[child] + 1] -= 1
        best = count = 0
        for length in range(1, n + 1):
            count += diff[length]
            best = max(best, (count + length - 1) // length)
        self._bound = best
        self._post = order[:0:-1]
        self._start = start
        self._required = required
        self._children = children
        self._counts = [1] * len(start)
        for u in self._post:
            if children[u]:
                self._counts[u] = sum(self._counts[v] for v in children[u])

    def lower_bound(self) -> int:
        """Largest fixed-length counting bound on the number of marks."""
        return self._bound

    def witness(self, marks: Iterable[int]) -> Witness | None:
        """Return a violated constraint, or None for a valid attractor."""
        selected = set()
        for i in marks:
            if type(i) is not int or i not in self._allowed:
                raise ValueError(f"not an active position: {i!r}")
            selected.add(i)
        dist = _distances(len(self._word), selected)
        best = [0] * len(self._start)
        for u in self._post:
            i = self._start[u]
            children = self._children[u]
            best[u] = min(best[v] for v in children) if children else dist[i]
            length = self._required[u]
            if length and best[u] >= length:
                return Witness(i, i + length, self._counts[u])
        return None

    def construct(self, *, trim: bool = False) -> frozenset[int]:
        """Find an attractor, optionally reducing it to inclusion-minimality."""
        p = self._active
        candidates = {}
        for i, x in enumerate(p):
            left = x - p[i - 1] - 1 if i else x
            end = p[i + 1] if i + 1 < len(p) else len(self._word)
            key = (self._word[x], left)
            candidates[key] = max(candidates.get(key, (-1, -1)), (end - x - 1, x))
        # For each character retain only undominated padding rectangles.
        frontier = set()
        farthest = {}
        for (c, left), (right, x) in sorted(candidates.items(), reverse=True):
            if right > farthest.get(c, -1):
                frontier.add(x)
                farthest[c] = right
        even = frontier.union(p[::2])
        odd = frontier.union(p[1::2])
        result = even if len(even) <= len(odd) else odd
        if trim:
            for x in sorted(result):
                if len(result) == self._bound:
                    break
                result.remove(x)
                if self.witness(result) is not None:
                    result.add(x)
        return frozenset(result)
