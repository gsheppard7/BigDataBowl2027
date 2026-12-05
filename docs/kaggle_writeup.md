<!--
Delete this comment before pasting into the Kaggle Writeup editor.
Format: one Kaggle Writeup in Markdown, plus a public notebook attached.
Cap: 2,000 words and fewer than 10 tables or figures.
This draft: 1,713 words, 2 tables, 2 figures.
Most code stays in the notebook. Do not upload raw tracking or prospect names.
-->

# A Combine go does not beat the forty

## The question a scout can use

The Combine now ships 10 Hz tracking with the stopwatch. The hope is that a wide receiver's path through a route drill says more about his NFL routes than the forty-yard dash and the ten-yard split. This study tests that hope on one route and stops when the answer is no.

Do braking, speed retention, approach speed, and heading change on the Combine go predict the same receiver's regular-season gos, and do they add anything to separation at the throw beyond the forty and the ten-yard split?

Wide receivers only. Regular season only. Penalty-nullified plays are left out. Each receiver is one unit: no frame from a test receiver is used to train the model that scores him. The result is a comparison of three predictions, not a prospect ranking and not a route-running grade. Tracking is the path of a chip. It is not the eyes, the feet, or the decision to sit in a zone. A model that predicts deceleration has not predicted separation. Those outcomes are reported separately.

## What was measured

Every attempt and every NFL play is a sequence of x and y. On game tracking, x runs end zone to end zone, about 0 to 120 yards with both end zones included, and y runs sideline to sideline, about 0 to 53.3 yards. A few yards past the lines are players out of bounds. Left-moving plays are rotated so positive x stays downfield. Combine tracking is a different frame. A Combine path is not a football field and is never overlaid on an NFL play.

Speed, braking, and heading come from x and y inside one attempt, then are checked against the published sensors. Derived speed and heading match. Derived path length does not match the published step distance on several Combine drills, so path length is not a feature. The four features are:

- Approach speed: how fast the receiver is running before the chosen window, in yards per second.
- Peak braking: the hardest slowdown inside that window, in yards per second squared. A more negative number is a harder brake.
- Speed retention: speed after the window divided by speed before it.
- Heading change: the size of the turn, in radians, regardless of which way the receiver broke. Field side flips the sign, so the match uses the absolute turn.

The window is the largest heading change while the receiver is still moving, not the slowest frame. A turn of at least 0.35 radians, about 20 degrees, would count as a stable break. That filter fits a route that is supposed to cut. It does not fit a go. On the Combine go, 97 receivers produce 104 attempts and one of them clears 20 degrees. Requiring a break would throw the drill away. The go model keeps every segmented trace. The NFL window stays from the snap to the throw. Extending it to the catch does not change the geometry below, so the window was not moved after the fit.

## Same route, or the comparison is about the name

The first fit paired the Combine dagger with regular-season posts, because those receivers overlapped and the dagger's break was the closest of three drills. A dagger is not a post. The Combine file has no drill named post. The nearest name is a post-corner. It does have `GO_ROUTE_RIGHT`, and that drill is matched to plays charted as `GO`. The dagger fit is reported later as the comparison that was set aside.

## Charted posts are stems, not breaks, before the throw

A post stems up the field and breaks inside. A go stays on the stem. If the tracking showed that, posts would travel farther sideways than gos before the throw. They do not. Sideways distance is the largest change in y after the offense is faced downfield.

| Window | Route | Plays | Median yards downfield | Median max yards sideways | Share more than 5 yards sideways |
| --- | --- | --- | --- | --- | --- |
| Snap to throw | Go | 5,997 | 11.0 | 3.7 | 35% |
| Snap to throw | Post | 3,102 | 14.1 | 2.5 | 21% |
| Snap to catch | Go | 4,471 | 16.7 | 5.2 | 53% |
| Snap to catch | Post | 2,316 | 18.6 | 4.5 | 44% |

![Median sideways travel is smaller on charted posts than on gos, both before the throw and through the catch.](figures/lateral_go_vs_post.png)

Through the throw, the median post has moved 14 yards downfield and 2.5 yards off its stem. The median go is less downfield and more sideways. Through the catch the post is still not the more lateral route. There is no post model. A post comparison needs a drill that is a post and a window where the path leaves the stem.

Using only 20-degree turns made gos and posts look alike, both near 24 degrees. Most plays never get there: 5,215 gos and 2,679 posts fall short. On every non-penalty play the median turn is about 11 degrees for a post and 10 for a go. The labels are the file's own route names. The break rule created the resemblance.

## The models

Each receiver is one row. Combine values are the inputs. The NFL outcome is his median on regular-season gos, and he needs at least five of those plays. Draft round is fit only in a side table. It is known after the draft, so it is not part of the claim.

Three predictions share the same split. The cohort mean predicts each receiver with the average of the others. The forty model is a ridge regression on the forty and the ten-yard split. The movement model adds the four tracking traits. The penalty is 1.0. Evaluation is five folds grouped by receiver. The score is weighted mean absolute error, so a receiver with more plays counts more. Lower is better. Tracking beats the forty only when a 1,000-draw bootstrap interval for the paired change in absolute error lies entirely below zero. A positive change means the traits made the prediction worse. A 2025 holdout is secondary, because that class has fewer NFL snaps.

Fifty-one receivers have a Combine go, a forty, a ten-yard split, and five NFL gos.

## What the go model finds

| NFL go outcome | Receivers | Cohort mean | Forty and split | Forty plus route traits | Traits minus forty |
| --- | --- | --- | --- | --- | --- |
| Peak braking | 51 | 0.350 | 0.379 | 0.499 | 0.120 (0.019 to 0.242) |
| Speed retention | 51 | 1.512 | 1.563 | 1.794 | 0.232 (0.003 to 0.507) |
| Separation at the throw | 51 | 0.324 | 0.331 | 0.356 | 0.025 (−0.027 to 0.071) |

![Held-out error on NFL gos. The cohort mean is lowest. Adding Combine route traits raises the error.](figures/go_model_mae.png)

The average of other receivers is the best of the three. The forty is a little worse. The tracking traits are worse again for braking and speed retention, and those intervals sit above zero. For separation the interval includes zero: the traits do not clearly help or hurt, and they do not beat the forty.

A 2025 holdout, 39 receivers to train and 12 to test, ranks the models the same way. Adding draft round to the forty does not help braking or speed retention. It trims separation error from 0.303 to 0.276. Where a player was drafted carries information the chip does not, and a pre-draft model is not allowed to use it.

## The dagger fit, and why it is not the claim

The same three models were first fit on the Combine dagger and regular-season posts, using only 20-degree breaks. Twenty-nine receivers were complete for movement and 59 for separation. Movement minus forty was 0.210 for braking (0.101 to 0.324), 0.575 for speed retention (0.210 to 0.925), and 0.063 for separation (0.026 to 0.104). Traits were worse than the forty, and the intervals sit above zero. That null belongs to a dagger, not a post. Median attempts per receiver is one, and only six receivers have two stable reps. The go comparison replaced it because the routes share a name.

## What a team should do with this on Monday

Do not build a weekly route grade from these four numbers, and do not rank a board by Combine braking on a go. One attempt is the usual dose, the traits lose to the average receiver, and the forty already fails to beat that average. The use is a check. If a slide says a Combine route rep predicts NFL go separation or go movement beyond the stopwatch, ask for this comparison: same route, held-out receivers, against the forty and against the cohort mean. On this cohort it fails.

The second use is the chart. A play labeled post, from the snap to the throw, is usually a 14-yard stem with under 3 yards of sideways drift. A metric that treats those frames as a measured post cut is measuring the stem. Neither use needs a new score or a neural net.

## What this does not say

This does not say route running is invisible. It says these four summaries of one Combine go do not improve a pre-draft prediction of the matching NFL route for this cohort. College tape, coverage type, and undrafted paths are outside the test. Separation is the competition's value at the forward pass. It was not rebuilt from partial defensive tracking.

Receivers missing the forty or the ten-yard split never enter. Three-cone and short shuttle were left out because they are missing often enough to shrink the sample. The Combine go is one rep for nearly every receiver, so a trait that cannot be seen twice is not treated as a stable skill.

Code, the feature table, and the fold assignments are in the attached notebook. The decision rule was fixed before the error was computed: tracking beats the forty only when the bootstrap interval is entirely negative. It never is.
