from decimal import Decimal

import pytest

from app.money import canonical, is_printed_number, parse_printed


@pytest.mark.parametrize(
    "printed, expected",
    [
        ("5,000,000", Decimal("5000000")),
        ("(132,500)", Decimal("-132500")),
        ("(37,500)", Decimal("-37500")),
        ("-132500", Decimal("-132500")),
        ("217.5", Decimal("217.5")),
        ("3,250", Decimal("3250")),
        ("0", Decimal("0")),
        ("$1,000,000.00", Decimal("1000000")),
        ("($15,000.00)", Decimal("-15000")),
        ("$(15,000.00)", Decimal("-15000")),
        ("-$15,000.00", Decimal("-15000")),
        ("€217.50", Decimal("217.5")),
        ("£5", Decimal("5")),
    ],
)
def test_parse_printed(printed, expected):
    assert parse_printed(printed) == expected


@pytest.mark.parametrize("text", ["2.00%", "USD", "5,00,000", "1,2345", "", "(", "3,410,000 USD",
                                  "$$5", "$($5)", "5$", "$1,00,000", "($)", "US$5", "$", "$ 5", "¥5"])
def test_parse_printed_rejects_non_numbers(text):
    assert not is_printed_number(text)


def test_a_currency_symbol_does_not_change_the_canonical_amount():
    assert canonical(parse_printed("$1,000,000.00")) == "1000000"
    assert canonical(abs(parse_printed("($15,000.50)"))) == "15000.5"


def test_a_bare_year_is_a_number():
    # So "Statement date 15 October 2026" ends in a number: only the section and label
    # decide whether a number is a figure, never the number alone.
    assert is_printed_number("2026")


@pytest.mark.parametrize(
    "amount, expected",
    [
        (Decimal("3410000"), "3410000"),
        (Decimal("3410000.00"), "3410000"),
        (Decimal("217500.50"), "217500.5"),
        (Decimal("250") * 1000, "250000"),
        (Decimal("132.5") * 1000, "132500"),
        (Decimal("1E+3"), "1000"),
        (Decimal("0.000"), "0"),
        (Decimal("-0"), "0"),
    ],
)
def test_canonical_has_one_spelling(amount, expected):
    assert canonical(amount) == expected


def test_canonical_rejects_float_and_negative():
    with pytest.raises(TypeError):
        canonical(3410000.0)
    with pytest.raises(ValueError):
        canonical(Decimal("-132500"))
