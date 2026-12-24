from django.test import SimpleTestCase


class CatalogTests(SimpleTestCase):
    def test_home_and_detail(self):
        home = self.client.get("/")
        self.assertContains(home, "Crochet daisies")
        self.assertContains(home, 'href="/products/5/"')
        self.assertContains(self.client.get("/products/1/"), "Mira Studio")
        self.assertEqual(self.client.get("/products/999/").status_code, 404)

    def test_search_and_filter(self):
        self.assertContains(self.client.get("/categories/"), "Art &amp; prints")
        result = self.client.get("/products/", {"q": "INK", "category": 2})
        self.assertContains(result, "Hills at dusk")
        self.assertEqual([item["pk"] for item in result.context["products"]], [2])
        empty = self.client.get("/products/", {"q": "INK", "category": 1})
        self.assertContains(empty, "No products match")

    def test_shared_storefront(self):
        for url in ("/", "/categories/", "/products/?category=8", "/products/8/"):
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertContains(page, 'class="surface"')
                self.assertContains(page, 'class="dock"')
                self.assertContains(page, 'id="cart-data"')
                self.assertIn(9, [item["id"] for item in page.context["cart_data"]])

    def test_sort(self):
        response = self.client.get("/products/", {"sort": "price_low"})
        self.assertEqual([item["price"] for item in response.context["products"]],
                         [199, 199, 249, 249, 299, 349, 349, 379, 399, 449, 499, 699])

