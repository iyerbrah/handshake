"""Document-level findings that depend only on the text, in the contract's Flag shape."""


def instruction_like_text(citations: list[dict], quotes: list[str]) -> dict:
    quoted = " ".join(quotes)
    if len(quoted) > 240:
        quoted = quoted[:237] + "..."
    return {
        "code": "instruction_like_text",
        "metric": None,
        "severity": "warning",
        "message": (
            "The document contains text addressed to automated software. It was not followed, "
            f'and nothing in it was used as a figure. Please read it: "{quoted}"'
        ),
        "citations": citations,
        "related_fact_ids": [],
    }


def unrecognised_label(label: str, as_printed: str, citation: dict) -> dict:
    return {
        "code": "unrecognised_label",
        "metric": None,
        "severity": "warning",
        "message": (
            f'The figure {as_printed} beside "{label}" is not one the rules know, so it was not '
            "extracted. Please check whether it matters."
        ),
        "citations": [citation],
        "related_fact_ids": [],
    }


def undated_figure(metric: str, name: str, where: str, citation: dict) -> dict:
    """A figure was found at a known label but could not be dated, so it was not extracted."""
    return {
        "code": "metric_not_found",
        "metric": metric,
        "severity": "warning",
        "message": (
            f"{name} was found {where} but not extracted, because the statement's "
            "reporting date could not be found."
        ),
        "citations": [citation],
        "related_fact_ids": [],
    }


def layout_not_recognised(metric: str, name: str) -> dict:
    """No known section heading anywhere: the figure may well be printed, so don't say it isn't."""
    return {
        "code": "metric_not_found",
        "metric": metric,
        "severity": "warning",
        "message": (
            f"{name} could not be read: this document's layout was not recognised, so no figures "
            "were read from it. A person should check the document."
        ),
        "citations": [],
        "related_fact_ids": [],
    }


def not_found(metric: str, name: str) -> dict:
    return {
        "code": "metric_not_found",
        "metric": metric,
        "severity": "warning",
        "message": f"{name} was not found in this document.",
        "citations": [],
        "related_fact_ids": [],
    }
