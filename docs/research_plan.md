# Research plan

This is the evaluation protocol for later phases. Phase 1 does not fit these models. A credible result can be positive or null. Counts in the feasibility memo come from the local audit, not from this document.

## Question

Do a wide receiver's Combine braking, speed retention, curvature, and reacceleration predict that receiver's NFL movement on a matched route family, and do they add anything to route-family-adjusted separation beyond conventional Combine tests?

Tracking coordinates are not a measure of eyes, foot placement, body lean, or cognitive route reading. The files do not justify inventing a full defense when a play shows only the tracked prospect.

## Outcomes, kept separate

1. Movement transfer. NFL turn-phase braking, exit speed, or recovery on a route family, built from x/y the same way as the Combine features.
2. Football production. `separation_at_pass_forward` on regular-season plays of that route family, if the audit says the field is populated often enough.

A model that predicts NFL deceleration has not thereby predicted separation. Report the two layers separately.

## Baselines

Fit these in order, on the same split, before any sequence model:

- Cohort or route-family mean.
- Conventional Combine measures that actually exist for the receiver: forty and ten-yard split first, three-cone and short shuttle only where they are non-null.
- A small predeclared set of movement features added to those tests.
- Draft round or overall pick, reported in a separate table as a post-draft comparator. It is not a Combine feature.

## Splits and leakage

Split by `nfl_id`. No frame, play, or route from a test receiver may appear in training. Aggregate repeated plays to the player, or to the player and route family, and keep an exposure weight.

A 2023+2024 train / 2025 test split is allowed only when `docs/next_steps.md` says the cohorts have comparable drill coverage and regular-season exposure. Otherwise use grouped cross-validation by player. Choose transforms inside the training fold.

NFL tracking, routes, snaps, and honors may define outcomes. They may not be inputs to a pre-draft prediction. College production scores and draft position stay out of the Combine-only feature set.

## What has to be true before a more complex model

The feasibility gate in the audit is 40 overlapping receivers, 40 of them with non-null separation, and a non-null rate of at least 50% on the regular-season plays of that pair. Clearing the gate means a baseline is worth fitting. It does not mean the Combine drill and the NFL route are the same shape.

Stop if the simple model does not beat the cohort mean and the conventional tests on held-out receivers, stably, with an uncertainty interval. A null is a result. Do not add a neural net to rescue it.

## Features, when that phase starts

Derive speed, braking, path length, and curvature from x/y with the functions in `src/routedna/features/kinematics.py`. Compare them to published `s`, `a`, and `dis` before trusting the published fields. Smooth inside one attempt only. Do not mark a break as the minimum speed anywhere in the whole rep; the window has to be chosen and then held fixed.

## Submission shape, later

The competition writeup is a short public notebook, not this repository. Confirm the current word limit, figure limit, and deadline on the Kaggle page before packaging anything. Do not publish raw rows or the trajectory HTML.
