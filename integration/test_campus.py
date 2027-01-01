"""Run the signed-in marketplace against a disposable BuyIt database."""
import os
import secrets
import subprocess
import tempfile
import threading
from contextlib import ExitStack
from pathlib import Path

import run
os.environ['BRIDGE_DEMO'] = '1'
from django.conf import settings
from django.core.management import call_command
from django.core.servers.basehttp import ThreadedWSGIServer as WSGIServer, WSGIRequestHandler, get_internal_wsgi_application
from django.test import Client

with tempfile.TemporaryDirectory(dir=run.HERE) as tmp, ExitStack() as cleanup:
    settings.SESSION_FILE_PATH = tmp
    settings.RUNTIME = Path(tmp)
    settings.MEDIA_ROOT = Path(tmp)
    settings.BUYIT_MEDIA_URL = ''
    settings.GEMINI_API_KEY = ''
    settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': tmp + '/test.sqlite3'}}
    run.django.setup()
    from django.test import override_settings
    from handoff.models import Handoff
    sample_qr = Handoff(order_id=1, buyer_id=2, seller_user_id=3)
    with override_settings(SECRET_KEY='test-buyer'):
        code, old = sample_qr.code(), sample_qr.legacy_code()
    with override_settings(SECRET_KEY='test-seller'):
        assert old != sample_qr.legacy_code()
        assert code == sample_qr.code() and sample_qr.nonce.hex not in code
        sample_qr.order_id = 2
        assert sample_qr.code() != code
    print('Cross-server QR and order binding passed')
    from django.db import connections
    cleanup.callback(connections.close_all)
    call_command('migrate', interactive=False, verbosity=0)
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from accounts.models import User
    from orders.models import Order
    from products.models import Category, Product, ProductImage
    from sellers.models import SellerProfile
    pw = secrets.token_urlsafe(20)
    buyer = User.objects.create_user('buyer', 'one@example.com', 'Aanya Singh', 'staff', password=pw)
    owner = User.objects.create_user('maker', 'two@example.com', 'Maya', 'student', password=pw)
    from accounts.models import StudentDetails
    StudentDetails.objects.create(user=owner,date_of_birth='2004-01-01',department='CS',
        class_name='UG · BCA · 3rd sem',expected_graduation_date='2099-10-01')
    seller = SellerProfile.objects.create(user=owner, shop_name='Campus Studio')
    other = User.objects.create_user('artist', 'third@example.com', 'Zoya', 'teacher', password=pw)
    other_shop = SellerProfile.objects.create(user=other, shop_name='Art club')
    category = Category.objects.create(name='Campus collection')
    from catalog import seed_categories
    seed_categories()
    photos = run.HERE / 'fixtures'
    for name in ('strawberry', 'brownies', 'candles', 'daisy-tote'):
        product = Product.objects.create(name=name, seller=other_shop if name=='strawberry' else seller, price=129, stock=2)
        product.categories.add(category)
        photo = name + '.jpg'
        (Path(tmp) / photo).write_bytes((photos / photo).read_bytes())
        ProductImage.objects.create(product=product, image=photo)
    order = Order.objects.create(buyer=buyer, seller=seller, total_amount=129, status='ready_for_pickup')
    c = Client(HTTP_HOST='127.0.0.1')
    manager = User.objects.create_superuser('admin', 'admin@example.com', 'Shop Admin', password=pw)
    temp_user = User.objects.create_user('temp', 'temp@example.com', 'Temporary', 'staff', password=pw)
    temp_product = Product.objects.create(name='Boundary', seller=seller, price=200, stock=1)
    c.force_login(buyer)
    Product.objects.get(name='brownies').categories.add(Category.objects.get(name='Brownies'))
    html = c.get('/').content
    budget = html.split(b'id="budget"')[1].split(b'id="spotlight"')[0]
    assert b'Boundary' not in budget and b'brownies' in budget
    assert b'Next shop' in html
    c.force_login(manager)
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.test import override_settings
    upload = SimpleUploadedFile('listing.jpg', (photos/'candles.jpg').read_bytes(), 'image/jpeg')
    response = c.post('/admin/products/productimage/add/', {
        'product': temp_product.pk, 'image': upload, '_save': 'Save',
    })
    assert response.status_code == 302, response.status_code
    saved = temp_product.images.get().image
    assert b''.join(c.get(saved.url).streaming_content) == (photos/'candles.jpg').read_bytes()
    viewer = Client(HTTP_HOST='127.0.0.1')
    viewer.force_login(buyer)
    assert saved.url.encode() in viewer.get('/').content
    with override_settings(MEDIA_ROOT=Path(tmp)/'other', BUYIT_MEDIA_DIR=tmp):
        assert saved.url.encode() in viewer.get('/').content
        media_response = c.get(saved.url)
        assert media_response.status_code == 200
        media_response.close()
    with override_settings(MEDIA_ROOT=Path(tmp)/'other', BUYIT_MEDIA_URL='https://example.org/media/'):
        direct = 'https://example.org/media/' + saved.name
        assert saved.url == direct
        assert direct.encode() in viewer.get('/').content
        assert direct.encode() in viewer.get(f'/product/{temp_product.pk}/').content
        assert c.get('/media/'+saved.name).url == direct
    print('Admin image upload, storefront, shared folder and media URL passed')
    category_url = '/admin/products/category/'
    assert Category.objects.count() == 35
    root = Category.objects.get(name='Crafts')
    grouped = c.get(category_url).content
    assert f'id="new-{root.pk}"'.encode() in grouped and grouped.count(b'+ Add subcategory') == 9
    assert b'textarea' not in grouped
    assert c.post(category_url, {'name':'Paper flowers','parent':root.pk}).status_code == 302
    child = Category.objects.get(name='Paper flowers')
    product.categories.add(child)
    c.force_login(buyer)
    html = c.get('/').content
    assert b'group=Crafts&amp;sub=Paper%20flowers' in html and b'?group=Paper%20flowers' not in html
    for url in ['/?group=Crafts', '/?group=Crafts&sub=Paper%20flowers', f'/search/?category={root.pk}']:
        assert b'daisy-tote' in c.get(url).content, url
    c.force_login(manager)
    assert c.get(category_url+f'{root.pk}/delete/').status_code == 403
    assert c.post(category_url+f'{child.pk}/delete/', {'post':'yes'}).status_code == 302
    print('Category import, admin child creation, filtering and removal passed')
    for obj, path, off, on in [
        (temp_user, '/admin/accounts/user/', 'Deactivate', 'Reactivate'),
        (temp_product, '/admin/products/product/', 'Unlist', 'Relist'),
    ]:
        record = f'{path}{obj.pk}/'
        assert (record+'availability/').encode() in c.get(path).content
        assert c.get(record+'availability/').status_code == 200
        for action, enabled in [(off, False), (on, True)]:
            assert c.post(record+'availability/', {'action':action}).status_code == 302
            obj.refresh_from_db()
            assert obj.is_active == enabled
        assert c.get(record+'delete/').status_code == 200
        assert c.post(record+'delete/', {'post':'yes'}).status_code == 302
        assert not type(obj).objects.filter(pk=obj.pk).exists()
    assert c.get(f'/admin/accounts/user/{manager.pk}/delete/').status_code == 403
    assert c.post(f'/admin/accounts/user/{buyer.pk}/delete/', {'post':'yes'}).status_code == 200
    assert User.objects.filter(pk=buyer.pk).exists()
    print('Budget boundary, moderation, deletion confirmations and protected user tests passed')
    c.force_login(owner)
    cake = Category.objects.get(name='Cake')
    bakery = Category.objects.get(name='Bakers')
    data = dict(name='Test item',price='20',stock='1',description='Example',
                main_category=root.pk, subcategory=cake.pk)
    assert c.post('/add/', data).status_code == 200 and not Product.objects.filter(name='Test item').exists()
    data['main_category'] = bakery.pk
    assert c.post('/add/', data).status_code == 302
    sample = Product.objects.get(name='Test item')
    assert set(sample.categories.all()) == {cake,bakery}
    assert f'data-chosen="{cake.pk}"'.encode() in c.get(f'/edit/{sample.pk}/').content
    sample.delete()
    assert b'/sellers/my-products/' in c.get('/').content
    assert order.order_number.encode() not in c.get('/').content
    for path in ['/sellers/my-products/', '/sellers/edit-profile/', '/add/', '/edit/2/']:
        assert b'class="bar"' in c.get(path).content, path
    c.force_login(buyer)
    assert order.order_number.encode() in c.get('/').content
    assert b'/sellers/become-seller/' in c.get('/').content
    for path in ['/search/?q=brownies', '/product/1/', '/sellers/become-seller/',
                 '/orders/my-orders/', '/accounts/profile/', '/accounts/dashboard/']:
        assert c.get(path).status_code == 200, path
    assert c.post('/cart/add/1/').url == '/cart/'
    assert b'Cart, 1 item' in c.get('/').content
    assert c.post('/orders/buy-now/2/').url == '/orders/checkout/2/'
    check = Client(HTTP_HOST='127.0.0.1')
    check.force_login(manager)
    assert check.post('/admin/products/product/2/delete/', {'post':'yes'}).status_code == 200
    assert Product.objects.filter(pk=2).exists()
    assert c.post('/orders/buy-now/3/').url == '/orders/checkout/3/'
    shipping = dict(phone='9876543210',course='BCA',semester='1st sem',room_number='C-204')
    assert c.post('/orders/checkout/3/',dict(shipping,delivery_method='seller_delivery')).status_code == 200
    assert c.post('/orders/checkout/3/',dict(shipping,delivery_method='college_pickup')).url == '/payments/payment/3/'
    assert c.post('/payments/payment/3/',{'payment_method':'card'}).status_code == 200
    from payments.models import Payment
    for state in ['failed', 'success']:
        Payment.objects.create(order=order, payment_method='upi', status=state, amount=129)
        assert b'class="bar"' in c.get(f'/payments/{state}/1/').content
    from spotlight import pinned_shop
    from django.test.utils import setup_test_environment
    setup_test_environment()
    Payment.objects.create(order=order, payment_method='upi', status='success', amount=129)
    cancelled = Order.objects.create(buyer=buyer, seller=seller, total_amount=89, status='cancelled')
    Payment.objects.create(order=cancelled, payment_method='upi', status='success', amount=89)
    response = check.get('/admin/', {'days': '90', 'q': 'Aanya', 'status': 'ready_for_pickup', 'payment': 'success'})
    sales = response.context['sales']
    assert sales['count'] == 1 and sales['average'] == sales['revenue'] == 129 and len(sales['bars']) == 13
    assert list(response.context['monitor']['page']) == [order]
    Product.objects.filter(pk=3).update(stock=6)
    Product.objects.filter(pk=4).update(stock=5)
    assert check.get('/admin/').context['inventory']['count'] == 3
    assert check.get('/admin/products/product/?inventory=alerts').context['cl'].result_count == 3
    assert c.post('/admin/spotlight/', {'shop':seller.pk}).status_code == 302 and not pinned_shop()
    check.post('/admin/spotlight/', {'shop':other_shop.pk})
    assert pinned_shop() == other_shop.pk
    featured = c.get('/').content.split(b'id="spotlight"')[1]
    assert featured.index(b'Art club') < featured.index(b'Campus Studio')
    check.post('/admin/spotlight/', {'shop':'bad'})
    assert pinned_shop() == other_shop.pk
    check.post('/admin/spotlight/', {'shop':'auto'})
    assert not pinned_shop()
    print('Dashboard analytics, order filters, stock alerts and spotlight tests passed')
    from orders.models import OrderItem
    brownie = Product.objects.get(name='brownies')
    url = f'/accounts/rate/{brownie.pk}/'
    assert viewer.post(url, {'score':'5'}).status_code == 403
    purchase = Order.objects.create(buyer=buyer, seller=seller, total_amount=129, status='delivered')
    OrderItem.objects.create(order=purchase,product=brownie,product_name=brownie.name,price=129,quantity=1,subtotal=129)
    assert viewer.post(url, {'score':'6'}).status_code == 400
    assert viewer.post(url, {'score':'4'}).status_code == 302
    assert viewer.post(url, {'score':'5'}).status_code == 302
    assert '★ 5.0' in viewer.get('/').content.decode()
    assert 'Save rating' in viewer.get(f'/product/{brownie.pk}/').content.decode()
    print('Verified buyer ratings and rating updates passed')
    from django.urls import reverse
    merchant = Client(HTTP_HOST='127.0.0.1')
    merchant.force_login(owner)
    outsider = Client(HTTP_HOST='127.0.0.1')
    outsider.force_login(other)
    report = reverse('seller_dashboard')
    assert viewer.get(report).status_code == 404
    summary = merchant.get(report, {'days':7,'status':'delivered'})
    assert summary.context['sales']['revenue']==129 and summary.context['sales']['count']==1
    assert purchase in summary.context['orders'] and order not in summary.context['orders']
    assert outsider.get(report,{'seller':seller.pk}).context['sales']['count']==0
    assert order.order_number.encode() not in outsider.get(report).content
    post = reverse('post_comment',args=[brownie.pk])
    for invalid in (' ', 'a'*1001):
        assert viewer.post(post,{'body':invalid}).status_code == 400
    assert viewer.post(post,{'body':'Test <public>'}).status_code == 302
    dashboard = merchant.get(report)
    entry = dashboard.context['comments'][0]
    alerts = reverse('custom_inbox')+'?live=alerts'
    reply = reverse('reply_comment',args=[brownie.pk,entry['id']])
    assert merchant.get(alerts).json()['discussion'][0]['preview']=='Test <public>'
    assert outsider.post(reply,{'body':'Fake'}).status_code == 404
    assert merchant.post(reply,{'body':' '}).status_code == 400
    assert merchant.post(reply,{'body':'Real <answer>'}).status_code == 302
    assert viewer.get(alerts).json()['discussion'][0]['reply']
    assert outsider.get(alerts).json()['discussion']==[]
    assert b'Real &lt;answer&gt;' in viewer.get(f'/product/{brownie.pk}/').content
    assert b'Test &lt;public&gt;' in dashboard.content
    assert b'Test &lt;public&gt;' not in outsider.get(report).content
    remove = reverse('delete_comment',args=[brownie.pk,entry['id']])
    assert outsider.post(remove).status_code == 403
    assert viewer.post(remove).status_code == 302
    assert not viewer.get(alerts).json()['discussion'] and not merchant.get(alerts).json()['discussion']
    assert b'Test &lt;public&gt;' not in merchant.get(report).content
    thread = reverse('conversation',args=[brownie.pk,buyer.pk])
    inbox = reverse('custom_inbox')
    assert merchant.post(thread,{'body':'Unrequested'}).status_code == 403
    assert viewer.post(thread,{'body':'  '}).status_code == 400
    assert viewer.post(thread,{'body':'Pink icing & sprinkles, please.'}).status_code == 302
    notice = merchant.get(inbox+'?live=alerts').json()['alerts'][0]
    assert notice['url']==thread and notice['sender']==buyer.full_name and notice['item']==brownie.name
    assert outsider.get(thread+'?live=chat').status_code==403
    assert outsider.get(inbox+'?live=alerts').json()['alerts']==[]
    assert b'Pink icing &amp; sprinkles' in merchant.get(inbox).content
    assert b'Pink icing' not in outsider.get(inbox).content
    assert outsider.get(thread).status_code == outsider.post(thread,{'body':'No'}).status_code == 403
    assert merchant.post(thread,{'body':'Yes, pink works!'}).status_code == 302
    assert b'Yes, pink works!' in viewer.get(thread).content
    assert viewer.post(url,{'score':5,'review':'Great <brownies>'}).status_code == 302
    detail = outsider.get(f'/product/{brownie.pk}/').content
    assert b'Great &lt;brownies&gt;' in detail and b'Pink icing' not in detail
    assert b'candles' in detail and b'strawberry' not in detail
    print('Private messages, access checks, reviews and same-shop listings passed')
    assert outsider.post(reverse('conversation',args=[brownie.pk,other.pk]),{'body':'Can I collect tomorrow?'}).status_code == 302
    brownie.description = 'A box of four chocolate brownies with a soft centre and crisp edges. Baked to order.'
    brownie.save()
    ProductImage.objects.create(product=brownie,image='candles.jpg')
    from ratings import database
    with database() as db:
        db.execute('INSERT INTO ratings(product,buyer,score) VALUES(?,?,?)',
                   (Product.objects.get(name='candles').pk,other.pk,4))
    shop = reverse('sellers:seller_profile',args=[seller.pk])
    filtered = viewer.get(shop,{'category':Category.objects.get(name='Bakers').pk,'sort':'low'})
    assert filtered.context['shop_score']==4.5
    assert brownie in filtered.context['shop_listings']
    edit = reverse('sellers:edit_seller_profile')
    def photo(name):
        return SimpleUploadedFile(name+'.jpg',(photos/(name+'.jpg')).read_bytes(),'image/jpeg')
    details = {'shop_name':seller.shop_name,'avatar':photo('candles'),'cover':photo('brownies')}
    assert merchant.post(edit,details).status_code == 302
    before = viewer.get(shop).context['artwork']
    for k in ('avatar','cover'):
        media_response = viewer.get(before[k])
        assert media_response.status_code == 200
        media_response.close()
    assert merchant.post(edit,{'shop_name':seller.shop_name,'avatar':SimpleUploadedFile('bad.jpg',b'bad')}).status_code==200
    assert viewer.get(shop).context['artwork']==before
    assert merchant.post(edit,{'shop_name':seller.shop_name,'avatar':photo('daisy-tote')}).status_code==302
    after = viewer.get(shop).context['artwork']
    assert after['avatar']!=before['avatar'] and after['cover']==before['cover']
    school = dict(shop_name=seller.shop_name,department='CS',course='BCA',level='UG',semester='4th sem')
    assert merchant.post(edit,school).status_code==302
    assert viewer.get(shop).context['academic']['semester']=='4th sem'
    assert merchant.post(edit,{**school,'semester':'3rd sem'}).status_code==302
    profile_edit = reverse('edit_profile')
    student = dict(school, full_name=owner.full_name,contact=owner.contact)
    assert merchant.post(profile_edit,{**student,'course':'MBA'}).status_code==200
    assert merchant.post(edit,{**school,'level':'PG'}).status_code==200
    assert merchant.post(profile_edit,student).status_code==302
    student_admin = reverse('admin:accounts_studentdetails_change',args=[owner.student_details.pk])
    record = dict(student,user=owner.pk,date_of_birth='2004-01-01',expected_graduation_date='2099-10-01',semester='3rd sem')
    assert check.post(student_admin,{**record,'department':'Physics'}).status_code==200
    assert check.post(student_admin,record).status_code==302
    assert viewer.get(shop).context['academic']['semester']=='3rd sem'
    assert merchant.get(reverse('profile')).context['sold_products'][0].units_sold==1
    import json
    from unittest.mock import patch
    settings.GEMINI_API_KEY = 'mock-only'
    def mock_generate(prompt, image, schema):
        if schema.__name__ == 'WorkDraft':
            assert image and 'portfolio' in prompt
            return json.dumps(dict(name='Daisy tote', description='A tote with a white daisy.'))
        if image:
            return json.dumps(dict(name='Pink bouquet', description='A pink bouquet.', tags=['flowers'],
                                   category=Category.objects.get(name='Crafts').pk))
        return json.dumps(dict(keywords=['brownies'],related=[],tags=[],categories=[],
                               minimum=None,maximum=None,sort='relevance'))
    cleanup.enter_context(patch('ai_features.service.generate',side_effect=mock_generate))
    with WSGIServer(('127.0.0.1', 0), WSGIRequestHandler) as server:
        server.set_app(StaticFilesHandler(get_internal_wsgi_application()))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            script = 'check-handoff.cjs' if os.environ.get('HANDOFF_ONLY') else 'check-campus.cjs'
            if os.environ.get('PROFILE_ONLY'):
                script = 'check-edit-profile.cjs'
            if os.environ.get('WORKS_ONLY'):
                script = 'check-works.cjs'
            subprocess.run(['node', str(run.HERE / script)], check=True,
                           env={**os.environ, 'TEST_PW': pw, 'PORT': str(server.server_port)})
        finally:
            server.shutdown()
