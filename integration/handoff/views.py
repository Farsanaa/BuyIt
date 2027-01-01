from io import BytesIO
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods
import qrcode

from accounts.views import check_current_user_eligibility
from orders.models import Order,Delivery
from payments.models import Payment
from products.models import Product
from shop_profile import academics, CHOICES, courses_for
from .models import Handoff

METHODS = {'upi':'UPI','cod':'Cash on delivery'}
ACTIVE = ('confirmed','preparing','ready_for_pickup','dispatched')


def options(values):
    return [('', 'Select'), *((value,value) for value in values)]


class CollegeForm(forms.Form):
    delivery_method = forms.ChoiceField(choices=[('college_pickup','College delivery')],initial='college_pickup')
    phone = forms.RegexField(r'^[6-9][0-9]{9}$',error_messages={'invalid':'Enter a valid 10-digit mobile number.'})
    course = forms.ChoiceField()
    semester = forms.ChoiceField(choices=options(CHOICES['semester'][1]))
    room_number = forms.CharField(max_length=50)

    def __init__(self,request,delivery):
        info = academics(request.user)
        initial = dict(course=info.get('course'),semester=info.get('semester'))
        if delivery:
            initial.update(phone=delivery.phone,course=delivery.class_name,semester=delivery.year,room_number=delivery.room_number)
        elif request.user.contact.isdigit():
            initial['phone'] = request.user.contact
        super().__init__(request.POST if request.method=='POST' else None,initial=initial)
        self.fields['course'].choices = options(courses_for(info) or CHOICES['course'][1])


def buyer_order(request,pk):
    return get_object_or_404(Order.objects.select_for_update().prefetch_related('items__product__images'),
                             pk=pk,buyer=request.user)


def detail(order):
    return redirect('orders:order_detail',pk=order.pk)


@login_required(login_url='login')
@require_http_methods(['GET','POST'])
@transaction.atomic
def checkout(request,order_id):
    order = buyer_order(request,order_id)
    if order.status!='pending' or order.payments.filter(status='success').exists():
        return detail(order)
    form = CollegeForm(request,getattr(order,'delivery',None))
    if form.is_valid():
        data = form.cleaned_data
        Delivery.objects.update_or_create(order=order,defaults=dict(delivery_method='college_pickup',
            phone=data['phone'],class_name=data['course'],year=data['semester'],
            room_number=data['room_number'],address='',pickup_location=''))
        return redirect('payments:payment',order_id=order.pk)
    return render(request,'orders/checkout.html',dict(order=order,form=form))


def place(order,method):
    if method not in METHODS:
        return 'Select UPI or cash on delivery.'
    if not order.seller.is_active or not order.seller.user.is_active or order.seller.user_id==order.buyer_id:
        return 'Choose a product from another active shop.'
    items = list(order.items.all())
    quantities = {}
    for item in items:
        quantities[item.product_id] = quantities.get(item.product_id,0)+item.quantity
    products = list(Product.objects.select_for_update().filter(pk__in=quantities).order_by('pk'))
    if not items or len(products)!=len(quantities) or sum(i.price*i.quantity for i in items)!=order.total_amount:
        return 'The order has changed. Please start again.'
    for product in products:
        if (not product.is_active or product.status!='available' or product.seller_id!=order.seller_id
                or product.stock<quantities[product.pk]):
            return f'{product.name} is no longer available in this quantity.'
    for product in products:
        product.stock -= quantities[product.pk]
        if not product.stock:
            product.status = 'out_of_stock'
        product.save(update_fields=['stock','status','updated_at'])
    payment = Payment.objects.create(order=order,payment_method=method,amount=order.total_amount,status='pending')
    Handoff.objects.create(order=order,payment=payment,seller_user_id=order.seller.user_id,buyer_id=order.buyer_id)
    order.status = 'confirmed'
    order.save(update_fields=['status','updated_at'])


@login_required(login_url='login')
@require_http_methods(['GET','POST'])
@transaction.atomic
def payment(request,order_id):
    order = buyer_order(request,order_id)
    if order.status!='pending' or hasattr(order,'handoff') or order.payments.filter(status='success').exists():
        return detail(order)
    delivery = getattr(order,'delivery',None)
    if (not delivery or delivery.delivery_method!='college_pickup' or not delivery.room_number
            or delivery.class_name not in CHOICES['course'][1] or delivery.year not in CHOICES['semester'][1]):
        return redirect('orders:checkout',order_id=order.pk)
    error = None
    if request.method=='POST':
        if not check_current_user_eligibility(request):
            return redirect('login')
        error = place(order,request.POST.get('payment_method'))
        if not error:
            messages.success(request,'Order confirmed. Your receipt and delivery QR are ready.', extra_tags='order-confirmed')
            return detail(order)
    return render(request,'payments/payment.html',dict(order=order,error=error,paying=True))


@login_required(login_url='login')
@require_POST
@transaction.atomic
def cancel(request,pk):
    order = get_object_or_404(Order.objects.select_for_update(),pk=pk,buyer=request.user)
    if order.status=='pending' and not hasattr(order,'handoff') and not order.payments.filter(status='success').exists():
        order.status='cancelled'
        order.save(update_fields=['status','updated_at'])
        messages.info(request,'Checkout cancelled.')
    return redirect('orders:my_orders')


def owned(request,pk):
    return get_object_or_404(Handoff.objects.select_related('order__seller','order__delivery','payment'),
        order_id=pk,buyer_id=request.user.pk,order__buyer=request.user)


@never_cache
@login_required(login_url='login')
def qr(request,pk):
    record = owned(request,pk)
    if record.collected or record.order.status not in ACTIVE:
        return HttpResponse(status=410)
    image = qrcode.make(record.code(),box_size=8,border=4)
    stream = BytesIO()
    image.save(stream,format='PNG')
    return HttpResponse(stream.getvalue(),content_type='image/png')


@never_cache
@login_required(login_url='login')
def receipt(request,pk):
    record = owned(request,pk)
    response = render(request,'orders/receipt.html',dict(order=record.order,record=record,
        method=METHODS[record.payment.payment_method]))
    response['Content-Disposition'] = f'attachment; filename="Stockout-{record.order.order_number}.html"'
    return response


@login_required(login_url='login')
@require_POST
@transaction.atomic
def scan(request,pk):
    if not check_current_user_eligibility(request):
        return JsonResponse({'error':'Sign in again.'},status=403)
    order = get_object_or_404(Order.objects.select_for_update(),pk=pk,seller__user=request.user,seller__is_active=True)
    record = get_object_or_404(Handoff.objects.select_for_update(),order=order,seller_user_id=request.user.pk,
                               buyer_id=order.buyer_id)
    if order.status not in ACTIVE or record.collected:
        return JsonResponse({'error':'Order already closed.'},status=409)
    code = request.POST.get('code', '')
    if code.startswith('STOCKOUT:'):
        if not constant_time_compare(record.legacy_code(), code):
            return JsonResponse({'error':'Older QR code. Ask the buyer to reopen this order on the updated app and show the new QR.'}, status=400)
    elif not constant_time_compare(record.code(), code):
        return JsonResponse({'error':'This code does not match the selected order.'},status=400)
    if request.POST.get('received')!='yes':
        return JsonResponse({'error':'Confirm that payment was received first.'},status=400)
    payment = get_object_or_404(Payment.objects.select_for_update(),pk=record.payment_id,order=order,
                                amount=order.total_amount,status='pending')
    payment.status='success'
    payment.transaction_reference='Seller confirmed · '+order.order_number
    payment.save(update_fields=['status','transaction_reference','updated_at'])
    record.collected=timezone.now()
    record.save(update_fields=['collected'])
    delivery = get_object_or_404(Delivery,order=order,delivery_method='college_pickup')
    delivery.status='delivered'
    delivery.save(update_fields=['status'])
    order.status='delivered'
    order.save(update_fields=['status','updated_at'])
    return JsonResponse({'ok':True})


def notices(uid):
    rows = Handoff.objects.filter(Q(seller_user_id=uid,order__seller__user_id=uid) |
        Q(buyer_id=uid,order__buyer_id=uid,collected__isnull=False)).select_related('order').order_by('-order__updated_at')[:12]
    result = []
    for row in rows:
        seller = row.seller_user_id==uid
        url = (reverse('seller_dashboard')+f'?order={row.order_id}#placed-{row.order_id}' if seller else
               reverse('orders:order_detail',args=[row.order_id]))
        result.append(dict(id=row.pk,delivered=bool(row.collected),number=row.order.order_number,url=url))
    return result
