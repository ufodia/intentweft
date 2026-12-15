# Metamorphic testing

A route planner may admit many equally good answers. If a contract says moving the map origin leaves the chosen groups intact, check that relation directly. Use an exact answer when one is readily available.

## Design one pair

1. Cite the promise and its exceptions. Write down the input change, the observable relation, permitted variation and what would refute it **before** seeing the second answer.
2. Start both runs from equivalent isolated state on the same build. Change one input property. Confirm the follow-up actually reached the relevant calculation. A cached reply or ignored option can mimic stability. Hold the clock, random seed and data snapshot fixed when applicable.
3. Compare the behavior named in the promise. For grouping, check every input ID appears exactly once before comparing memberships. Ignore arbitrary cluster labels only if the contract permits relabeling. For ranked output, preserve meaningful order and tie rules.
4. Challenge the comparison with a known-good variation and a known-bad change. If both pass, repair the test. Keep the smallest failing pair that still satisfies the preconditions. Preserve concrete values and the first divergence.
5. Separate an inapplicable relation, an unrun test and a demonstrated violation. Agreement supports only this relation on this pair. A constant answer can satisfy an invariance test and still be wrong. Add one known-answer or change-sensitive example where feasible.

| Product promise | Follow-up input | Compare | Invalid shortcut |
| --- | --- | --- | --- |
| Export preserves basket contents | Change the order of source rows | Count each full line and compare multiplicities | A set silently drops duplicates |
| Unit conversion is linear | Multiply the input by three in the same unit | Output triples within a documented precision | Assuming linear prices with minimum charges |
| Search returns every match across pages | Change page size on the same frozen corpus | Concatenate all pages and check sequence and counts | Reordering tied results without a stable tie breaker |

## Worked comparison

For exclusive groups, this small Python check compares membership without depending on group names. Use unique, nonempty string IDs. Empty groups are invalid here. Adapt only to an applicable product contract.

```python
from collections import Counter

def membership(ids, groups):
    ids = tuple(ids)
    parts = [tuple(group) for group in groups]
    if not ids or len(ids) != len(set(ids)) or not all(parts):
        raise ValueError("Expected unique IDs and nonempty groups")
    if Counter(m for part in parts for m in part) != Counter(ids):
        raise ValueError("Missing, repeated or unexpected member")
    return frozenset(frozenset(part) for part in parts)
```

With IDs A, B and C, groups `[[A, B], [C]]` and `[[C], [B, A]]` agree. Moving B to C's group breaks the relation despite an unchanged group count. Omitting C from both outputs fails the membership check before equality can hide the omission. A product that explicitly allows unassigned items needs a different comparison.

Method sources include [Naodeng's metamorphic test design](https://github.com/Naodeng/awesome-qa-skills/blob/3831ff3c47841abbb083b24500724b3d87e742d9/skills/en/testing-types/metamorphic-testing/SKILL.md) and [nWave's property-based testing guide](https://github.com/nWave-ai/nWave/blob/1b94bacdc998051679bfb1b26d44f5298be0b7cf/nWave/skills/nw-property-based-testing/SKILL.md).
