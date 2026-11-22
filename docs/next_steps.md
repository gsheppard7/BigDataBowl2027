# Next steps

This note follows the feasibility audit. It does not add a result the audit did not compute.

## First hypothesis to pre-register

The highest-coverage breaking pair is DAGGER_ROUTE_LEFT × POST: 80 distinct receivers have both the Combine drill and at least one regular-season POST route, covering 3621 plays. 80 of those receivers have a non-null separation_at_pass_forward (85.6% of the overlapping regular-season plays). This meets the pre-set gate of 40 overlapping receivers, 40 receivers with separation, and a 50% non-null rate, so a later player-held-out baseline is feasible. Sharing a route word does not prove the Combine drill has the same geometry. Movement transfer and separation are separate questions; movement is the lower-risk companion outcome even when separation is populated. The same receiver and play counts also fit DAGGER_ROUTE_LEFT, GAUNTLET_DRILL, SLANT_ROUTE_LEFT. DAGGER_ROUTE_LEFT is named first because the drill name sorts first, not because its path has been matched to the route.

Vertical control to report beside it: `DAGGER_ROUTE_LEFT` × `GO` (80 overlapping receivers).

The median across drills of each drill's median attempts per player is 1.0. Repeatability has to be estimated with that in mind, not assumed from a multi-rep test.

Three-cone is non-null for 32 WR prospects and short shuttle for 38. A conventional baseline that requires both agility tests will shrink the sample. The forty and ten-yard split cover more of the cohort.

Median regular-season plays differ by more than 2x across draft years. A 2023+2024 train / 2025 test split needs an exposure check before it is treated as fair.

## What the next phase should do

1. Keep the player as the split unit. Do not split frames or plays at random.
2. On the pair above, segment approach, brake, and exit on the Combine attempt and on the matched NFL plays.
3. Compare derived x/y speed with published `s`, and path length with published `dis`, before trusting either.
4. Fit only the simple baselines from `docs/research_plan.md`: cohort mean, conventional Combine tests, then a small movement model.
5. Leave trajectory embeddings and neural nets until those baselines have a held-out result, including a null.

## Open questions

- Are x and y in yards, and do Combine drills share an origin a model can align?
- Does published `dir` match the heading derived from x/y?
- Which NFL frames mark the throw, and is separation defined the same way on targets and non-targets?
- Should penalty-nullified plays leave the outcome sample?
- Can a 2025 holdout be exposure-matched to 2023 and 2024, or should grouped cross-validation be the primary split?
- Which drill-name pairs are true aliases rather than different drills?
