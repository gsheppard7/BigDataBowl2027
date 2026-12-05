# Writeup outline

Cut from `docs/project_report.md`. Confirm the Kaggle cap before packaging: secondary summaries say at most 2,000 words, fewer than 10 figures, a public notebook, deadline 2027-01-06 23:59 UTC. The official page was rate-limited when those limits were checked.

Do not publish raw rows, prospect names, or trajectory HTML.

## Question

Do Combine go-route traits predict the same receiver's NFL go movement and separation beyond the forty and the ten-yard split?

## What to show

1. x is end zone to end zone. y is sideline to sideline. Combine coordinates are a drill frame.
2. Posts in this file are not more sideways than gos before the throw. A dagger-versus-post model was fit first and set aside because those are different routes.
3. `GO_ROUTE_RIGHT` versus NFL `GO`, every segmented trace. Cohort mean beats the forty. Movement traits do not beat the forty. One receiver on the Combine go clears a 20-degree break, so a break rule does not describe this drill.
4. Limits: one rep, tracking is not eyes or feet, and a called post here is mostly a stem through the catch.

## Figures

1. Trait definitions in one sentence each, not a score.
2. The sideways-yards table for go and post.
3. The go model error table.

Stop there unless the draft still has room under the cap.
