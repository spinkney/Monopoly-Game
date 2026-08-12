import unittest

from dice_rng import DIE_SIDES, roll_dice_pair, roll_die


class DiceRngTests(unittest.TestCase):
    def test_each_random_source_value_maps_to_one_face(self) -> None:
        for source_value in range(DIE_SIDES):
            with self.subTest(source_value=source_value):
                requested_bounds = []

                def randbelow(upper_bound: int) -> int:
                    requested_bounds.append(upper_bound)
                    return source_value

                self.assertEqual(roll_die(randbelow), source_value + 1)
                self.assertEqual(requested_bounds, [DIE_SIDES])

    def test_pair_uses_two_independent_draws(self) -> None:
        source_values = iter((0, 5))
        requested_bounds = []

        def randbelow(upper_bound: int) -> int:
            requested_bounds.append(upper_bound)
            return next(source_values)

        self.assertEqual(roll_dice_pair(randbelow), (1, 6))
        self.assertEqual(requested_bounds, [DIE_SIDES, DIE_SIDES])


if __name__ == "__main__":
    unittest.main()
