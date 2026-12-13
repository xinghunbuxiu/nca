import unittest

from nca.receptor_adaptation import (
    AdaptationMode,
    AdaptationParameters,
    AdaptiveMechanoreceptor,
)


class ReceptorAdaptationTests(unittest.TestCase):
    def test_change_sensitive_channel_responds_to_onset_and_release(self):
        receptor = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.CHANGE_SENSITIVE,
        ))
        responses = [receptor.step(value) for value in (0.0, 0.7, 0.7, 0.7, 0.0)]
        self.assertEqual([item.signal for item in responses], [0.0, 0.7, 0.0, 0.0, 0.7])

    def test_sustained_channel_keeps_responding_during_constant_input(self):
        receptor = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.SUSTAINED,
            adaptation_rate=0.3,
            adaptation_depth=0.8,
        ))
        responses = [receptor.step(0.7) for _ in range(8)]
        signals = [item.signal for item in responses]
        self.assertTrue(all(value > 0.0 for value in signals))
        self.assertTrue(all(later < earlier for earlier, later in zip(signals, signals[1:])))

    def test_channels_distinguish_steady_and_changing_stimulation(self):
        fast = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.CHANGE_SENSITIVE,
        ))
        slow = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.SUSTAINED,
            adaptation_rate=0.25,
            adaptation_depth=0.7,
        ))
        fast_trace = [fast.step(value).signal for value in (0.0, 0.6, 0.6, 0.6)]
        slow_trace = [slow.step(value).signal for value in (0.0, 0.6, 0.6, 0.6)]
        self.assertEqual(fast_trace, [0.0, 0.6, 0.0, 0.0])
        self.assertGreater(slow_trace[-1], 0.0)

    def test_adaptation_state_recovers_after_stimulation_ends(self):
        receptor = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.SUSTAINED,
            adaptation_rate=0.25,
        ))
        receptor.step(0.8)
        adapted = receptor.step(0.8).adaptation_state
        released = receptor.step(0.0).adaptation_state
        self.assertGreater(adapted, 0.0)
        self.assertLess(released, adapted)

    def test_reset_clears_previous_stimulus_and_adaptation(self):
        receptor = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.SUSTAINED,
        ))
        receptor.step(0.8)
        receptor.reset()
        response = receptor.step(0.0)
        self.assertEqual(response.tick, 0)
        self.assertEqual(response.signal, 0.0)
        self.assertEqual(response.adaptation_state, 0.0)

    def test_invalid_parameters_and_stimuli_are_rejected(self):
        with self.assertRaises(ValueError):
            AdaptationParameters(mode=AdaptationMode.SUSTAINED, adaptation_rate=1.5)
        receptor = AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.CHANGE_SENSITIVE,
        ))
        with self.assertRaises(ValueError):
            receptor.step(float("nan"))
        with self.assertRaises(ValueError):
            receptor.step(-0.1)


if __name__ == "__main__":
    unittest.main()
