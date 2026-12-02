from jumpback.shell.focus import hypr_address, sway_con, wmctrl_window


def test_window_pickers_prefer_the_closest_ancestor():
    listing = "0x01 0 900 host tilix\n0x02 0 800 host other\n0x03 -1 0 host desktop\n"
    assert wmctrl_window(listing, [1000, 900, 800]) == "0x01"
    assert wmctrl_window(listing, [5]) is None
    tree = {"id": 1, "nodes": [{"id": 2, "pid": 800, "nodes": []}, {"id": 3, "pid": 900, "nodes": [], "floating_nodes": []}]}
    assert sway_con(tree, [1000, 900, 800]) == 3
    assert hypr_address([{"pid": 800, "address": "0xa"}, {"pid": 900, "address": "0xb"}], [900]) == "0xb"
