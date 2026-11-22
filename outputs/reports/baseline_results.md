# Baseline results

Splits are by receiver. A lower MAE is a better prediction.
Movement features beat the forty model only when the bootstrap interval
for the paired error change lies entirely below zero.

Chosen drill: `DAGGER_ROUTE_LEFT`. Ridge alpha 1.0.

## nfl_peak_braking

Receivers: 29. Minimum plays: 5.
- `mean` MAE 0.5393 (change vs previous n/a)
- `forty` MAE 0.6076 (change vs previous 0.0683)
- `movement` MAE 0.8175 (change vs previous 0.2099)
- Movement minus forty, paired: 0.2099 (interval 0.1014 to 0.3236).
- The movement features do not beat the forty model. This target is a null.
- 2025 holdout: train 24, test 5. Secondary check. This class has less NFL exposure than earlier classes.
  - The holdout model was not fit because one side has too few receivers.
- Draft comparator, 27 receivers. Draft round is post-draft information. It is not a Combine feature.
  - `forty` MAE 0.5591
  - `forty_plus_draft` MAE 0.6044

## nfl_speed_retention

Receivers: 29. Minimum plays: 5.
- `mean` MAE 0.9850 (change vs previous n/a)
- `forty` MAE 1.0472 (change vs previous 0.0621)
- `movement` MAE 1.6218 (change vs previous 0.5747)
- Movement minus forty, paired: 0.5747 (interval 0.2095 to 0.9245).
- The movement features do not beat the forty model. This target is a null.
- 2025 holdout: train 24, test 5. Secondary check. This class has less NFL exposure than earlier classes.
  - The holdout model was not fit because one side has too few receivers.
- Draft comparator, 27 receivers. Draft round is post-draft information. It is not a Combine feature.
  - `forty` MAE 1.3810
  - `forty_plus_draft` MAE 1.5851

## nfl_separation

Receivers: 59. Minimum plays: 5.
- `mean` MAE 0.3437 (change vs previous n/a)
- `forty` MAE 0.3584 (change vs previous 0.0147)
- `movement` MAE 0.4213 (change vs previous 0.0629)
- Movement minus forty, paired: 0.0629 (interval 0.0261 to 0.1041).
- The movement features do not beat the forty model. This target is a null.
- 2025 holdout: train 45, test 14. Secondary check. This class has less NFL exposure than earlier classes.
  - holdout `mean` MAE 0.5556
  - holdout `forty` MAE 0.5488
  - holdout `movement` MAE 0.5537
- Draft comparator, 54 receivers. Draft round is post-draft information. It is not a Combine feature.
  - `forty` MAE 0.3882
  - `forty_plus_draft` MAE 0.3832
