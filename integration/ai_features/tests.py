import json
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.core.cache import cache
from . import service

draft = dict(name='Cherry charm', description='Red cherry charm.', category=1, tags=['red'])

@override_settings(GEMINI_API_KEY='test')
class ServiceTests(TestCase):
    def setUp(self):
        cache.clear()

    @override_settings(GEMINI_API_KEY='')
    def test_missing(self):
        with self.assertRaises(service.Unavailable):
            service.suggest(1, {}, query='cake')

    @patch('google.genai.models.Models.generate_content')
    def test_sdk_and_cache(self, api):
        api.return_value.text = json.dumps(draft)
        for _ in range(2):
            self.assertEqual(service.suggest(1, {1:'Charms'}, image=b'x'), draft)
        api.assert_called_once()

    @patch('google.genai.Client')
    def test_generation_deadlines(self, client):
        for image, schema in [(None, service.Intent), (b'photo', service.Draft)]:
            service.generate('test', image, schema)
            timeout = client.call_args.kwargs['http_options'].timeout
            self.assertGreaterEqual(timeout, 10000)
            if image:
                self.assertGreater(timeout, 20000)
                self.assertLess(timeout, 75000)

    @patch('ai_features.service.generate')
    def test_failure_and_invalid(self, api):
        api.side_effect = [TimeoutError(), '{}', json.dumps(dict(draft,category=999)), 'invalid']
        for _ in range(4):
            with self.assertRaises(service.Unavailable):
                service.suggest(1, {1:'Charms'}, image=b'x')

    @patch('ai_features.service.generate', return_value=json.dumps(draft))
    def test_quota(self, api):
        for _ in range(4):
            service.suggest(1, {1:'Charms'}, image=b'x', refresh=True)
        with self.assertRaises(service.Limited):
            service.suggest(1, {1:'Charms'}, image=b'x', refresh=True)

from accounts.models import User
from products.models import Category, Product
from sellers.models import SellerProfile
from django.core.files.uploadedfile import SimpleUploadedFile
from io import BytesIO
from PIL import Image


def upload():
    out = BytesIO()
    Image.new('RGB', (32,32)).save(out, 'PNG')
    return SimpleUploadedFile('photo.png', out.getvalue(), content_type='image/png')


class Market(TestCase):
    def setUp(self):
        cache.clear()
        self.buyer = User.objects.create_user('buyer','a@example.org','Buyer','staff',password='test')
        self.owner = User.objects.create_user('owner','b@example.org','Owner','staff',password='test')
        self.seller = SellerProfile.objects.create(user=self.owner, shop_name='Store')
        self.cat = Category.objects.create(name='Charms')
        self.client.force_login(self.buyer)

    def item(self, name, price=150, **kwargs):
        p = Product.objects.create(seller=self.seller, name=name, price=price, **kwargs)
        p.categories.add(self.cat)
        return p


@override_settings(GEMINI_API_KEY='test')
class ListingTests(Market):
    def test_access(self):
        self.assertEqual(self.client.post('/listing/suggest/').status_code,403)
        self.client.logout()
        self.assertEqual(self.client.post('/listing/suggest/').status_code,302)

    def test_invalid_image(self):
        self.client.force_login(self.owner)
        for data in (b'bad', b'0'*5242881):
            self.assertEqual(self.client.post('/listing/suggest/', {
                'image':SimpleUploadedFile('x.png',data,content_type='image/png')}).status_code,400)

    @patch('ai_features.service.generate')
    def test_draft_and_publish(self, api):
        self.client.force_login(self.owner)
        api.return_value = json.dumps(dict(draft, category=self.cat.pk))
        self.assertContains(self.client.get('/add/'), 'Generate with AI')
        result = self.client.post('/listing/suggest/', {'image':upload()}).json()
        self.assertEqual(result['root'], self.cat.pk)
        self.assertIn('Not enough',result['price'])
        self.assertFalse(Product.objects.exists())
        response = self.client.post('/add/', dict(name='Edited',description='My item',stock=1,
            price='80',main_category=self.cat.pk,subcategory='',tags='Red, charm',images=upload()))
        self.assertEqual(response.status_code,302)
        self.assertEqual(Product.objects.get().search_tags.terms,'red, charm')


class SearchTests(Market):
    def test_fallback_and_budget(self):
        self.item('Crochet bag',499)
        self.item('Crochet tote',500)
        self.item('Crochet keychain',150,stock=0)
        self.item('Crochet cap',300,is_active=False)
        self.item('Crochet charm',299)
        for query in ('Crochet below ₹500', 'crochet under 500'):
            response = self.client.get('/search/',{'q':query})
            self.assertEqual(len(response.context['products']),2)
        response = self.client.get('/search/',{'q':'crochet between ₹300 and ₹499'})
        self.assertEqual([p.name for p in response.context['products']],['Crochet bag'])

    @override_settings(GEMINI_API_KEY='test')
    @patch('ai_features.service.generate')
    def test_smart_tags_and_strict_price(self,api):
        from .models import ProductTags
        ProductTags.objects.create(product=self.item('Pendant'),terms='celebration')
        self.item('Birthday charm',300)
        api.return_value=json.dumps(dict(keywords=['celebration'],tags=[],categories=[],related=[],
                                         sort='price_low',minimum=None,maximum=900))
        q = 'Find handmade birthday gifts under ₹300.'
        self.client.get('/search/',{'q':q,'preview':'1'})
        self.client.get('/search/',{'q':'contact buyer@example.org'})
        api.assert_not_called()
        result = self.client.get('/search/',{'q':q})
        self.assertTrue(result.context['smart'])
        self.assertEqual([p.name for p in result.context['products']],['Pendant'])
        api.assert_called_once()

    @override_settings(GEMINI_API_KEY='test')
    @patch('ai_features.service.generate',side_effect=TimeoutError)
    def test_offline_search(self,api):
        self.item('Cupcake')
        self.assertContains(self.client.get('/search/',{'q':'cupcake'}),'Cupcake')


from .models import Activity
from .recommendations import picks
from campus import listings
from orders.models import Order, OrderItem


class Recommendations(Market):
    def test_activity_and_controls(self):
        p = self.item('Charm',stock=2)
        self.client.get(f'/product/{p.pk}/')
        self.client.get(f'/product/{p.pk}/')
        self.client.post(f'/cart/add/{p.pk}/')
        self.client.post(f'/accounts/saved/{p.pk}/',{'save':'1'})
        self.assertCountEqual(Activity.objects.values_list('kind',flat=True),['view','cart','save'])
        self.assertContains(self.client.get('/'),'Picked for you')
        self.client.post('/recommendations/settings/',{'action':'disable'})
        self.client.get(f'/product/{self.item("New").pk}/')
        self.assertEqual(Activity.objects.count(),3)
        self.assertContains(self.client.get('/'),'Picked for you')
        self.client.post('/recommendations/settings/',{'action':'clear'})
        self.assertFalse(Activity.objects.exists())

    def test_only_shop_fallback(self):
        item = self.item('Only listing')
        self.item('Sold out',stock=0)
        rows, personal, _ = picks(self.owner,listings())
        self.assertEqual(rows,[item])
        self.assertFalse(personal)

    def test_random_fallback(self):
        for i in range(16):
            self.item(f'Item {i}')
        page = self.client.get('/')
        self.assertContains(page,'Picked for you')
        self.assertNotContains(page,'Pause personalisation')
        self.assertNotContains(page,'Clear history')
        self.assertFalse(page.context['personalised'])
        self.assertEqual(len(set(page.context['page'])),12)
        prior = self.item('Unrelated',stock=0)
        prior.categories.clear()
        Activity.objects.create(user=self.buyer,product=prior,kind='view')
        rows, personal, _ = picks(self.buyer,listings())
        self.assertFalse(personal)
        self.assertEqual(len(set(rows)),12)

    def test_rank_and_cold_start(self):
        p = self.item('Cherry charm')
        similar = self.item('Cherry pin')
        other = self.item('Book')
        other.categories.clear()
        self.item('Sold',stock=0)
        self.item('Removed',is_active=False)
        shop = SellerProfile.objects.create(user=self.buyer,shop_name='Other')
        Product.objects.create(seller=shop, name='Cherry gift',price=99)
        rows, personal, _ = picks(self.buyer,listings())
        self.assertFalse(personal)
        self.assertCountEqual(rows,[p,similar,other])
        order = Order.objects.create(buyer=self.buyer,seller=self.seller,status='delivered',total_amount=150)
        OrderItem.objects.create(order=order, product=p, product_name=p.name,price=150,quantity=1,subtotal=150)
        Activity.objects.create(user=self.buyer,product=other,kind='view')
        rows, personal, _ = picks(self.buyer,listings())
        self.assertTrue(personal)
        home = self.client.get('/')
        self.assertNotContains(home,'Pause personalisation')
        self.assertNotContains(home,'Clear history')
        self.assertLess(rows.index(similar),rows.index(other))
        self.client.post('/recommendations/settings/',{'action':'clear'})
        self.assertFalse(picks(self.buyer,listings())[1])
        self.assertTrue(Order.objects.filter(pk=order.pk).exists())


class EdgeTests(Market):
    @override_settings(GEMINI_API_KEY='mock')
    @patch('ai_features.service.generate')
    def test_private_query_and_csrf(self,api):
        from django.test import Client
        for query in ('12/01/2005', 'ADM2026CS', '98765 43210','phone 123'):
            self.client.get('/search/',{'q':query})
        api.assert_not_called()
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.owner)
        for url in ('/listing/suggest/','/recommendations/settings/'):
            self.assertEqual(c.post(url).status_code,403)

    def test_comparable_prices(self):
        from .listing import comparable_prices
        for price in [100,120,140,10000]:
            self.item('Cherry charm',price)
        self.assertIsNone(comparable_prices(self.cat.pk,'Cherry charm',[]))
        other = SellerProfile.objects.create(user=self.buyer,shop_name='Second')
        item = Product.objects.create(seller=other,name='Cherry charm',price=135)
        item.categories.add(self.cat)
        self.assertIn('₹120.00–₹140.00',comparable_prices(self.cat.pk,'Cherry charm',[]))

    def test_older_views_and_ownership(self):
        from datetime import timedelta
        from django.utils import timezone
        p = self.item('Blue sailboat')
        q = self.item('Pink notebook')
        Activity.objects.create(user=self.buyer,product=p,kind='view')
        Activity.objects.update(occurred=timezone.now()-timedelta(days=90))
        Activity.objects.create(user=self.buyer,product=q,kind='view')
        self.assertEqual(picks(self.buyer,listings())[0][0],q)
        self.assertFalse(picks(self.owner,listings())[1])
        self.assertEqual(self.client.get(f'/edit/{p.pk}/').status_code,302)

    @override_settings(GEMINI_API_KEY='test')
    @patch('ai_features.service.generate')
    def test_provider_quota(self,api):
        error = Exception('quota')
        error.code = 429
        api.side_effect = error
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post('/listing/suggest/',{'image':upload()}).status_code,429)

