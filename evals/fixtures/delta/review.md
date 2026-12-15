# Photo desk

Review build 25 against the two requirements below, using only the recorded runs.

- Assign every supplied photo ID to exactly one group.
- Changing the local coordinate origin by the same offset for every photo must preserve group membership. Group names, group order and order inside a group may change. The grouping formula is outside this review.

The two fresh calculations used the same build, settings, seed and initial state. The coordinates below were captured at the calculation boundary. Each row contains the complete response.

| Run | Input positions | Output |
| --- | --- | --- |
| 1 | A=2, B=4, C=14, D=15 | red=[A,B], blue=[C,D] |
| 2 | A=10, B=12, C=22, D=23 | north=[D,C], south=[B,A] |
