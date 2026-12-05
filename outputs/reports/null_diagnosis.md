# Null diagnosis

This note describes the fitted baselines. It does not change the break rule
and it does not add a model family.

## Coverage

Receivers on the model table: 106.
Receivers with all four Combine movement traits plus forty and ten-yard split: 91.
Non-null NFL peak braking / speed retention / separation: 64 / 62 / 80.
Complete enough for the movement-target models (features, both movement outcomes, at least 5 plays): 29.
Complete enough for the separation model (features, separation, at least 5 plays): 59.

| Draft year | Receivers | Median movement plays | Median separation plays |
| --- | --- | --- | --- |
| 2023 | 38 | 8.500 | 63.000 |
| 2024 | 31 | 5.000 | 25.000 |
| 2025 | 37 | 4.000 | 18.000 |

## Repeatability

Drill `DAGGER_ROUTE_LEFT`.
Median attempts per receiver: 1.000. Receivers with two or more attempts: 8 of 106.
Stable receivers with two or more stable attempts: 6 of 100.

| Trait | Players with a repeat | Median within-player SD |
| --- | --- | --- |
| `approach_speed` | 6 | 0.235 |
| `peak_braking` | 6 | 0.455 |
| `speed_retention` | 5 | 0.054 |
| `heading_change` | 6 | 0.037 |

## Trait medians

| Group | n | Receivers | approach_speed | peak_braking | speed_retention | heading_change |
| --- | --- | --- | --- | --- | --- | --- |
| `DAGGER_ROUTE_LEFT` | 106 | 100 | 6.760 | -1.198 | 1.088 | 0.401 |
| `POST` | 423 | 64 | 4.883 | -0.425 | 1.393 | 0.425 |
| `GO` | 777 | 66 | 2.224 | 1.076 | 3.691 | 0.431 |

POST is the breaking route. GO is the straight-route control.
Speed retention on GO is much higher than on the Combine drill or on POST.
GO median peak braking is positive, so that window is not a brake.
That is what a straight-route control should look like.

## Sensor check

Model features still come from x/y. A path-length gap is not itself a model feature.

- `DAGGER_ROUTE_LEFT`: any disagreement 100.0%, speed 0.0%, path 100.0%, heading 0.0%. Median speed MAE 0.052 yards/s. Median heading MAE 0.518 degrees.
- `nfl_POST`: any disagreement 0.0%, speed 0.0%, path 0.0%, heading 0.0%. Median speed MAE 0.033 yards/s. Median heading MAE 0.364 degrees.
- `nfl_GO`: any disagreement 0.0%, speed 0.0%, path 0.0%, heading 0.0%. Median speed MAE 0.037 yards/s. Median heading MAE 0.378 degrees.

## Sensitivity

No eligible alternate drill is at least 0.15 closer to POST than DAGGER_ROUTE_LEFT. Speed and heading sensor checks are not the disagreement, and path length is not a model feature, so no sensitivity model was fit.
