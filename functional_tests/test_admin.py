from django.urls import reverse
from selenium.webdriver.common.by import By

from booking.tests.factories import CategoryFactory, MaterialFactory
from functional_tests.base import FunctionalTest
from users.tests.factories import SuperUserFactory


class AdminTest(FunctionalTest):
    def test_camera_button(self):
        # Bob is a logged in superuser
        bob = SuperUserFactory(first_name="Bob")
        self.create_pre_authenticated_session(bob)

        # Bob opens the page for the material
        self.browser.get(
            self.live_server_url + reverse("admin:booking_material_changelist")
        )

        # Bob finds a button to the camera app that has an image of a camera
        self.wait_for(
            lambda: self.assertCSSElementExists(
                "svg.fa-camera", "camera icon not loaded"
            )
        )

        # Bob clicks the button
        self.browser.find_element(By.CSS_SELECTOR, "a[href='/camera/']").click()

        # Bob sees a video (with his face)
        self.wait_for(lambda: self.assertCSSElementExists("video"))

        # Bob also sees a shutter button
        self.assertCSSElementExists("button.camera-shutter")

    def test_edit_description(self):
        image = '<img src="/media/tent.jpg" alt="Tent" width="200" height="100">'
        material = MaterialFactory(
            description=f"<p>Old tent {image}</p>",
            categories=[CategoryFactory()],
            stock_value=2,
            lendable_stock_value=1,
        )

        # Bob is a logged in superuser
        bob = SuperUserFactory(first_name="Bob")
        self.create_pre_authenticated_session(bob)

        # Bob opens the page for editing the material
        self.browser.get(
            self.live_server_url
            + reverse("admin:booking_material_change", args=[material.pk])
        )

        # Bob sees the description in a rich text editor
        self.wait_for(
            lambda: self.assertCSSElementExists(
                ".tox-tinymce iframe", "editor was not loaded"
            )
        )
        editor = self.browser.find_element(By.CSS_SELECTOR, ".tox-tinymce iframe")
        self.scroll_to(editor)
        self.browser.switch_to.frame(editor)
        body = self.browser.find_element(By.ID, "tinymce")
        self.assertIn("Old tent", body.text)

        # Bob adds some text and saves the material
        body.find_element(By.TAG_NAME, "p").click()
        body.send_keys("for four people")
        self.browser.switch_to.default_content()
        self.browser.find_element(By.NAME, "_save").click()
        self.wait_for(lambda: self.assertCSSElementExists(".messagelist .success"))

        # The text was added and the image is still there
        material.refresh_from_db()
        self.assertIn("for four people", material.description)
        self.assertInHTML(image, material.description)
