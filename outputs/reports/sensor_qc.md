# Sensor check

Published dir is converted as if 0 degrees points along +y and angles increase clockwise. That convention is inferred.

Model features still come from x/y. A poor match is reported, not used as a reason to skip the comparison.

A comparable trace disagrees when the median speed error, the path-length
gap, or the converted heading error crosses the threshold in `config/experiment.yaml`.

## DAGGER_ROUTE_LEFT

- Traces: 114. Comparable: 114.
- Share that disagree on any check: 100.0% (114 traces).
- Speed disagreements: 0.0%.
- Path-length disagreements: 100.0%.
- Heading disagreements: 0.0%.
- Median speed MAE: 0.052 yards/s.
- Median path relative error: 0.365.
- Median heading MAE after conversion: 0.518 degrees.
- Median heading MAE without the inferred conversion: 117.496 degrees.

## GAUNTLET_DRILL

- Traces: 198. Comparable: 198.
- Share that disagree on any check: 53.5% (106 traces).
- Speed disagreements: 0.0%.
- Path-length disagreements: 53.5%.
- Heading disagreements: 0.0%.
- Median speed MAE: 0.049 yards/s.
- Median path relative error: 0.252.
- Median heading MAE after conversion: 0.424 degrees.
- Median heading MAE without the inferred conversion: 90.342 degrees.

## SLANT_ROUTE_LEFT

- Traces: 109. Comparable: 109.
- Share that disagree on any check: 100.0% (109 traces).
- Speed disagreements: 0.0%.
- Path-length disagreements: 100.0%.
- Heading disagreements: 0.0%.
- Median speed MAE: 0.053 yards/s.
- Median path relative error: 0.448.
- Median heading MAE after conversion: 0.652 degrees.
- Median heading MAE without the inferred conversion: 133.155 degrees.

## nfl_POST

- Traces: 198. Comparable: 198.
- Share that disagree on any check: 0.0% (0 traces).
- Speed disagreements: 0.0%.
- Path-length disagreements: 0.0%.
- Heading disagreements: 0.0%.
- Median speed MAE: 0.033 yards/s.
- Median path relative error: 0.001.
- Median heading MAE after conversion: 0.364 degrees.
- Median heading MAE without the inferred conversion: 94.260 degrees.

## nfl_GO

- Traces: 198. Comparable: 198.
- Share that disagree on any check: 0.0% (0 traces).
- Speed disagreements: 0.0%.
- Path-length disagreements: 0.0%.
- Heading disagreements: 0.0%.
- Median speed MAE: 0.037 yards/s.
- Median path relative error: 0.001.
- Median heading MAE after conversion: 0.378 degrees.
- Median heading MAE without the inferred conversion: 81.766 degrees.
