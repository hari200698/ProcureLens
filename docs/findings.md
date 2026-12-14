# What the review queue actually measures

Of 251,734 items, 176,170 have matching balances under the configured rules. The review queue contains 47,506 distinct items. These sets overlap on 152 items. Each of those 152 has a clearing signal and eight also have an early invoice signal.

## Follow one item

Open ProcureLens-Review.html and select 4507001628_00010. Values below are anonymized units, not actual euros.

| UTC date | Recorded event | Net goods | Net invoices |
|---|---|---:|---:|
| 2018-01-30 | Goods receipt | 59 | 0 |
| 2018-02-09 | Invoice receipt | 59 | 59 |
| 2018-02-10 | Another invoice receipt | 59 | 118 |
| 2018-03-29 | Clearing | 59 | 118 |
| 2018-04-26 | Clearing | 59 | 118 |
| 2018-08-20 | Invoice cancellation | 59 | 59 |

A final balance comparison misses the earlier difference. The event history identifies when a reviewer might want the underlying documents. It cannot establish that the wrong invoice was paid. Clearing events do not reduce the net invoiced amount, which measures recorded invoices less reversals.

## Interpretation limits

Among the 152 matched items flagged for review, 127 have multiple invoice receipt events and 16 have zero order value. These counts can overlap. Item-level totals cannot allocate a specific clearance to a specific invoice. Even a matched zero-value item can trigger the no-positive-coverage rule. Separate these cases before escalating any concern.

Run [review.sql](review.sql) against the completed warehouse to reproduce the cohort and example. Review changes accounts for 39,714 of the 47,506 flagged items. That group includes routine changes whose revised commitments cannot reliably be reconstructed. The queue is a workload estimate under these rules, not a count of confirmed mistakes or savings.
