import unittest
from adapter import compile_plan, compile_scene


class CompilerTests(unittest.TestCase):
    def test_map_and_html_escaping(self):
        output = compile_scene('root = Page([Code("<script>"), Array(["1", "2"])])')
        self.assertIn('&lt;script&gt;', output)
        self.assertIn('<span>2</span>', output)
        self.assertIn('data-duration="6.000000"', output)

    def test_audio_timing_uses_measured_lengths(self):
        output = compile_scene('root = Page([Title("A"), Code("B")])', [1.25, 2.5])
        self.assertIn('data-start="1.250000"', output)
        self.assertIn("'#part1', {opacity:0, duration:0.2}, 1.250000", output)
        self.assertIn('data-duration="3.750000"', output)
        with self.assertRaises(ValueError):
            compile_scene('root = Page([Title("A")])', [float('nan')])

    def test_rejects_unknown_parts_and_invalid_arrays(self):
        for source in ('root = Page([Image("x")])', 'root = Page([Array([])])',
                       'root = Page([Code("ok", "extra")])'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                compile_scene(source)


if __name__ == '__main__':
    unittest.main()


class PlanTests(unittest.TestCase):
    def test_scenes_follow_measured_audio_and_sentence_cues(self):
        out = compile_plan([
            {'visual': 'root = Page([Title("A")])', 'duration': 2.0, 'cues': [0.1]},
            {'visual': 'root = Page([Code("B"), Array(["1"])])', 'duration': 3.0, 'cues': [0.1, 1.5]},
        ])
        self.assertIn('data-duration="5.000000"', out)
        self.assertIn('id="scene1" data-start="2.000000"', out)
        self.assertIn("'#s1p1', {opacity:0, y:16, duration:0.35}, 3.500", out)

    def test_fewer_cues_than_parts_spread_evenly(self):
        out = compile_plan([{'visual': 'root = Page([Title("A"), Code("B")])', 'duration': 5.0, 'cues': [0.1]}])
        self.assertIn("'#s0p1', {opacity:0, y:16, duration:0.35}, 2.000", out)

    def test_rejects_bad_duration_and_visual(self):
        with self.assertRaises(ValueError):
            compile_plan([{'visual': 'root = Page([Title("A")])', 'duration': 0}])
        with self.assertRaises(ValueError):
            compile_plan([{'visual': 'root = Page([Image("x")])', 'duration': 1}])
