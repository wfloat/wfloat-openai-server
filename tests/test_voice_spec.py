import unittest

from wfloat_openai_server.core import parse_voice_spec


class ParseVoiceSpecTests(unittest.TestCase):
    def test_plain_voice_uses_defaults(self):
        spec = parse_voice_spec(
            'narrator_woman',
            default_voice='narrator_woman',
            default_emotion='neutral',
            default_intensity=0.5,
        )
        self.assertEqual(spec.voice_name, 'narrator_woman')
        self.assertEqual(spec.sid, 11)
        self.assertEqual(spec.emotion, 'neutral')
        self.assertEqual(spec.intensity, 0.5)

    def test_voice_can_encode_emotion_and_intensity(self):
        spec = parse_voice_spec(
            'mad_scientist_woman:surprise:0.9',
            default_voice='narrator_woman',
            default_emotion='neutral',
            default_intensity=0.5,
        )
        self.assertEqual(spec.voice_name, 'mad_scientist_woman')
        self.assertEqual(spec.sid, 7)
        self.assertEqual(spec.emotion, 'surprise')
        self.assertEqual(spec.intensity, 0.9)

    def test_explicit_fields_override_voice_string(self):
        spec = parse_voice_spec(
            'mad_scientist_woman:surprise:0.9',
            default_voice='narrator_woman',
            default_emotion='neutral',
            default_intensity=0.5,
            emotion='joy',
            intensity=0.2,
        )
        self.assertEqual(spec.emotion, 'joy')
        self.assertEqual(spec.intensity, 0.2)

    def test_numeric_sid_is_supported(self):
        spec = parse_voice_spec(
            '11:joy:0.7',
            default_voice='narrator_woman',
            default_emotion='neutral',
            default_intensity=0.5,
        )
        self.assertEqual(spec.voice_name, 'narrator_woman')
        self.assertEqual(spec.sid, 11)
        self.assertEqual(spec.emotion, 'joy')
        self.assertEqual(spec.intensity, 0.7)

    def test_intensity_is_clamped(self):
        spec = parse_voice_spec(
            'news_reporter_woman:joy:2.0',
            default_voice='narrator_woman',
            default_emotion='neutral',
            default_intensity=0.5,
        )
        self.assertEqual(spec.intensity, 1.0)


if __name__ == '__main__':
    unittest.main()
