from django.urls import reverse
from selenium.webdriver.common.by import By

from booking.models import MaterialImage
from booking.tests.factories import MaterialFactory
from functional_tests.base import FunctionalTest
from users.tests.factories import SuperUserFactory


class CameraTest(FunctionalTest):
    def test_camera_skips_past_last_material(self):
        first, second = sorted(MaterialFactory.create_batch(2), key=lambda m: m.name)
        self.create_pre_authenticated_session(SuperUserFactory())
        self.browser.get(self.live_server_url + reverse("camera:index"))
        title = ".camera-material strong"
        names = []
        for _ in range(3):
            names.append(self.browser.find_element(By.CSS_SELECTOR, title).text)
            self.browser.find_element(By.CSS_SELECTOR, ".camera-skip button").click()
        self.assertEqual(names[0], names[2])
        self.assertNotEqual(names[0], names[1])

    def test_save_photo(self):
        first, second = sorted(MaterialFactory.create_batch(2), key=lambda m: m.name)
        self.create_pre_authenticated_session(SuperUserFactory())
        self.browser.get(self.live_server_url + reverse("camera:index"))
        title = ".camera-material strong"
        name = self.browser.find_element(By.CSS_SELECTOR, title).text
        number_of_images = MaterialImage.objects.count()

        # There is no camera, so this saves the gray picture that is shown instead
        self.browser.execute_script("document.querySelector('.camera-save').click()")
        self.wait_for(
            lambda: self.assertEqual(
                MaterialImage.objects.count(), number_of_images + 1
            )
        )
        # The next material is shown after saving
        self.wait_for(
            lambda: self.assertNotEqual(
                self.browser.find_element(By.CSS_SELECTOR, title).text, name
            )
        )
        self.assertEqual(MaterialImage.objects.latest("pk").material.name, name)
