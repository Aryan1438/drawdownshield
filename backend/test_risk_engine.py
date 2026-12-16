from app.risk_engine import Account, ONE_STEP, TWO_STEP, TWO_STEP_NANO, position_size


def test_two_step_static_floor():
    a = Account(TWO_STEP, 25_000)
    a.on_balance(27_000)
    assert a.max_floor == 23_000
    assert a.daily_floor == 24_000


def test_daily_uses_higher_of_balance_equity():
    a = Account(TWO_STEP, 100_000)
    a.new_day(100_000, 102_000)
    assert a.daily_floor == 98_000


def test_one_step_trails_then_locks():
    a = Account(ONE_STEP, 100_000)
    assert a.max_floor == 94_000
    a.on_balance(105_000)
    assert a.max_floor == 99_000
    a.on_balance(110_000)
    assert a.max_floor == 100_000
    a.on_balance(101_000)
    assert a.max_floor == 100_000


def test_breach_and_shield():
    a = Account(TWO_STEP, 25_000)
    assert a.status(25_000, 24_000)["breached"]
    assert a.status(25_000, 24_500, funded=True)["shield_hit"]


def test_position_size():
    assert position_size(1000, 5, 100) == 0.5
    assert position_size(-10, 5, 100) == 0


def test_nano_25k():
    a = Account(TWO_STEP_NANO, 25_000)
    assert a.daily_floor == 24_250
    assert a.max_floor == 22_500
    assert not a.status(25_000, 24_400, funded=True)["shield_hit"]

def test_status_reports_room_above_each_floor():
    a = Account(TWO_STEP, 25_000)
    status = a.status(25_000, 24_400)
    assert status["max_room"] == 1_400    # floor 23,000
    assert status["daily_room"] == 400    # floor 24,000
    assert status["shield_room"] is None  # not funded


def test_status_reports_shield_room_for_funded_standard():
    a = Account(TWO_STEP, 25_000)
    assert a.status(25_000, 24_800, funded=True)["shield_room"] == 300
    assert a.status(25_000, 24_000, funded=True)["shield_room"] == 0
    assert Account(TWO_STEP_NANO, 25_000).status(25_000, 24_800, funded=True)["shield_room"] is None
