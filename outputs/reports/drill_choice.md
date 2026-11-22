# Drill choice

The three candidate drills tied on regular-season POST coverage.
This note picks one by break shape. The drill name was not the rule.

- Status: `chosen`
- DAGGER_ROUTE_LEFT is closest to regular-season POST on absolute heading change, path ratio, and speed retention.

## Candidates

| Drill | Receivers | Stable receivers | Stable rate | Distance to POST |
| --- | --- | --- | --- | --- |
| `DAGGER_ROUTE_LEFT` | 106 | 100 | 94.3% | 0.353 |
| `GAUNTLET_DRILL` | 106 | 104 | 98.1% | 0.396 |
| `SLANT_ROUTE_LEFT` | 106 | 22 | 20.8% | 1.507 |

## POST reference

Receivers with a stable POST break: 64.

- POST median `heading_change`: 0.437
- POST median `path_ratio`: 1.083
- POST median `speed_retention`: 1.399

## Straight-route control

Same summaries for `DAGGER_ROUTE_LEFT` and regular-season `GO`.

- `heading_change`: drill 0.402, GO 0.432
- `path_ratio`: drill 1.137, GO 1.049
- `speed_retention`: drill 1.088, GO 3.532

Heading change is the absolute turn. Field side flips the signed turn,
so the match uses magnitude.
