"""Restaurant ratings built from customers' order reviews."""
from django.db.models import Avg, Count, FloatField, IntegerField, OuterRef, Q, Subquery

from .models import Review


def _per_restaurant(aggregate, output_field):
    return Subquery(
        Review.objects.filter(order__restaurant=OuterRef("pk"))
        .values("order__restaurant")
        .annotate(value=aggregate)
        .values("value"),
        output_field=output_field,
    )


def with_ratings(restaurants):
    """Annotate a Restaurant queryset with avg_rating and review_count.

    Subqueries (not joins) so they can't be skewed by other annotations such
    as the dish count.
    """
    return restaurants.annotate(
        avg_rating=_per_restaurant(Avg("rating"), FloatField()),
        review_count=_per_restaurant(Count("pk"), IntegerField()),
    )


def rating_summary(reviews):
    """Average, count, "would recommend" share and 5..1 star bars, in one query.

    `reviews` is a Review queryset (one restaurant's, or all of an owner's).
    """
    per_star = {f"s{n}": Count("pk", filter=Q(rating=n)) for n in range(1, 6)}
    data = reviews.aggregate(average=Avg("rating"), count=Count("pk"), **per_star)
    count = data["count"]

    def share(n):
        return round(100 * n / count) if count else 0

    return {
        "average": data["average"],
        "count": count,
        "recommend": share(data["s4"] + data["s5"]),
        "bars": [{"stars": n, "count": data[f"s{n}"], "percent": share(data[f"s{n}"])}
                 for n in (5, 4, 3, 2, 1)],
    }
