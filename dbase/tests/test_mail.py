import environ
from django.core import mail
from django.core.mail import mail_admins
from django.test import SimpleTestCase, override_settings

from dbase.mail import mailers_from_config


class MailTest(SimpleTestCase):
    def convert(self, url):
        mailers = mailers_from_config(environ.Env.email_url_config(url))
        # Fails if the options are not suitable for the backend
        with override_settings(MAILERS=mailers):
            return mail.mailers["default"]

    def test_smtp(self):
        mailer = self.convert(
            "smtp+tls://user%40example.com:secret@mail.example.com:587"
        )
        self.assertEqual(
            (mailer.host, mailer.port, mailer.username, mailer.password),
            ("mail.example.com", 587, "user@example.com", "secret"),
        )
        self.assertTrue(mailer.use_tls)
        self.assertFalse(mailer.use_ssl)

    def test_smtp_without_login(self):
        mailer = self.convert("smtp://localhost")
        self.assertEqual((mailer.host, mailer.port), ("localhost", 25))
        self.assertFalse(mailer.username)

    def test_other_backends(self):
        for scheme in ["consolemail", "memorymail", "dummymail", "filemail"]:
            with self.subTest(scheme=scheme):
                self.convert(f"{scheme}:///tmp")

    @override_settings(ADMINS=["admin@example.com"])
    def test_mail_admins(self):
        mail_admins("Subject", "Message")
        self.assertEqual(mail.outbox[0].to, ["admin@example.com"])
