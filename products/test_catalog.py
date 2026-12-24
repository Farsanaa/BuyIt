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
        self.assertNotContains(result, "Sunrise mug")
        empty = self.client.get("/products/", {"q": "INK", "category": 1})
        self.assertContains(empty, "No products match")

    def test_sort(self):
        response = self.client.get("/products/", {"sort": "price_low"})
        self.assertEqual([item["price"] for item in response.context["products"]],
                         [199, 249, 249, 349, 379, 399, 499])

