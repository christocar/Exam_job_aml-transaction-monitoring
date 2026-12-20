"""Unit tests for dashboard/network.py, which builds the network picture."""

import pandas as pd

import network

COLUMNS = [
    "src_id", "src_account", "src_bank", "src_is_center",
    "dst_id", "dst_account", "dst_bank", "dst_is_center",
    "transaction_count", "sort_amount", "is_flagged",
]


def edges(extra_receivers: int = 0) -> pd.DataFrame:
    """A cycle A -> B -> C -> A behind the flag, one sender and some receivers."""
    rows = [
        (1, "****0001", "Bank A", True, 2, "****0002", "Bank B", False, 3, 300.0, True),
        (2, "****0002", "Bank B", False, 3, "****0003", "Bank C", False, 2, 0.0, True),
        (3, "****0003", "Bank C", False, 1, "****0001", "Bank A", True, 1, 100.0, True),
        (4, "****0004", "Bank D", False, 1, "****0001", "Bank A", True, 5, 500.0, False),
    ]
    for i in range(extra_receivers):
        rows.append(
            (1, "****0001", "Bank A", True, 10 + i, f"****{1000 + i}", "Bank E", False, 1 + i, 10.0 * i, i % 2 == 0)
        )
    return pd.DataFrame(rows, columns=COLUMNS)


def test_select_edges_always_keeps_the_cycle():
    shown, _hidden = network.select_edges(edges(extra_receivers=20), max_per_side=3)
    links = set(zip(shown["src_id"], shown["dst_id"]))
    assert {(1, 2), (2, 3), (3, 1)} <= links


def test_select_edges_folds_the_rest_into_one_summary_per_side():
    shown, hidden = network.select_edges(edges(extra_receivers=20), max_per_side=3)
    receivers = shown[shown["src_is_center"] & ~shown["dst_id"].isin([2, 3])]
    assert len(receivers) == 3
    assert receivers["is_flagged"].all()  # flagged links are kept first
    assert hidden["out"]["accounts"] == 17
    assert hidden["in"] is None


def test_network_dot_marks_the_center_flagged_links_and_summary():
    shown, hidden = network.select_edges(edges(extra_receivers=20), max_per_side=3)
    labels = {"out": "+{n} fler mottagare · {transactions} transaktioner"}
    dot = network.network_dot(shown, "ACC-000CA1B2C3D4", hidden, labels, format_number=lambda v: f"{v:,}")
    assert dot.startswith("digraph {") and dot.endswith("}")
    assert 'n1 [label="ACC-000CA1B2C3D4", fillcolor="#1B7F3B"' in dot
    assert "n2 -> n3" in dot  # the cycle link between two other accounts
    hidden_transactions = hidden["out"]["transactions"]
    assert f'"+17 fler mottagare · {hidden_transactions:,} transaktioner"' in dot
    assert "more_out [" in dot and '-> more_out [label=' not in dot  # no number on the summary arrow


def test_network_dot_keeps_labels_valid_when_names_contain_quotes():
    data = edges()
    data.loc[3, "src_bank"] = 'Bank "Quote"'
    dot = network.network_dot(data, "ACC-000CA1B2C3D4")
    assert "n4 [label=\"****0004\\nBank 'Quote'\"];" in dot


def test_select_edges_breaks_ties_by_amount_and_then_node_number():
    rows = [
        (1, "****0001", "Bank A", True, 10, "****0010", "Bank B", False, 2, 50.0, True),
        (1, "****0001", "Bank A", True, 11, "****0011", "Bank B", False, 2, 900.0, True),
        (1, "****0001", "Bank A", True, 12, "****0012", "Bank B", False, 2, 50.0, True),
        (1, "****0001", "Bank A", True, 13, "****0013", "Bank B", False, 2, 50.0, True),
    ]
    data = pd.DataFrame(rows, columns=COLUMNS)
    shown, hidden = network.select_edges(data, max_per_side=2)
    assert shown["dst_id"].tolist() == [11, 10]  # largest amount first, then lowest node number
    assert hidden["out"]["accounts"] == 2


def test_network_dot_orders_each_side_by_transactions_with_the_summary_last():
    rows = [
        (1, "****0001", "Bank A", True, 10 + i, f"****{1000 + i}", "Bank E", False, count, 0.0, True)
        for i, count in enumerate([1, 20, 3, 14])
    ] + [
        (20 + i, f"****{2000 + i}", "Bank F", False, 1, "****0001", "Bank A", True, count, 0.0, False)
        for i, count in enumerate([2, 9, 5])
    ]
    data = pd.DataFrame(rows, columns=COLUMNS)
    shown, hidden = network.select_edges(data, max_per_side=3)
    dot = network.network_dot(shown, "ACC-000CA1B2C3D4", hidden)
    # Receivers: 20, 14, 3 shown in that order, 1 folded into the summary box.
    assert "{ rank=same; n11 -> n13 -> n12 -> more_out [style=invis]; }" in dot
    # Senders: 9, 5, 2, all shown, so no summary box.
    assert "{ rank=same; n21 -> n22 -> n20 [style=invis]; }" in dot
    