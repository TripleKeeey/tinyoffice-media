# Evidence behind the Analyst rules

Checked December 2026.

| Rule | Level | Detail | Source |
|---|---|---|---|
| Net per sale | Official | Gumroad charges 10% + $0.50 per direct sale; card processing (2.9% + $0.30) or PayPal fees come on top. Discover sales: 30% flat, processing included. | gumroad.com/help/article/66-gumroads-fees; 2026 fee guides (checkoutpage.com, sellfy.com) |
| Payout timing | Official | US: payouts on Thursday, minimum balance $100, a 7-day hold, 2 to 7 business days of processing. | gumroad.com/help/article/13-getting-paid |
| 30 days of Buffer history | Official | The free plan's insights keep 30 days. | buffer.com/pricing |
| Medians, outliers, caution with one hit | A | Social influence makes success unequal and hard to predict; quality only partly decides it (MusicLab, 14,341 people). | Salganik, Dodds and Watts 2006, Science 311:854 |
| Compare groups by ranks (Mann-Whitney U), not averages | A | A rank test asks whether one group's videos tend to beat the other's. It doesn't assume a normal distribution, and one huge value can't drag it the way it drags a mean. | Mann and Whitney 1947, Annals of Mathematical Statistics 18:50 |
| A 90% bootstrap interval for the median ratio | A | Resampling the observed videos gives an interval for a median with no formula and no normality assumption. A wide interval says "not enough data yet". | Efron 1979, Annals of Statistics 7:1 |
| At least 5 videos per group, a 1.5x gap, 2 weeks before LEARNED.md | C | Our own guard against noise, not a published threshold. Revisit after 4 weeks of data. | ours |
| 72-hour window for "sales after a post" | C | A practical attribution window, not proof of cause. | ours |
