import io
import unittest

import pymupdf as fitz
from PIL import Image, ImageDraw

from app import app


def fixture(pages=3, rotated=False):
    doc = fitz.open()
    for index in range(pages):
        page = doc.new_page(width=420 + index * 20, height=600)
        page.insert_text((35, 40), f'Document page {index + 1}')
        if rotated:
            page.set_rotation(90)
    data = doc.tobytes()
    doc.close()
    image = Image.new('RGBA', (300, 300))
    draw = ImageDraw.Draw(image)
    for index, color in enumerate(['red', 'green', 'blue']):
        draw.rectangle((index * 100, 0, index * 100 + 99, 299), fill=color)
    buffer = io.BytesIO()
    image.save(buffer, 'PNG')
    return data, buffer.getvalue()


class StampTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def request(self, action='stamp', pages=3, rotated=False, **options):
        pdf, seal = fixture(pages, rotated)
        return self.client.post('/api/' + action, data={
            'pdf': (io.BytesIO(pdf), 'test.pdf'),
            'seal': (io.BytesIO(seal), 'seal.png'), **options,
        })

    def test_equal_slices_and_preserved_content(self):
        response = self.request()
        self.assertEqual(response.status_code, 200)
        with fitz.open(stream=response.data, filetype='pdf') as doc:
            self.assertEqual(len(doc), 3)
            for index, page in enumerate(doc):
                self.assertIn(f'Document page {index + 1}', page.get_text())
                images = page.get_images()
                self.assertEqual(len(images), 1)
                image = Image.open(io.BytesIO(doc.extract_image(images[0][0])['image'])).convert('RGB')
                expected = [(255, 0, 0), (0, 128, 0), (0, 0, 255)][index]
                self.assertEqual(image.getpixel((image.width // 2, image.height // 2)), expected)
                rect = page.get_image_rects(images[0][0])[0]
                self.assertAlmostEqual(rect.x1, page.rect.width, places=3)
                self.assertAlmostEqual(rect.width, 40 * 72 / 25.4 / 3, places=3)

    def test_left_rotated_mixed_sizes(self):
        response = self.request(rotated=True, side='left')
        self.assertEqual(response.status_code, 200)
        with fitz.open(stream=response.data, filetype='pdf') as doc:
            for page in doc:
                self.assertEqual(page.rotation, 0)
                self.assertEqual(page.rect.width, 600)
                self.assertAlmostEqual(page.get_image_rects(page.get_images()[0][0])[0].x0, 0)
                self.assertIn('Document page', page.get_text())

    def test_preview(self):
        response = self.request('preview', page='2')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['X-Page-Count'], '3')
        self.assertEqual(Image.open(io.BytesIO(response.data)).format, 'PNG')

    def test_one_page_and_transparency(self):
        self.assertEqual(self.request(pages=1, remove_white='true', opacity='50').status_code, 200)

    def test_invalid(self):
        for options in [{'width': 'nan'}, {'side': 'top'}, {'position': '-1'}, {'width': 'abc'}]:
            self.assertEqual(self.request(**options).status_code, 400)
        self.assertEqual(self.request('preview', page='4').status_code, 400)
        self.assertEqual(self.request('preview', page='1.5').status_code, 400)
        self.assertEqual(self.client.post('/api/stamp').status_code, 400)
        self.assertEqual(self.client.post('/api/stamp', data={'pdf': (io.BytesIO(b'invalid'), 'bad.pdf'), 'seal': (io.BytesIO(fixture()[1]), 'seal.png')}).status_code, 400)

    def test_home(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        with self.client.get('/static/app.js') as response:
            self.assertEqual(response.status_code, 200)


if __name__ == '__main__':
    unittest.main()
