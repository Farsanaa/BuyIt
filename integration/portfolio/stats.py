from django.db.models import Count, Q, Sum


def work_stats(shop, *, totals=True):
    posts = shop.works.annotate(
        likes=Count('interactions', filter=Q(interactions__kind='like')),
        responses=Count('interactions', filter=Q(interactions__kind='comment',
                                                    interactions__author__is_active=True)),
    ).order_by('-pk')
    if not totals:
        return posts
    totals = posts.aggregate(posts=Count('pk'), hearts=Sum('likes', default=0),
                             comments=Sum('responses', default=0))
    return posts, totals
