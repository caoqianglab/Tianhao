"""The browser upload protocol must preserve file order and optical measurements."""
import io
import unittest
from pathlib import Path
from PIL import Image

from tianhao import device, server
from tianhao.optics import InputError


def word(i):
    return i.to_bytes(4, 'big')


def frame(items):
    return word(len(items)) + b''.join(word(len(b)) + b for b in items)


def receive(b, mode='auto', size=None):
    return server.prepare_batch(io.BytesIO(b), len(b) if size is None else size, 'mode='+mode)


class BatchUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = Path(__file__).resolve().parents[1] / 'tianhao' / 'assets' / 'examples'
        frames = []
        for i in range(1, 6):
            with Image.open(paths / f'field-{i:02d}.png') as image:
                frames.append(image.convert('RGB').resize((144, 144)))
        stack, blank, png = io.BytesIO(), io.BytesIO(), io.BytesIO()
        frames[0].save(stack, format='TIFF', save_all=True, append_images=frames[1:])
        frames[1].save(png, format='PNG')
        Image.new('RGB', (96, 96), 'white').save(blank, format='PNG')
        cls.images = [stack.getvalue(), blank.getvalue(), png.getvalue()]

    def test_upload_matches_native_batch(self):
        for mode in ('auto', 'raw', 'rgb', 'bgr'):
            with self.subTest(mode=mode):
                answer = receive(frame(self.images), mode)
                self.assertEqual(answer, device.prepare(self.images, mode))
                self.assertEqual(answer['indices'], [0, 2])
                self.assertEqual(answer['records'][0]['planes'], 5)
                self.assertEqual(len(answer['columns']), 78)

    def test_truncated_empty_and_trailing_uploads(self):
        b = frame([self.images[-1]])
        for bad in (b'', word(0), word(3001), word(1)+word(0),
                    word(1)+word(24*1024**2+1), b[:-1], b+b'!'):
            with self.assertRaises(InputError):
                receive(bad)
        with self.assertRaises(InputError):
            receive(b[:-1], size=len(b))

    def test_unknown_mode_or_bad_pixels(self):
        with self.assertRaises(InputError):
            receive(frame(self.images), 'manual')
        with self.assertRaises(InputError):
            receive(frame([b'invalid']))
