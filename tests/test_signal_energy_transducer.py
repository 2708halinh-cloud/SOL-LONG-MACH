import math
import unittest

from runtime.signal_energy_transducer import (
    EnergyState, Signal, next_energy_state, transform_signal,
)


class SignalEnergyTransducerTests(unittest.TestCase):
    def test_energy_is_accounted_for_without_loss(self):
        result = transform_signal(Signal(
            signal_id="correction-1",
            source_ref="chat://message/1",
            magnitude=0.8,
            uncertainty=0.6,
            novelty=0.4,
            correction=1.0,
            actionability=0.9,
            urgency=0.7,
            memory_need=0.8,
            resource_pressure=0.2,
        ), EnergyState(reservoir=0.3, cycle=4))
        self.assertTrue(math.isclose(
            result["accounting"]["available_total"],
            result["accounting"]["converted_total"] + result["accounting"]["retained_total"],
            abs_tol=1e-10,
        ))
        self.assertAlmostEqual(result["accounting"]["balance_error"], 0.0, places=10)
        self.assertEqual(result["source_ref"], "chat://message/1")
        self.assertTrue(result["source_preserved"])
        self.assertIsNone(result["classification"])

    def test_pressure_slows_conversion_but_does_not_discard_signal(self):
        calm = transform_signal(Signal(
            signal_id="s1", source_ref="src:1", magnitude=0.8,
            actionability=0.5, resource_pressure=0.0,
        ))
        loaded = transform_signal(Signal(
            signal_id="s2", source_ref="src:2", magnitude=0.8,
            actionability=0.5, resource_pressure=0.9,
        ))
        self.assertLess(
            loaded["regulation"]["conversion_rate"],
            calm["regulation"]["conversion_rate"],
        )
        self.assertGreater(loaded["input"]["incoming_total"], 0)
        self.assertGreater(loaded["conversion"]["regulation"], 0)
        self.assertGreater(loaded["next_state"]["reservoir"], 0)

    def test_error_or_correction_becomes_learning_and_can_become_action(self):
        result = transform_signal(Signal(
            signal_id="error-to-action", source_ref="src:correction",
            magnitude=1.0, correction=1.0, actionability=1.0,
            urgency=0.8, novelty=0.4, memory_need=0.4,
        ))
        self.assertGreater(result["conversion"]["learning"], 0)
        self.assertGreater(result["conversion"]["action"], 0)
        self.assertTrue(result["source_preserved"])

    def test_zero_current_input_still_transforms_inherited_reservoir(self):
        result = transform_signal(
            Signal(signal_id="quiet-cycle", source_ref="src:quiet", magnitude=0.0),
            EnergyState(reservoir=1.0, cycle=2),
        )
        self.assertGreater(result["accounting"]["converted_total"], 0)
        self.assertLess(result["next_state"]["reservoir"], 1.0)
        self.assertEqual(result["cycle"], 3)

    def test_all_signal_dimensions_are_bounded(self):
        with self.assertRaises(ValueError):
            transform_signal(Signal(
                signal_id="bad-range", source_ref="src:bad", urgency=1.1
            ))
        with self.assertRaises(ValueError):
            transform_signal(Signal(signal_id="missing-source", source_ref=" "))

    def test_following_cycle_inherits_previous_reservoir(self):
        first = transform_signal(Signal(
            signal_id="first", source_ref="src:first", magnitude=0.7,
            novelty=0.5, uncertainty=0.3, memory_need=0.4,
        ))
        second = transform_signal(
            Signal(signal_id="second", source_ref="src:second", magnitude=0.2),
            next_energy_state(first),
        )
        self.assertEqual(second["input"]["prior_reservoir"], first["next_state"]["reservoir"])
        self.assertEqual(second["cycle"], first["cycle"] + 1)


if __name__ == "__main__":
    unittest.main()
