# Matched route: Combine go and NFL go

Drill `GO_ROUTE_RIGHT` against regular-season `GO`.
The dagger-versus-POST baselines are a separate result and are not replaced here.

A go is straight. The primary model keeps every segmented trace, including ones
whose turn is under 20 degrees. The second model keeps only traces that clear
that break rule. Both use the same forty, ten-yard split, and four movement traits.

## Field geometry

x is end zone to end zone. After a left-moving play is turned around, positive x
is downfield and y is sideline to sideline. Lateral max is the largest sideways
departure during the window.

| Window | Route | Plays | Median downfield | Median max lateral | Share over 5 yd |
| --- | --- | --- | --- | --- | --- |
| `snap_to_pass_forward` | `GO` | 5997 | 11.00 | 3.65 | 35.1% |
| `snap_to_pass_forward` | `POST` | 3102 | 14.08 | 2.48 | 20.6% |
| `snap_to_pass_arrived` | `GO` | 4471 | 16.69 | 5.22 | 52.6% |
| `snap_to_pass_arrived` | `POST` | 2316 | 18.64 | 4.52 | 44.3% |

Through the throw, and through the catch, POST is not more sideways than GO.
The snap-to-throw window stays. Waiting until the catch does not reveal a post break.

Combine `GO_ROUTE_RIGHT` attempts: 104. Receivers: 97. Receivers with a stable break: 1.

## Primary model: break not required

Splits are by receiver. A lower MAE is a better prediction.
Movement features beat the forty model only when the bootstrap interval
for the paired error change lies entirely below zero.

Chosen drill: `GO_ROUTE_RIGHT`. Ridge alpha 1.0.

## nfl_peak_braking

Receivers: 51. Minimum plays: 5.
- `mean` MAE 0.3502 (change vs previous n/a)
- `forty` MAE 0.3792 (change vs previous 0.0290)
- `movement` MAE 0.4989 (change vs previous 0.1198)
- Movement minus forty, paired: 0.1198 (interval 0.0192 to 0.2421).
- The movement features do not beat the forty model. This target is a null.
- 2025 holdout: train 39, test 12. Secondary check. This class has less NFL exposure than earlier classes.
  - holdout `mean` MAE 0.6608
  - holdout `forty` MAE 0.6695
  - holdout `movement` MAE 0.7047
- Draft comparator, 44 receivers. Draft round is post-draft information. It is not a Combine feature.
  - `forty` MAE 0.3759
  - `forty_plus_draft` MAE 0.3806

## nfl_speed_retention

Receivers: 51. Minimum plays: 5.
- `mean` MAE 1.5117 (change vs previous n/a)
- `forty` MAE 1.5627 (change vs previous 0.0510)
- `movement` MAE 1.7943 (change vs previous 0.2316)
- Movement minus forty, paired: 0.2316 (interval 0.0028 to 0.5074).
- The movement features do not beat the forty model. This target is a null.
- 2025 holdout: train 39, test 12. Secondary check. This class has less NFL exposure than earlier classes.
  - holdout `mean` MAE 1.8444
  - holdout `forty` MAE 1.9126
  - holdout `movement` MAE 1.9743
- Draft comparator, 44 receivers. Draft round is post-draft information. It is not a Combine feature.
  - `forty` MAE 1.3598
  - `forty_plus_draft` MAE 1.3771

## nfl_separation

Receivers: 51. Minimum plays: 5.
- `mean` MAE 0.3235 (change vs previous n/a)
- `forty` MAE 0.3309 (change vs previous 0.0074)
- `movement` MAE 0.3558 (change vs previous 0.0249)
- Movement minus forty, paired: 0.0249 (interval -0.0272 to 0.0709).
- The movement features do not beat the forty model. This target is a null.
- 2025 holdout: train 39, test 12. Secondary check. This class has less NFL exposure than earlier classes.
  - holdout `mean` MAE 0.3771
  - holdout `forty` MAE 0.3653
  - holdout `movement` MAE 0.3851
- Draft comparator, 44 receivers. Draft round is post-draft information. It is not a Combine feature.
  - `forty` MAE 0.3034
  - `forty_plus_draft` MAE 0.2757

## Old break rule

This sample keeps only traces with a heading change of at least 0.35 radians.
On a go, that keeps the reps that bent.

Splits are by receiver. A lower MAE is a better prediction.
Movement features beat the forty model only when the bootstrap interval
for the paired error change lies entirely below zero.

Chosen drill: `GO_ROUTE_RIGHT`. Ridge alpha 1.0.

## nfl_peak_braking

Receivers: 1. Minimum plays: 5.
Too few receivers to fit the grouped folds.

## nfl_speed_retention

Receivers: 1. Minimum plays: 5.
Too few receivers to fit the grouped folds.

## nfl_separation

Receivers: 1. Minimum plays: 5.
Too few receivers to fit the grouped folds.

