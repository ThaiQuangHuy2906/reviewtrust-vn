"""Character-set containment on step-3 text, without a spam decision."""


def copy_containment(review: str, description: str) -> float:
    """Return the fraction of distinct review 5-grams present in description.

    Inputs must already be step-3 text. Do not decode HTML a second time.
    """
    review = " ".join(review.lower().split())
    description = " ".join(description.lower().split())
    if len(review) < 5:
        return 0.0
    grams = {review[i : i + 5] for i in range(len(review) - 4)}
    context = {description[i : i + 5] for i in range(len(description) - 4)}
    return len(grams & context) / len(grams)
