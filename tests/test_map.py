import re
import unittest
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
MAPS = ("map.svg", "map-narrow.svg")


class Map(unittest.TestCase):
    def test_each_map_shows_every_technology_once(self):
        icons = sorted(path.stem for path in (ROOT / "assets" / "stack").glob("*.svg"))
        for name in MAPS:
            title = ElementTree.parse(ROOT / "assets" / name).find("{http://www.w3.org/2000/svg}title").text
            shown = [tool for line in title.split(". ", 1)[1].split("; ") for tool in line.split(": ")[1].split(", ")]
            self.assertEqual(sorted(shown), icons, name)

    def test_no_icon_borrows_a_color_from_another(self):
        for name in MAPS:
            code = (ROOT / "assets" / name).read_text("utf-8")
            ids = Counter(re.findall(r'\bid="([^"]+)"', code))
            self.assertEqual([key for key, count in ids.items() if count > 1], [], name)
            used = set(re.findall(r'url\(#([^)]+)\)|href="#([^"]+)"', code))
            self.assertEqual({a or b for a, b in used} - set(ids), set(), name)

    def test_rails_and_trains_turn_with_curves(self):
        for name in MAPS:
            code = (ROOT / "assets" / name).read_text("utf-8")
            paths = re.findall(r'<path class="(?:rail|train)"[^>]* d="([^"]+)"', code)
            self.assertEqual(len(paths), 12, name)
            self.assertTrue(all("Q" in path for path in paths), name)

    def test_the_threat_moves_forward_without_jumps(self):
        for name in MAPS:
            steps = re.search(r"@keyframes attack\{(.+?)\}\}", (ROOT / "assets" / name).read_text("utf-8")).group(1)
            times = [float(value) for value in re.findall(r"([\d.]+)%\{", steps)]
            self.assertEqual(times, sorted(times), name)

    def test_readme_images_exist(self):
        paths = re.findall(r'(?:src|srcset)="\./([^"]+)"', (ROOT / "README.md").read_text("utf-8"))
        self.assertTrue(paths)
        self.assertEqual([path for path in paths if not (ROOT / path).is_file()], [])


if __name__ == "__main__":
    unittest.main()
