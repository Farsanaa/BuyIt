"""Public listing discussion, separate from ratings and private messages."""
from contextlib import contextmanager
from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.views import check_current_user_eligibility
from products.models import Product
from ratings import database


@contextmanager
def discussion():
    with database() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, product INTEGER NOT NULL,
            shop INTEGER NOT NULL, author INTEGER NOT NULL, body TEXT NOT NULL,
            posted TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        db.execute('CREATE INDEX IF NOT EXISTS listing_comments ON comments(product,id)')
        db.execute('CREATE INDEX IF NOT EXISTS shop_comments ON comments(shop,id)')
        db.execute('''CREATE TABLE IF NOT EXISTS discussion_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, comment_id INTEGER NOT NULL,
            recipient INTEGER NOT NULL, sender INTEGER NOT NULL, reply TEXT,
            posted TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        db.execute('CREATE INDEX IF NOT EXISTS discussion_inbox ON discussion_events(recipient,id)')
        db.execute('CREATE INDEX IF NOT EXISTS discussion_thread ON discussion_events(comment_id,id)')
        yield db


def discussion_alerts(uid):
    with discussion() as db:
        rows = db.execute('''SELECT e.id,e.reply,e.sender,c.id AS parent,c.product,c.shop,c.body
            FROM discussion_events e JOIN comments c ON c.id=e.comment_id
            WHERE recipient=? AND sender!=? ORDER BY e.id DESC LIMIT 15''',(uid,uid)).fetchall()
    items = Product.objects.filter(is_active=True,seller__is_active=True).exclude(
        status='inactive').select_related('seller').in_bulk({r['product'] for r in rows})
    people = get_user_model().objects.filter(is_active=True).in_bulk({r['sender'] for r in rows})
    result = []
    for r in rows:
        item, person = items.get(r['product']), people.get(r['sender'])
        if not item or not person or item.seller_id != r['shop']:
            continue
        reply = bool(r['reply'])
        if item.seller.user_id != (person.pk if reply else uid):
            continue
        name = item.seller.shop_name if reply else (person.full_name.strip() or 'Member').split()[0]
        target = f"#reply-{r['id']}" if reply else f"#comment-{r['parent']}"
        result.append(dict(id=r['id'],sender=name,reply=reply,item=item.name,
                           preview=(r['reply'] or r['body'])[:80],
                           url=reverse('products:product_detail',args=[item.pk])+target))
    return result


def comments_for(*, product=None, shop=None):
    with discussion() as db:
        if product is not None:
            rows = db.execute('SELECT * FROM comments WHERE product=? ORDER BY id DESC',(product,)).fetchall()
        else:
            rows = db.execute('SELECT * FROM comments WHERE shop=? ORDER BY id DESC',(shop,)).fetchall()
        replies = {}
        field = 'product' if product is not None else 'shop'
        for event in db.execute(f'''SELECT e.* FROM discussion_events e JOIN comments c
                ON c.id=e.comment_id WHERE c.{field}=? AND e.reply IS NOT NULL ORDER BY e.id''',
                (product if product is not None else shop,)):
            replies.setdefault(event['comment_id'],[]).append(dict(event,
                date=datetime.fromisoformat(event['posted']).replace(tzinfo=timezone.utc)))
    if not rows:
        return []
    items = Product.objects.filter(is_active=True).exclude(status='inactive').select_related('seller').in_bulk(
        {row['product'] for row in rows})
    authors = get_user_model().objects.filter(is_active=True).in_bulk({row['author'] for row in rows})
    result = []
    for row in rows:
        item, author = items.get(row['product']), authors.get(row['author'])
        if not item or item.seller_id != row['shop'] or not author:
            continue
        owner = item.seller.user_id == author.pk
        name = item.seller.shop_name if owner else (author.full_name.strip() or 'Member').split()[0]
        result.append(dict(row, item=item, name=name, owner=owner,
                           replies=[r for r in replies.get(row['id'],[]) if r['sender']==item.seller.user_id],
                           date=datetime.fromisoformat(row['posted']).replace(tzinfo=timezone.utc)))
    return result


@login_required(login_url='login')
@require_POST
def comment(request, pk, comment_id=None):
    if not check_current_user_eligibility(request):
        return redirect('login')
    item = get_object_or_404(Product.objects.exclude(status='inactive'),pk=pk,is_active=True)
    with discussion() as db:
        if comment_id is not None:
            deleted = db.execute('DELETE FROM comments WHERE id=? AND product=? AND author=?',
                                 (comment_id,pk,request.user.pk))
            if not deleted.rowcount:
                return HttpResponseForbidden()
            db.execute('DELETE FROM discussion_events WHERE comment_id=?',(comment_id,))
        else:
            body = request.POST.get('body','').strip()
            if not body or len(body)>1000:
                return HttpResponseBadRequest('Enter a comment of 1 to 1,000 characters.')
            key = db.execute('INSERT INTO comments(product,shop,author,body) VALUES(?,?,?,?)',
                       (pk,item.seller_id,request.user.pk,body))
            if item.seller.user_id != request.user.pk:
                db.execute('INSERT INTO discussion_events(comment_id,recipient,sender) VALUES(?,?,?)',
                           (key.lastrowid,item.seller.user_id,request.user.pk))
    return redirect(reverse('products:product_detail',args=[pk])+'#comments')


@login_required(login_url='login')
@require_POST
def reply_comment(request, pk, comment_id):
    if not check_current_user_eligibility(request):
        return HttpResponseForbidden()
    item = get_object_or_404(Product.objects.exclude(status='inactive'),pk=pk,is_active=True,
                             seller__user=request.user,seller__is_active=True)
    body = request.POST.get('body','').strip()
    if not body or len(body)>1000:
        return HttpResponseBadRequest('Enter a reply of 1 to 1,000 characters.')
    with discussion() as db:
        saved = db.execute('''INSERT INTO discussion_events(comment_id,recipient,sender,reply)
            SELECT id,author,?,? FROM comments WHERE id=? AND product=? AND shop=?''',
            (request.user.pk,body,comment_id,pk,item.seller_id))
        if not saved.rowcount:
            return HttpResponseBadRequest('This comment is no longer available.')
    return redirect(reverse('seller_dashboard') + '?' + request.GET.urlencode() + f'#comment-{comment_id}')
