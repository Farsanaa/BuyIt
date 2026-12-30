from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from orders.models import Order, Delivery
from sellers.models import SellerProfile
from .models import Product, Category


@override_settings(GEMINI_API_KEY="")
class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(user_id="maker", full_name="Mira",
                                       contact="maker@example.com", user_type="staff")
        cls.shop = SellerProfile.objects.create(user=cls.user, shop_name="Mira Studio")
        cls.art = Category.objects.create(name="Art & prints")
        cls.print = Product.objects.create(name="Hills at dusk", seller=cls.shop,
                                           price=249, description="Ink")
        cls.print.categories.add(cls.art)
        Product.objects.create(name="Crochet daisies", seller=cls.shop, price=199)
        Product.objects.create(name="Hidden", seller=cls.shop, price=10, is_active=False)

    def setUp(self):
        self.buyer = User.objects.create(user_id="buyer", full_name="Buyer",
            contact="buyer@example.com", user_type="staff")
        self.client.force_login(self.buyer)

    def test_public_explore(self):
        self.client.logout()
        self.assertIn(b"Stockout!", b"".join(self.client.get("/").streaming_content))
        self.assertEqual(self.client.get("/products/").status_code,302)

    def test_legacy_nesting(self):
        parent = Category.objects.create(name="Bakers")
        child = Category.objects.create(name="Brownies")
        from catalog import category_tree
        tree = category_tree()
        self.assertNotIn(child.pk,tree)
        self.assertIn(child,tree[parent.pk][1])
        child.refresh_from_db()
        self.assertIsNone(child.parent_id)

    def test_home_and_detail(self):
        home = self.client.get("/")
        self.assertContains(home, "Crochet daisies")
        url = reverse("products:product_detail", args=[self.print.pk])
        self.assertContains(home, f'href="{url}"')
        self.assertContains(self.client.get(url), "Mira Studio")
        self.assertEqual(self.client.get("/product/999/").status_code, 404)

    def test_search_and_filter(self):
        self.assertContains(self.client.get("/categories/"), "Art &amp; prints")
        result = self.client.get("/products/", {"q": "INK", "category": self.art.pk})
        self.assertEqual(list(result.context["products"]), [self.print])
        self.assertFalse(self.client.get("/products/?q=absent").context["products"])
        for bad in ("abc", "-1", "9" * 100):
            self.assertIsNone(self.client.get("/products/", {"category": bad}).context["selected_category"])

    def test_shared_storefront(self):
        for url in ("/", "/categories/", "/products/", f"/product/{self.print.pk}/"):
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertTemplateUsed(page, "campus/base.html")
                self.assertNotContains(page, 'class="dock"')
                self.assertNotContains(page, "Hidden")

    def test_sort(self):
        response = self.client.get("/products/?sort=price_low")
        self.assertEqual([item.price for item in response.context["products"]], [199, 249])

    def test_authenticated_home_and_cart(self):
        self.assertContains(self.client.get("/"), "Picked for you")
        self.assertContains(self.client.post(f"/cart/add/{self.print.pk}/", follow=True),
                            self.print.name)

    def test_invalid_image_is_rejected_before_storage(self):
        self.client.force_login(self.user)
        result = self.client.post("/add/", dict(
            name="Invalid", description="Example", stock=1, price=10, categories=self.art.pk,
            images=SimpleUploadedFile("bad.png", b"not an image")))
        self.assertTrue(result.context["form"].non_field_errors())
        self.assertFalse(Product.objects.filter(name="Invalid").exists())

    @override_settings(DEMO=False, RAZORPAY_KEY_ID="")
    def test_live_payment_cannot_be_self_confirmed(self):
        order = Order.objects.create(buyer=self.user, seller=self.shop, total_amount=249)
        Delivery.objects.create(order=order, delivery_method="college_pickup", phone="123")
        self.client.force_login(self.user)
        response = self.client.post(f"/payments/payment/{order.pk}/", {"action": "success"})
        self.assertEqual(response.status_code, 503)
        self.assertFalse(order.payments.exists())
