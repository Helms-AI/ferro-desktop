"""Run the same viewport and delivery assertions against the pinned agent CLI."""
import unittest
import test_scroll
from inventory import AGENT


class DirectionalReference(unittest.TestCase):
    def test_pinned_scroll(self) -> None:
        case = test_scroll.Scroll()
        self.addCleanup(case.doCleanups)
        case.check_directions(AGENT)


if __name__=="__main__":
    unittest.main()
