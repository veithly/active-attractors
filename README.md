# active-attractors

Find and verify string attractors when one character is inactive. Mark only
active positions. Every contiguous substring containing an active character must
have **some** occurrence that crosses a mark. Other occurrences may miss every
mark. No constraints are imposed on all-inactive substrings.

Python 3.10+, standard library only. Copy `active_attractors.py` next to your
program. Indices are zero-based Unicode code-point offsets, not byte offsets.

```python
from active_attractors import ActiveIndex

index = ActiveIndex("110011")  # "0" is inactive by default
assert index.lower_bound() == 2
marks = index.construct(trim=True)
assert marks == {1, 4}
assert index.witness(marks) is None

word = ".X...Y.X.."
other = ActiveIndex(word, inactive=".")
bad = other.witness([1])
assert bad is not None
print(word[bad.start:bad.stop], bad.occurrences)  # ..Y 1
```

Invalid marks raise ValueError. Duplicate marks count once. An empty word has
the empty attractor.

## How the check works

The suffix array and longest common prefixes define a compressed prefix tree.
Each incoming edge represents one distinct substring of each length from the
parent depth plus one through the child depth. Its occurrences are exactly
the descendant suffix starts. A suffix ending at an internal node is kept
as a zero-length leaf to preserve this statement.

Skip lengths preceding the first active character. On one edge, checking
only the **shortest remaining length** suffices: a marked occurrence still
meets the mark as it extends along that edge. A bottom-up minimum of distances
to the next mark performs all these checks. A failure returns a representative
half-open interval and the count of all occurrences, including overlaps.
The same edge ranges give the number of distinct relevant substrings at each
length by difference-array accumulation. Divide each such count by the length,
round up, and take the maximum for a lower bound: one mark covers at most that
many starting offsets for each fixed length.

## Constructing marks

Mark alternating active positions: this covers every substring with two
or more active characters. To cover singletons, group by active character.
Each occurrence permits a rectangle of inactive padding lengths on its left
and right. Retain one occurrence per undominated rectangle. Add this set to
the better of the two alternating choices. The optional trim pass removes
redundant marks. Its output is inclusion-minimal, not necessarily of minimum
cardinality. If its size matches the lower bound, it is optimal.

For n code points and d active positions, preprocessing costs O(n log² n)
time with prefix doubling and comparison sorting, and O(n) space. Verification
costs O(n + number of supplied marks) time and O(n) scratch space. Lower-bound
lookup is constant time. Construction costs O(d log(d+1)) time, plus O(d n)
for optional trimming. Set and dictionary operations assume expected constant
time. No probabilistic fingerprints are used.

Run `python3 -B -m unittest -v`. Tests include every word over `.ab` of length
at most six and every legal choice of marks (19,531 pairs), compared with a
direct substring oracle, plus Unicode and deep repeated-prefix cases.

MIT license.
