"""Private customization conversations. BuyIt remains the source of shop ownership."""
from datetime import timezone
import time
from django.db.models import Count, F, Max, Q
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, HttpResponseBadRequest, JsonResponse
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_http_methods
from accounts.views import check_current_user_eligibility
from products.models import Product
from messaging.models import Message


def mailbox(uid):
    # Historical messages are never visible to a different shop owner.
    return Message.objects.filter(Q(buyer_id=uid) | Q(owner_id=uid),
                                  product__seller__user_id=F('owner_id'))


def unread(user_id):
    return mailbox(user_id).filter(recipient_id=user_id, seen=False).count()


def threads_for(uid):
    grouped = mailbox(uid).values('product_id','buyer_id','owner_id').annotate(
        latest=Max('id'), pending=Count('id',filter=Q(recipient_id=uid,seen=False)))
    flags = {row['latest']:bool(row['pending']) for row in grouped}
    rows = mailbox(uid).filter(pk__in=flags).select_related('product__seller','buyer').order_by('-id')
    return [dict(item=row.product, product=row.product_id, buyer=row.buyer_id,
                 body=row.body, unread=flags[row.pk],
                 name=row.buyer.full_name if uid==row.owner_id else row.product.seller.shop_name)
            for row in rows]


def include_threads(payload, request, uid):
    version = mailbox(uid).aggregate(latest=Max('id'), seen=Count('id',filter=Q(seen=True)))
    token = f"{version['latest']}-{version['seen']}"
    if token != request.GET.get('version'):
        payload['version'] = token
        payload['threads'] = [dict(name=t['name'],item=t['item'].name,body=t['body'][:100],
            unread=t['unread'],url=reverse('conversation',args=[t['product'],t['buyer']])) for t in threads_for(uid)]


def live_state(uid):
    alerts = mailbox(uid).filter(recipient_id=uid,seen=False).values(
        'product_id','buyer_id','owner_id','product__name','buyer__full_name',
        'product__seller__shop_name').annotate(latest=Max('id'),amount=Count('id')).order_by('-latest')
    links = [dict(id=a['latest'],count=a['amount'],item=a['product__name'],
                  sender=a['product__seller__shop_name'] if a['buyer_id']==uid else a['buyer__full_name'],
                  url=reverse('conversation',args=[a['product_id'],a['buyer_id']])) for a in alerts]
    from product_comments import discussion_alerts
    from handoff.views import notices
    from portfolio.views import alerts as work_alerts
    return {'user':uid, 'works':work_alerts(uid), 'alerts':links, 'discussion':discussion_alerts(uid),'handoffs':notices(uid)}


@never_cache
@login_required(login_url='login')
def inbox(request):
    if not check_current_user_eligibility(request):
        return redirect('login')
    uid = request.user.pk
    if request.GET.get('live') == 'alerts':
        return JsonResponse(live_state(uid))
    if request.GET.get('live') == 'inbox':
        payload = live_state(uid)
        include_threads(payload,request,uid)
        return JsonResponse(payload)
    return render(request,'campus/inbox.html',{'threads':threads_for(uid)})


@never_cache
@login_required(login_url='login')
@require_http_methods(['GET','POST'])
def conversation(request, pk, buyer):
    if not check_current_user_eligibility(request):
        return redirect('login')
    item = get_object_or_404(Product.objects.select_related('seller','seller__user'),pk=pk)
    uid, owner = request.user.pk, item.seller.user_id
    if uid not in (owner,buyer) or owner == buyer:
        return HttpResponseForbidden()
    customer = get_object_or_404(get_user_model(),pk=buyer)
    thread = Message.objects.filter(product_id=pk, buyer_id=buyer, owner_id=owner)
    mode = request.GET.get('live')
    live = mode in ('chat','updates','send')
    try:
        after = int(request.GET.get('after','0')) if live else 0
        read = int(request.GET.get('read', '0'))
        if not 0 <= read < 2**63 or not 0 <= after < 2**63:
            raise ValueError
    except ValueError:
        return HttpResponseBadRequest()
    if not thread.exists() and (uid != buyer or not item.is_active or item.status=='inactive'):
        return HttpResponseForbidden()
    if request.method == 'POST':
        body = request.POST.get('body','').strip()
        if not body or len(body)>1500 or '\x00' in body:
            return HttpResponseBadRequest('Enter a message of 1 to 1,500 characters.')
        if not (customer.is_active and item.seller.is_active and item.seller.user.is_active):
            return HttpResponseForbidden()
        Message.objects.create(product=item,buyer=customer,owner_id=owner,sender=request.user,
                               recipient_id=owner if uid==buyer else buyer,body=body)
    if mode in ('updates','send'):
        # Wait only on this conversation. Recheck ownership on every wake.
        thread = mailbox(uid).filter(product_id=pk, buyer_id=buyer, owner_id=owner)
        # Only acknowledge messages the visible client has already received.
        # A disconnected long poll must never consume a new notification.
        if mode=='updates' and after:
            thread.filter(recipient_id=uid,seen=False,id__lte=after).update(seen=True)
        deadline = time.monotonic() + (9 if mode=='updates' and request.method=='GET' else 0)
        while True:
            state = thread.aggregate(latest=Max('id'), read=Max('id',filter=Q(sender_id=uid,seen=True)))
            if (state['latest'] or 0)>after or (state['read'] or 0)!=read or time.monotonic()>=deadline:
                break
            time.sleep(.45)
    rows = list(thread.filter(id__gt=after).order_by('id'))
    if mode not in ('send','updates') and any(n.recipient_id==uid and not n.seen for n in rows):
        thread.filter(recipient_id=uid,seen=False,id__lte=rows[-1].pk).update(seen=True)
    notes = [dict(id=n.pk,sender=n.sender_id,body=n.body,
                  sent=n.sent.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')) for n in rows]
    if mode in ('updates','send'):
        return JsonResponse({'user':uid,'read':state['read'] or 0,
            'notes':[dict(n,mine=n['sender']==uid) for n in notes]})
    if live:
        payload = live_state(uid)
        include_threads(payload,request,uid)
        payload['notes'] = [dict(id=n['id'],mine=n['sender']==uid,body=n['body'],sent=n['sent']) for n in notes]
        return JsonResponse(payload)
    if request.method == 'POST':
        return redirect('conversation',pk=pk,buyer=buyer)
    return render(request,'campus/conversation.html',{
        'threads':threads_for(uid),
        'item':item,'notes':notes,'contact':customer.full_name if uid==owner else item.seller.shop_name,
    })

