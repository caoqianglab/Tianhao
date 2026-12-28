"""CPU-only tests of the batch calibration and its ordinal adapter."""
from io import BytesIO
import json
import unittest

import numpy as np
from PIL import Image

from tianhao import device, optics, transport


def fields():
    rng = np.random.default_rng(47)
    weights = rng.uniform([.08, .01], [.87, .13], (8, 96, 96, 2))
    data = np.rint(256 * np.exp(-weights @ optics.STAIN.T) - 1).astype('u1')
    data[:, :8] = 255
    return data


def encode(data, fmt='TIFF'):
    frames = [Image.fromarray(p) for p in data]
    buf = BytesIO()
    frames[0].save(buf, format=fmt, save_all=len(frames) > 1, append_images=frames[1:])
    return buf.getvalue()


class DeviceTest(unittest.TestCase):
    def setUp(self):
        self.rgb = fields()

    def test_channel_swap_and_permutation(self):
        stored = self.rgb.copy()
        normal = device.prepare(self.rgb)
        swap = device.prepare(self.rgb[::-1, :, :, ::-1])
        self.assertEqual((normal['order'], swap['order']), ('RGB', 'BGR'))
        self.assertGreater(normal['confidence'], .60)
        self.assertEqual(normal['gain'], 1)
        self.assertEqual(normal['raw'], normal['corrected'])
        self.assertEqual(swap['corrected'][::-1], normal['corrected'])
        self.assertNotEqual(swap['raw'], swap['corrected'])
        self.assertEqual(len(normal['columns']), 78)
        self.assertEqual(len(set(normal['columns'])), 78)
        np.testing.assert_array_equal(stored, self.rgb)
        json.dumps(swap, allow_nan=False)

    def test_inconclusive_and_manual_modes(self):
        reversed_images = self.rgb[..., ::-1]
        report = device.prepare(reversed_images[:2])
        self.assertTrue(report['warnings'])
        self.assertEqual(report['order'], 'RGB')
        forced = device.prepare(reversed_images[:2], 'bgr')
        self.assertEqual(forced['corrected'], device.prepare(self.rgb[:2])['raw'])
        for mode in ['raw', 'rgb']:
            same = device.prepare(reversed_images, mode)
            self.assertTrue(same['warnings'])
            self.assertEqual(same['corrected'], same['raw'])
        mix = device.prepare(np.concatenate([self.rgb, reversed_images]))
        self.assertTrue(mix['warnings'])
        self.assertEqual(mix['raw'], mix['corrected'])

    def test_faded_slide_gain_requires_density_and_chroma(self):
        stats = [[.2, c, .6] for c in [0., .01, .32, .33]]
        self.assertAlmostEqual(device._decision(stats, 'auto')['gain'], 2.)
        self.assertEqual(device._decision(stats, 'raw')['gain'], 1.)
        self.assertEqual(device._decision(stats[:1]*5, 'auto')['gain'], 1.)
        normal = device.prepare(self.rgb)
        index = normal['columns'].index('density_p95')
        self.assertAlmostEqual(normal['density'], np.median(np.array(normal['raw'])[:, index]))

    def test_sized_stream_and_plane_pooling(self):
        class Stream:
            def __len__(self):
                return 2

            def __iter__(self):
                yield encode(images[:3])
                yield encode(images[3:4], 'PNG')

        images = self.rgb
        data = device.prepare(Stream())
        np.testing.assert_array_equal(data['raw'], device.prepare([images[:3], images[3]])['raw'])
        parts = device.prepare(images[:4])['raw']
        self.assertEqual(data['records'][0]['used'], 3)
        np.testing.assert_allclose(data['raw'][0], np.mean(parts[:3], axis=0))
        self.assertEqual(data['raw'][1], parts[3])
        self.assertEqual(data['records'][1]['digest'], optics.pixel_id(images[3]))

    def test_preserve_row_index_and_base_alignment(self):
        blank = np.full_like(self.rgb[0], 255)
        target = [blank, self.rgb[1], np.stack([blank, self.rgb[2]])]
        x = device.prepare(self.rgb)['raw']*2
        y = list(range(4))*4
        p = np.eye(4)[:3]
        result = device.analyse(x, y, target, p)
        cal = result['calibration']
        self.assertEqual(cal['indices'], [1, 2])
        self.assertEqual([r['used'] for r in cal['records']], [0, 1, 1])
        self.assertTrue(cal['records'][2]['planesQC'][0]['reason'])
        native = transport.generalize(x, y, cal['corrected'])
        np.testing.assert_allclose(result['prob'], .5*(native+p[1:]))
        with self.assertRaises(device.InputError):
            device.analyse(x, y, target, p[:2])

    def test_input_errors(self):
        for items in ([], b'bad', [b'invalid'], [b'IIbad'], [self.rgb[0][:30]],
                      [self.rgb.astype(float)], [np.zeros_like(self.rgb)],
                      [encode(self.rgb[:, :, :, 0])], [encode([self.rgb[0]]*17)]):
            with self.assertRaises(device.InputError):
                device.prepare(items)
        with self.assertRaises(device.InputError):
            device.prepare(self.rgb, 'guess')

