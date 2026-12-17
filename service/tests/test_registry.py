"""The registry is the one place a new field is added; these keep an entry from being half-right."""

from collections import Counter

from app import registry
from app.contract import Basis, Metric
from app.text import normalise_label


def test_every_entry_is_a_contract_metric_or_a_support():
    for fig in registry.FIGURES:
        if fig.support:
            assert fig.metric is None and fig.basis is None, fig
        else:
            Metric(fig.metric), Basis(fig.basis)  # raises if not in the contract
            assert fig.section in registry.SECTION_ENTITY, fig


def test_labels_are_unique_within_a_section_and_already_normalised():
    pairs = [(f.section, label) for f in registry.FIGURES for label in f.labels]
    assert [p for p, n in Counter(pairs).items() if n > 1] == []
    assert all(normalise_label(label) == label for _, label in pairs)


def test_fund_section_can_only_produce_fund_figures():
    assert registry.SECTION_ENTITY["fund"] == "fund"
    assert {registry.SECTION_ENTITY[f.section] for f in registry.FIGURES if f.section == "fund"} == {"fund"}


def test_issue_date_is_never_the_as_of_date():
    assert registry.META["statement date"] != "as_of"
