from krill_cli.render import local, render_balance


def test_render_handles_non_finite_quota_and_invalid_timestamp(capsys):
    data = {
        "me": {"data": {"email": "user@example.com"}},
        "credits": {"data": {"balance_usd": "inf", "welfare_balance_usd": "nan"}},
        "subscription": {"data": {"subscriptions": [{
            "plan": {"name": "Daily"},
            "quota": {
                "used_usd": "nan",
                "daily_limit_usd": "inf",
                "remaining_usd": None,
                "window_reset_at": "not-a-date",
            },
        }]}},
    }

    render_balance(data, use_color=False)
    output = capsys.readouterr().out
    assert "Daily" in output
    assert "充值余额: 0.00 USD" in output
    assert local("not-a-date") is None
