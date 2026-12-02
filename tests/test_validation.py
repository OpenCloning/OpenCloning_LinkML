"""Test validators."""

import unittest

from pydantic import ValidationError

from opencloning_linkml.datamodel import CloningStrategy, CollectionOption, ManuallyTypedSequence, Sequence, Source


class TestValidation(unittest.TestCase):
    """Test validators."""

    # Test cases: (crick_overhang, watson_overhang, circular, should_raise_error)
    test_cases = [
        # Valid cases
        (0, 0, True, False),
        (0, 0, False, False),
        (2, 3, False, False),
        (None, None, False, False),
        # Invalid cases - circular with non-zero overhangs
        (2, 0, True, True),
        (0, 3, True, True),
        (2, 3, True, True),
        (0, 0, True, False),
        (0, None, True, False),
        (None, None, True, False),
    ]

    def test_circular_overhangs_validation(self):
        """Test that circular sequences must have zero overhangs."""
        for crick, watson, circular, should_raise in self.test_cases:
            print(crick, watson, circular, should_raise)

            kwargs = {
                "id": 1,
                "sequence": "ATCGATCG",
                "circular": circular,
            }
            if crick is not None:
                kwargs["overhang_crick_3prime"] = crick
            if watson is not None:
                kwargs["overhang_watson_3prime"] = watson

            if should_raise:
                with self.assertRaises(ValidationError):
                    ManuallyTypedSequence(**kwargs)
            else:
                ManuallyTypedSequence(**kwargs)

    def test_generic_source_and_sequence(self):
        """Source and Sequence (no subclass) are accepted where their subclasses are, as in 1.x.

        They are used for steps that are not modelled yet, e.g. in templates or by pydna.
        """
        strategy = CloningStrategy.model_validate(
            {
                "sequences": [{"id": 1, "type": "Sequence"}],
                "sources": [{"id": 1, "type": "Source", "input": []}],
                "primers": [],
            }
        )
        self.assertIs(type(strategy.sources[0]), Source)
        self.assertIs(type(strategy.sequences[0]), Sequence)

        option = CollectionOption(name="option", source={"id": 1, "type": "Source"})
        self.assertIs(type(option.source), Source)
