import rpp
from otio_rpp_adapter.utils import find_all
from otio_rpp_adapter.parsers.item_parser import parse_fade_parameters

# 测试 rpp.Element 格式的 FADEIN
item_with_element = rpp.Element(
    "ITEM",
    [],
    [
        rpp.Element("POSITION", (0.0)),
        rpp.Element("LENGTH", (1.0)),
        rpp.Element("FADEIN", ("FADEIN", 1.1, 0.0, 0.333, 0.0, 1.0, 0.0, 0.0)),
    ],
)

print("=== Testing rpp.Element format ===")
fade_in_elems = find_all(item_with_element, "FADEIN")
print(f"fade_in_elems: {fade_in_elems}")

if fade_in_elems:
    first = fade_in_elems[0]
    print(f"First element type: {type(first)}")
    print(f"First element: {first}")

    if isinstance(first, rpp.Element):
        print(f"  tag: {first.tag}")
        print(f"  attrib: {first.attrib}")
        print(f"  children: {first.children}")

    # 尝试解析
    result = parse_fade_parameters(first)
    print(f"\nparse_fade_parameters result: {result}")

# 测试列表格式的 FADEIN
print("\n\n=== Testing list format ===")
item_with_list = rpp.Element(
    "ITEM",
    [],
    [
        ["POSITION", "0"],
        ["LENGTH", "1"],
        ["FADEIN", "0", "0.5", "0", "0", "0", "0", "0"],
    ],
)

fade_in_elems = find_all(item_with_list, "FADEIN")
print(f"fade_in_elems: {fade_in_elems}")

if fade_in_elems:
    first = fade_in_elems[0]
    print(f"First element type: {type(first)}")
    print(f"First element: {first}")

    # 尝试解析
    result = parse_fade_parameters(first)
    print(f"\nparse_fade_parameters result: {result}")
