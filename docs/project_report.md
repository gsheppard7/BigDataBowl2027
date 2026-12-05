# RouteDNA project report

This is the full record of the project. The public Big Data Bowl entry is a later cut of this document: at most 2,000 words and fewer than 10 figures, in a public Kaggle notebook. Confirm those limits on the Kaggle page before submitting. Deadline in the published timeline is January 6, 2027, 11:59 PM UTC. Raw tracking, prospect names, and trajectory HTML stay out of the public notebook.

## Question

Do a wide receiver's Combine route-movement traits predict how that same receiver moves on the matching NFL route, and do they add anything to separation beyond the forty-yard dash and the ten-yard split?

The traits are approach speed, peak braking, speed retention, and heading change. They describe the path. They are not a single route-running grade, and tracking does not measure eyes, feet, or whether the receiver read the coverage.

## Data

The competition files used here are the nine CSVs in `data/raw/`: players, combine results, combine tracking, player-play, games, career successes, and game tracking for 2023, 2024, and 2025. The cohort is `nfl_position == WR`. Regular-season plays only. Plays nullified by penalty are counted and then left out of the models. Splits are by receiver, never by frame or play.

## Coordinates

On NFL game tracking, **x runs end zone to end zone** and **y runs sideline to sideline**.

The tracking length is about 120 yards, because both 10-yard end zones are included. The width is 53.3 yards (160 feet). Observed game ranges are about x = -6 to 127 and y = -9 to 64. The extra yards are players out of bounds. `play_direction` of `right` moves the offense toward larger x. `left` moves toward smaller x. Plots that face the offense turn a left-moving play around so positive x is downfield.

Combine tracking is a different frame. There x runs about 1 to 104 and y runs about -11 to 66. A Combine plot is not a football field.

## How a trace is measured

Each trace is smoothed inside that attempt only. The break, when one is declared, is the largest heading change while the player is still moving. It is not the slowest frame. A break counts as stable only if that turn is at least 0.35 radians, about 20 degrees. Approach speed is the speed before that window. Peak braking is the most negative acceleration inside it. Speed retention is exit speed divided by approach speed. Heading change is the size of the turn.

Published speed and heading match those derived from x and y. Combine path length does not match published `dis` on the dagger drill (every comparable dagger trace disagrees on path length; median speed error is about 0.05 yards/s). Model features still come from x and y. Path length is not one of the four traits.

## First comparison: dagger versus post

Three Combine drills tied on how many receivers also ran an NFL post: `DAGGER_ROUTE_LEFT`, `GAUNTLET_DRILL`, and `SLANT_ROUTE_LEFT`. Dagger was closest to regular-season post on heading change, path ratio, and speed retention among receivers who cleared the 20-degree rule. Details are in `outputs/reports/drill_choice.md`.

That pair is not the same route. A dagger is not a post. The Combine file has no drill named POST. `POST_CORNER_ROUTE_RIGHT` is a post-corner. `GO_ROUTE_RIGHT` is the same-name go drill, and it was not the first comparison.

On the dagger pair, player-held-out ridge models (alpha 1.0, five folds by receiver) did not beat the forty. Lower error is better. Movement minus forty is positive when the movement model is worse.

| NFL target | Receivers | Mean MAE | Forty MAE | Movement MAE | Movement minus forty |
| --- | --- | --- | --- | --- | --- |
| Peak braking | 29 | 0.539 | 0.608 | 0.818 | 0.210 (0.101 to 0.324) |
| Speed retention | 29 | 0.985 | 1.047 | 1.622 | 0.575 (0.210 to 0.925) |
| Separation | 59 | 0.344 | 0.358 | 0.421 | 0.063 (0.026 to 0.104) |

The full writeup of those fits is `outputs/reports/baseline_results.md`. The movement model is worse on all three, and the intervals sit above zero.

Why that sample is thin: 106 receivers are on the dagger table, 91 have the Combine traits plus a forty and a ten-yard split, and only 29 also have five or more segmented NFL post plays for the movement targets. Median dagger attempts per receiver is 1. Only 6 of 100 receivers with a stable dagger have two stable reps. The 2025 class has fewer NFL plays than 2023 (median movement plays 4.0 versus 8.5), so the 2025 holdout is a secondary check and was too small to fit for the movement targets. Draft round, fit only as a separate comparator, did not help either.

Those dagger numbers are a real null for that pair. They are the wrong pair to submit as "route running does not transfer," because the routes do not match.

## Why post and go looked alike

The headline heading-change medians used only stable breaks. Most plays fail that rule:

| Route | Plays | Stable break | Turn under 20 degrees |
| --- | --- | --- | --- |
| GO | 6,752 | 777 | 5,215 |
| POST | 3,621 | 423 | 2,679 |

The plays that survive are the bent tail of each route, so both medians land near 24 degrees. On every non-penalty play the median turn is about 11 degrees for a post and 10 degrees for a go. The labels are not swapped. `POST` and `GO` are the `route_ran` values in the file. The filter made them look the same.

## What the field coordinates show

With the offense facing positive x, sideways movement is the largest change in y during the window.

| Window | Route | Plays | Median yards downfield | Median max yards sideways | Share more than 5 yards sideways |
| --- | --- | --- | --- | --- | --- |
| Snap to throw | GO | 5,997 | 11.0 | 3.7 | 35% |
| Snap to throw | POST | 3,102 | 14.1 | 2.5 | 21% |
| Snap to catch | GO | 4,471 | 16.7 | 5.2 | 53% |
| Snap to catch | POST | 2,316 | 18.6 | 4.5 | 44% |

A post in the route tree stems up and then breaks inside. In this tracking, through the throw and through the catch, charted posts are not more sideways than gos. Waiting until `pass_arrived` does not uncover the break, so the snap-to-throw window was left as it is. There is no matched post model. A post comparison needs a drill that is a post and a window where the path actually leaves the stem.

## Matched comparison: Combine go versus NFL go

`GO_ROUTE_RIGHT` has 104 attempts from 97 receivers. One of those receivers produces a turn of 20 degrees or more. The drill is a straight go. Requiring a stable break leaves one receiver, which cannot be modeled. That check is in `outputs/reports/matched_go.md`.

The primary go model therefore keeps every segmented trace, straight ones included. Same features, same ridge, same player folds. NFL targets are regular-season go plays.

| NFL target | Receivers | Mean MAE | Forty MAE | Movement MAE | Movement minus forty |
| --- | --- | --- | --- | --- | --- |
| Peak braking | 51 | 0.350 | 0.379 | 0.499 | 0.120 (0.019 to 0.242) |
| Speed retention | 51 | 1.512 | 1.563 | 1.794 | 0.232 (0.003 to 0.507) |
| Separation | 51 | 0.324 | 0.331 | 0.356 | 0.025 (-0.027 to 0.071) |

The cohort mean has the lowest error on all three. The forty is a little worse than the mean. The movement traits are worse than the forty for braking and speed retention, and the intervals sit above zero. For separation the movement-minus-forty interval includes zero, so the traits do not clearly help and do not clearly hurt. Under the rule used all along, movement beats the forty only when the whole interval is below zero. None of the three targets meet that rule.

The 2025 holdout (39 train, 12 test) agrees: movement is the worst of the three there too. Adding draft round to the forty does not help braking or speed retention. It lowers separation error a little (0.303 to 0.276) in the separate post-draft comparator. Draft round is not a Combine feature.

## Result

On the matched go, Combine route traits do not improve a prediction of NFL go movement or separation over the forty, and the forty itself does not beat the cohort mean. The earlier dagger-versus-post null is the same direction, on a route that was not a post. Charted NFL posts in the snap-to-throw window are not the sideways break a post diagram suggests.

## What a team should not do with this

Do not rank a receiver's route running from these four numbers. Most Combine gos are a single rep. The traits do not beat a simple average of other receivers. Do not treat the dagger model as a test of posts.

## What is left for the Kaggle submission

The analysis to submit is the matched go, with the dagger study as the path that was tried first and set aside because the routes differed. The notebook should show:

1. The question and the four traits.
2. One picture of field axes: x down the field, y sideline to sideline.
3. The table that posts are not more sideways than gos before the throw.
4. The go model table above.
5. The limits: one rep, tracking is not the eyes or the feet, and a called post in this window is mostly a stem.

This repository is the lab record. The entry is a public notebook trimmed to the word and figure cap. No neural net and no composite score.
