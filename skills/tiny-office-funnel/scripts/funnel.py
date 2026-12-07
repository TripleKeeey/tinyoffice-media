#!/usr/bin/env python3
"""Tiny Office funnel math. Standard library only. Every command prints one JSON object.

  funnel.py net   --price 19 [--channel direct|discover]
      Net dollars per sale after Gumroad's fees.
  funnel.py need  --goal 100 --price 19 [--views 5000]
      Sales a day needed for the goal; with --views (views a day), the sales per
      1,000 views needed; without it, a table for several traffic levels.
  funnel.py check --views 42000 --sales 3 --days 7 --goal 100 --price 19
      Observed sales per 1,000 views with a 95% range (exact Poisson), the rate the
      goal needs at this traffic, and a verdict that separates a real gap from noise.

Fees (Gumroad help center and pricing, checked December 2026):
  direct sale (profile or own link): 10% + $0.50, plus card processing 2.9% + $0.30
  Discover sale (Gumroad's marketplace found the buyer): 30% flat, processing included
PayPal fees differ a little; treat them like card processing. Sales tax is added on
top of the price and paid by the buyer, so it never comes out of our share.
"""
import argparse
import json
import math
import sys

DIRECT_RATE, DIRECT_FIXED = 0.10, 0.50
CARD_RATE, CARD_FIXED = 0.029, 0.30
DISCOVER_RATE = 0.30
Z = 1.959964  # two-sided 95%


def net(price, channel='direct'):
    if price <= 0:
        raise ValueError('price must be positive')
    if channel == 'discover':
        return round(price * (1 - DISCOVER_RATE), 2)
    fee = price * DIRECT_RATE + DIRECT_FIXED + price * CARD_RATE + CARD_FIXED
    return round(price - fee, 2)


def _log_pmf(i, lam):
    if lam == 0:
        return 0.0 if i == 0 else -math.inf
    return -lam + i * math.log(lam) - math.lgamma(i + 1)


def poisson_cdf(k, lam):
    """P(X <= k) for X ~ Poisson(lam)."""
    if k < 0:
        return 0.0
    if lam == 0:
        return 1.0
    logs = [_log_pmf(i, lam) for i in range(int(k) + 1)]
    top = max(logs)
    return min(1.0, math.exp(top) * sum(math.exp(x - top) for x in logs))


def _solve(f, target, lo, hi):
    """Find lam in [lo, hi] with f(lam) == target, f decreasing in lam."""
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def poisson_ci(k, alpha=0.05):
    """Exact (Garwood) 95% range for a Poisson mean after observing k events."""
    hi_bound = k + 20 * math.sqrt(k + 1) + 20
    if k == 0:
        lower = 0.0
    else:
        # P(X >= k | lam) = alpha/2  <=>  P(X <= k-1 | lam) = 1 - alpha/2 (decreasing in lam)
        lower = _solve(lambda lam: poisson_cdf(k - 1, lam), 1 - alpha / 2, 0.0, hi_bound)
    upper = _solve(lambda lam: poisson_cdf(k, lam), alpha / 2, 0.0, hi_bound)
    return lower, upper


def need(goal, price, views=None, channel='direct'):
    n = net(price, channel)
    per_day = goal / n
    out = {'goal_per_day': goal, 'price': price, 'net_per_sale': n,
           'sales_per_day_needed': round(per_day, 2), 'whole_sales_per_day': math.ceil(per_day)}
    if views:
        out['views_per_day'] = views
        out['sales_per_1000_views_needed'] = round(per_day / views * 1000, 3)
    else:
        out['table'] = [{'views_per_day': v, 'sales_per_1000_views_needed': round(per_day / v * 1000, 3)}
                        for v in (1000, 5000, 10000, 25000, 50000, 100000, 250000)]
    return out


def check(views, sales, days, goal, price, channel='direct'):
    if views <= 0 or days <= 0:
        raise ValueError('views and days must be positive')
    n = net(price, channel)
    views_per_day = views / days
    need_per_day = goal / n
    spk_needed = need_per_day / views_per_day * 1000
    spk = sales / views * 1000
    lo, hi = poisson_ci(sales)
    spk_lo, spk_hi = lo / views * 1000, hi / views * 1000
    expected_at_goal = spk_needed * views / 1000
    # If we really were on target, how likely is a count this low?
    p_this_low = poisson_cdf(sales, expected_at_goal)
    if spk_hi < spk_needed:
        verdict = 'below goal: clear'
        meaning = 'Even the optimistic end of the range is under what the goal needs. Fix the weakest stage.'
    elif spk_lo > spk_needed:
        verdict = 'above goal: clear'
        meaning = 'Even the cautious end of the range beats the goal. Keep what works; grow views.'
    elif spk >= spk_needed:
        verdict = 'on track: not certain yet'
        meaning = 'The estimate meets the goal, but the range is wide. Change nothing big; collect more data.'
    else:
        verdict = 'below goal: not clear yet'
        meaning = 'The estimate is under the goal, but this could still be chance. Wait for more data before a big change.'
    out = {
        'days': days, 'views': views, 'sales': sales, 'net_per_sale': n,
        'net_revenue_est': round(sales * n, 2),
        'revenue_per_day_est': round(sales * n / days, 2),
        'sales_per_1000_views': round(spk, 3),
        'range_95': [round(spk_lo, 3), round(spk_hi, 3)],
        'sales_per_1000_views_needed': round(spk_needed, 3),
        'sales_expected_if_on_goal': round(expected_at_goal, 2),
        'chance_of_this_few_if_on_goal': round(p_this_low, 4),
        'verdict': verdict, 'meaning': meaning,
    }
    if spk > 0:
        out['views_per_day_needed_at_current_rate'] = int(math.ceil(need_per_day / spk * 1000))
    else:
        out['views_per_day_needed_at_current_rate'] = None
        out['note'] = 'No sales yet: the rate is unknown, not zero. The range shows how high it could still be.'
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('net'); a.add_argument('--price', type=float, required=True)
    a.add_argument('--channel', choices=['direct', 'discover'], default='direct')
    b = sub.add_parser('need'); b.add_argument('--goal', type=float, default=100)
    b.add_argument('--price', type=float, required=True); b.add_argument('--views', type=float)
    b.add_argument('--channel', choices=['direct', 'discover'], default='direct')
    c = sub.add_parser('check'); c.add_argument('--views', type=float, required=True)
    c.add_argument('--sales', type=int, required=True); c.add_argument('--days', type=float, default=7)
    c.add_argument('--goal', type=float, default=100); c.add_argument('--price', type=float, required=True)
    c.add_argument('--channel', choices=['direct', 'discover'], default='direct')
    args = p.parse_args(argv)
    try:
        if args.cmd == 'net':
            out = {'price': args.price, 'channel': args.channel, 'net_per_sale': net(args.price, args.channel)}
        elif args.cmd == 'need':
            out = need(args.goal, args.price, args.views, args.channel)
        else:
            if args.sales < 0:
                raise ValueError('sales cannot be negative')
            out = check(args.views, args.sales, args.days, args.goal, args.price, args.channel)
    except ValueError as e:
        print(json.dumps({'ok': False, 'error': str(e)}))
        return 1
    out = {'ok': True, **out}
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
