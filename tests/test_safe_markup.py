import unittest

from safe_markup import escape_html, is_web_url


class SafeMarkupTests(unittest.TestCase):
    def test_escapes_html_text_and_quotes(self):
        self.assertEqual(escape_html('<img src=x onerror="1">'), '&lt;img src=x onerror=&quot;1&quot;&gt;')

    def test_accepts_only_http_and_https_links(self):
        self.assertTrue(is_web_url('https://example.com/jobs'))
        self.assertTrue(is_web_url('http://example.com/jobs'))
        self.assertFalse(is_web_url('javascript:alert(1)'))
        self.assertFalse(is_web_url('//example.com/jobs'))
        self.assertFalse(is_web_url('not a url'))


if __name__ == '__main__':
    unittest.main()
