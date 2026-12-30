"""One editable score per verified buyer and product, local to integration."""
import sqlite3
from contextlib import closing, contextmanager
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.urls import reverse
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from accounts.views import check_current_user_eligibility


@contextmanager
def database():
    with closing(sqlite3.connect(settings.RUNTIME / 'ratings.sqlite3', timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE IF NOT EXISTS ratings (product INTEGER, buyer INTEGER, score INTEGER, PRIMARY KEY(product,buyer))')
        db.execute('''CREATE TABLE IF NOT EXISTS reviews (
            product INTEGER, buyer INTEGER, body TEXT NOT NULL, PRIMARY KEY(product,buyer))''')
        yield db


def review_details(user, pk):
    with database() as db:
        rows = db.execute('''SELECT buyer,score,body FROM ratings LEFT JOIN reviews USING(product,buyer)
                             WHERE product=? ORDER BY ratings.rowid DESC''', (pk,)).fetchall()
    names = dict(get_user_model().objects.filter(pk__in=[r['buyer'] for r in rows],is_active=True)
                 .values_list('pk','full_name'))
    reviews = [dict(row, author=(names[row['buyer']].strip() or 'Buyer').split()[0])
               for row in rows if row['buyer'] in names]
    return {'reviews':reviews, 'can_rate':purchased(user,pk),
            'own_review':next((r for r in reviews if r['buyer']==user.pk),None),
            'rating':averages([pk]).get(pk)}


def purchased(user, pk):
    return user.orders.filter(status='delivered', items__product_id=pk).exists()


def averages(ids):
    path = settings.RUNTIME / 'ratings.sqlite3'
    if not ids or not path.exists():
        return {}
    with closing(sqlite3.connect(path)) as db:
        marks = ','.join('?' for _ in ids)
        return dict(db.execute(f'SELECT product, AVG(score) FROM ratings WHERE product IN ({marks}) GROUP BY product', ids))


@login_required(login_url='login')
@require_POST
def rate(request, pk):
    if not check_current_user_eligibility(request) or not purchased(request.user, pk):
        return HttpResponseForbidden()
    score = request.POST.get('score')
    if score not in ('1','2','3','4','5'):
        return HttpResponseBadRequest()
    body = request.POST.get('review','').strip()
    if len(body)>1200:
        return HttpResponseBadRequest('Reviews can contain up to 1,200 characters.')
    with database() as db:
        db.execute('INSERT OR REPLACE INTO ratings VALUES(?,?,?)', (pk, request.user.pk, int(score)))
        if 'review' in request.POST:
            db.execute('INSERT OR REPLACE INTO reviews VALUES(?,?,?)', (pk,request.user.pk,body))
    messages.success(request,'Your review was saved.')
    return redirect(reverse('products:product_detail',args=[pk])+'#reviews')
