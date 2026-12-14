import datetime
import math
import os
import sys


def fnum(value):
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return 0.0
    return number if math.isfinite(number) else 0.0


def local(iso):
    if not iso:
        return None
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
    except (AttributeError, ValueError):
        return None


def colorize(enable):
    if not enable:
        return {"green": "", "yellow": "", "red": "", "dim": "", "reset": ""}
    return {
        "green": "\033[32m", "yellow": "\033[33m", "red": "\033[31m",
        "dim": "\033[2m", "reset": "\033[0m",
    }


def bar(used, limit, c, width=20):
    pct = used / limit if limit > 0 else 0
    filled = min(width, round(pct * width))
    rem_frac = max(0.0, 1 - pct)
    body = "█" * filled + "░" * (width - filled)
    body_color = c["green"] if rem_frac > 0.5 else (c["yellow"] if rem_frac > 0.1 else c["red"])
    return body_color + body + c["reset"]


def render_balance(data, use_color=True):
    c = colorize(use_color and sys.stdout.isatty() and not os.environ.get("NO_COLOR"))
    me = data["me"]["data"]
    email = me.get("email") or me.get("nickname") or "?"
    print(c["dim"] + email + c["reset"])
    subs = data["subscription"]["data"].get("subscriptions") or []
    if not subs:
        print("(no active subscription)")
    for i, s in enumerate(subs):
        q = s.get("quota") or {}
        used = fnum(q.get("used_usd"))
        limit = fnum(q.get("daily_limit_usd"))
        remain = fnum(q.get("remaining_usd"))
        tag = "" if len(subs) == 1 else "[%d/%d] " % (i + 1, len(subs))
        plan = (s.get("plan") or {}).get("name") or "?"
        pct = used / limit * 100 if limit else 0
        line = "%s%s  %s %6.2f/%6.2f 剩 %7.2f (%3.0f%%)" % (
            tag, plan, bar(used, limit, c), used, limit, remain, pct)
        reset = local(q.get("window_reset_at"))
        if reset:
            line += "  重置 %s" % f"{reset:%m-%d %H:%M}"
        print(line)
        extra = []
        end = local(s.get("subscription_end_at"))
        if end:
            extra.append("有效期至 %s" % f"{end:%Y-%m-%d}")
        tot = fnum(s.get("total_remaining_usd"))
        if tot:
            extra.append("总额度剩 %.2f" % tot)
        if extra:
            print(c["dim"] + "  " + " · ".join(extra) + c["reset"])
    credit = fnum(data["credits"]["data"].get("balance_usd"))
    welfare = fnum(data["credits"]["data"].get("welfare_balance_usd"))
    print("充值余额: %.2f USD%s" % (credit, ("  福利金 %.2f" % welfare) if welfare else ""))
