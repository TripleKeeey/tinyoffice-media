#!/usr/bin/env python3
"""TinyOfficeLab funnel math. Standard library only. Every command prints one JSON object.

  funnel.py net   --price 19 [--channel direct|discover]
      Net dollars per sale after Gumroad's fees.
  funnel.py need  --goal 100 --price 19 [--views 5000]
      Sales a day needed for the goal; with --views (views a day), the sales per
      1,000 views needed; without it, a table for several traffic levels.
  funnel.py check --views 42000 --sales 3 --days 7 --goal 100 --price 19
      Observed sales per 1,000 views with a 95% range (exact Poisson), the rate the
      goal needs at this traffic, and a verdict that separates a real gap from noise.
  funnel.py margin --price 19 --sales 40 --days 7 --fixed-month 100 [--discover-sales 2] [--target 300]
      Business math for a period: revenue, Gumroad and card fees, the period's share of
      fixed costs (the Claude plan), profit, margin and markup against the target, the
      sales the target needs, and the lowest price that can still reach it.

Margin = profit / revenue (never above 100%). Markup = profit / all costs. A 300% markup
(profit three times the costs) is the same as a 75% margin.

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


def per_sale_cost(price, channel='direct'):
    """Variable cost of one sale: Gumroad's cut plus card processing (Discover: 30% flat)."""
    if channel == 'discover':
        return price * DISCOVER_RATE
    return price * (DIRECT_RATE + CARD_RATE) + DIRECT_FIXED + CARD_FIXED


def margin(price, sales, days, fixed_month, discover_sales=0, target_pct=300.0):
    if price <= 0 or days <= 0 or fixed_month < 0:
        raise ValueError('price and days must be positive, fixed costs not negative')
    if sales < 0 or discover_sales < 0 or discover_sales > sales:
        raise ValueError('sales must be >= discover sales >= 0')
    m = target_pct / 100
    fixed = fixed_month * days / 30.4375
    v = per_sale_cost(price)
    revenue = sales * price
    variable = (sales - discover_sales) * v + discover_sales * per_sale_cost(price, 'discover')
    costs = variable + fixed
    profit = revenue - costs
    denom = price - (1 + m) * v
    need = (1 + m) * fixed / denom if denom > 0 else None
    rate = DIRECT_RATE + CARD_RATE
    floor = (1 + m) * (DIRECT_FIXED + CARD_FIXED) / (1 - (1 + m) * rate) if (1 + m) * rate < 1 else None
    out = {
        'days': days, 'price': price, 'sales': sales, 'discover_sales': discover_sales,
        'revenue': round(revenue, 2), 'fees': round(variable, 2), 'fixed_costs': round(fixed, 2),
        'costs': round(costs, 2), 'profit': round(profit, 2),
        'margin_pct': round(profit / revenue * 100, 1) if revenue > 0 else None,
        'markup_pct': round(profit / costs * 100, 1) if costs > 0 else None,
        'target_markup_pct': target_pct,
        'target_as_margin_pct': round(m / (1 + m) * 100, 1),
        'sales_needed_for_target': math.ceil(need - 1e-9) if need is not None else None,
        'sales_per_day_needed_for_target': round(need / days, 2) if need is not None else None,
        'markup_per_direct_sale_pct': round((price - v) / v * 100, 1),
        'markup_per_discover_sale_pct': round((1 - DISCOVER_RATE) / DISCOVER_RATE * 100, 1),
        'lowest_price_for_target': round(floor, 2) if floor is not None else None,
    }
    if out['markup_pct'] is None:
        out['verdict'] = 'no costs and no sales in this period'
    elif out['markup_pct'] >= target_pct:
        out['verdict'] = 'at or above target'
    elif need is None:
        out['verdict'] = 'below target: impossible at this price, raise the price'
    else:
        out['verdict'] = f"below target: needs {out['sales_needed_for_target']} sales in {days:g} days"
    return out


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
    d = sub.add_parser('margin'); d.add_argument('--price', type=float, required=True)
    d.add_argument('--sales', type=int, required=True); d.add_argument('--days', type=float, default=30.4375)
    d.add_argument('--fixed-month', type=float, required=True, help='monthly fixed costs, e.g. the Claude plan')
    d.add_argument('--discover-sales', type=int, default=0); d.add_argument('--target', type=float, default=300.0,
                   help='target markup in percent (300 = profit three times the costs)')
    args = p.parse_args(argv)
    for name, val in vars(args).items():
        if isinstance(val, float) and not math.isfinite(val):
            print(json.dumps({'ok': False, 'error': f'{name} must be a finite number'}))
            return 1
    try:
        if args.cmd == 'net':
            out = {'price': args.price, 'channel': args.channel, 'net_per_sale': net(args.price, args.channel)}
        elif args.cmd == 'need':
            out = need(args.goal, args.price, args.views, args.channel)
        elif args.cmd == 'margin':
            out = margin(args.price, args.sales, args.days, args.fixed_month, args.discover_sales, args.target)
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
