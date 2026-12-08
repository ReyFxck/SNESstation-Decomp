import unittest

from frontend_display_candidate import symbolic_state


class DisplaySchedulingTest(unittest.TestCase):
    def test_independent_setup_commutes(self):
        instructions = [0x0000482d, 0x240a0005, 0x240b0003, 0xafa20008, 0xafac0010]
        self.assertEqual(symbolic_state(instructions), symbolic_state(instructions[::-1]))

    def test_delay_slot_and_stack_store_can_exchange(self):
        target = [0xafb20010, 0xafa20008, 0x0000482d, 0x240a0005, 0x1000ffdc, 0x240b0002]
        candidate = [0x0000482d, 0x240a0005, 0x240b0002, 0xafa20008, 0x1000ffdc, 0xafb20010]
        self.assertEqual(symbolic_state(target), symbolic_state(candidate))

    def test_changed_value_detected(self):
        self.assertNotEqual(symbolic_state([0x240a0005]), symbolic_state([0x240a0006]))

    def test_unknown_instruction_rejected(self):
        with self.assertRaises(ValueError):
            symbolic_state([0x0c06635e])

    def test_duplicate_stack_write_rejected(self):
        with self.assertRaises(ValueError):
            symbolic_state([0xafa20008, 0xafa20008])


if __name__ == "__main__":
    unittest.main()
