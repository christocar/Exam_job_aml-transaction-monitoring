"""Builds the network picture of one account as a Graphviz DOT string.

Pure functions without Streamlit or BigQuery, so they can be unit tested.
The picture is drawn left to right: senders to the left of the account,
receivers to the right. Links with transactions behind the flag are red
and thick; other links are thin and grey.

Large accounts can have thousands of counterparties, so the picture keeps
every account in the account's cycles, the busiest other counterparties on
each side, and folds the rest into one summary box per side. The order on
each side is: flagged links first, then most transactions, then the largest
amount, and last the node number, so the same account always gives the same
picture.

In the picture, the direct counterparties on each side are drawn from top
to bottom by number of transactions, most first, with the summary box
last. Graphviz otherwise places nodes to minimize crossing lines, which
gives an order that looks random. Accounts in the account's cycles are
left to Graphviz, since their place depends on the chain.
"""

from collections.abc import Callable

import pandas as pd

GREEN = "#1B7F3B"
FLAG_RED = "#B42318"
LINK_GREY = "#9AA39E"
NODE_FILL = "#FFFFFF"
NODE_BORDER = "#5F6B66"
SUMMARY_FILL = "#ECEFED"


def select_edges(edges: pd.DataFrame, max_per_side: int = 8) -> tuple[pd.DataFrame, dict]:
    """Choose the links to draw.

    Returns the links to draw and a summary of the hidden links per side:
    {"out": {...}, "in": {...}}, each with accounts, transactions and
    is_flagged, or None when nothing is hidden on that side.
    """
    touches_center = edges["src_is_center"] | edges["dst_is_center"]
    cycle_links = edges[~touches_center]
    cycle_nodes = set(cycle_links["src_id"]) | set(cycle_links["dst_id"])

    # Links between the account and an account in one of its cycles are always shown.
    to_cycle = touches_center & (edges["src_id"].isin(cycle_nodes) | edges["dst_id"].isin(cycle_nodes))
    shown = [cycle_links, edges[to_cycle]]
    rest = edges[touches_center & ~to_cycle]

    hidden = {}
    for side, on_side, other_id in (("out", rest["src_is_center"], "dst_id"), ("in", rest["dst_is_center"], "src_id")):
        ranked = rest[on_side].sort_values(
            ["is_flagged", "transaction_count", "sort_amount", other_id],
            ascending=[False, False, False, True],
        )
        shown.append(ranked.head(max_per_side))
        left_out = ranked.iloc[max_per_side:]
        hidden[side] = (
            {
                "accounts": len(left_out),
                "transactions": int(left_out["transaction_count"].sum()),
                "is_flagged": bool(left_out["is_flagged"].any()),
            }
            if len(left_out)
            else None
        )
    return pd.concat(shown), hidden


def _label(*lines: str) -> str:
    """Quoted DOT label with one text line per argument."""
    escaped = (str(line).replace("\\", "").replace('"', "'") for line in lines)
    return '"' + "\\n".join(escaped) + '"'


def _edge_style(is_flagged: bool) -> str:
    if is_flagged:
        return f'color="{FLAG_RED}", fontcolor="{FLAG_RED}", penwidth=2.2'
    return f'color="{LINK_GREY}", fontcolor="{NODE_BORDER}", penwidth=1'


def _side_order(edges: pd.DataFrame, side: str) -> list[int]:
    """Node ids of the direct counterparties on one side, most transactions first.

    ``side`` is "in" for senders and "out" for receivers. Accounts that are
    in one of the account's cycles, or that both send and receive, are left
    out: their place in the picture is decided by their other links.
    """
    touches_center = edges["src_is_center"] | edges["dst_is_center"]
    cycle_links = edges[~touches_center]
    cycle_nodes = set(cycle_links["src_id"]) | set(cycle_links["dst_id"])
    senders = set(edges.loc[edges["dst_is_center"] & ~edges["src_is_center"], "src_id"])
    receivers = set(edges.loc[edges["src_is_center"] & ~edges["dst_is_center"], "dst_id"])

    if side == "in":
        links, other_id, own = edges[edges["dst_is_center"] & ~edges["src_is_center"]], "src_id", senders - receivers
    else:
        links, other_id, own = edges[edges["src_is_center"] & ~edges["dst_is_center"]], "dst_id", receivers - senders
    links = links[links[other_id].isin(own - cycle_nodes)]
    per_node = links.groupby(other_id, as_index=False).agg(
        transaction_count=("transaction_count", "sum"), sort_amount=("sort_amount", "max")
    )
    ranked = per_node.sort_values(
        ["transaction_count", "sort_amount", other_id], ascending=[False, False, True]
    )
    return [int(node_id) for node_id in ranked[other_id]]


def network_dot(
    edges: pd.DataFrame,
    center_label: str,
    hidden: dict | None = None,
    summary_labels: dict | None = None,
    format_number: Callable[[int], str] = str,
) -> str:
    """Return a DOT graph for the links around the account under review.

    ``hidden`` comes from select_edges. ``summary_labels`` holds the texts
    for the summary boxes with the placeholders {n} (accounts) and
    {transactions}, for example {"out": "+{n} fler mottagare · {transactions}
    transaktioner"}. ``format_number`` formats those numbers, for example
    with the thousands separator of the language.
    """
    lines = [
        "digraph {",
        "  rankdir=LR; nodesep=0.15; ranksep=0.7;",
        '  bgcolor="transparent";',
        (
            '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=10, '
            f'color="{NODE_BORDER}", fillcolor="{NODE_FILL}", margin="0.12,0.04"];'
        ),
        '  edge [fontname="Helvetica", fontsize=9, arrowsize=0.6];',
    ]

    center_id = None
    nodes: dict[int, str] = {}
    for prefix in ("src", "dst"):
        for _, row in edges.iterrows():
            node_id = int(row[f"{prefix}_id"])
            if row[f"{prefix}_is_center"]:
                center_id = node_id
                nodes[node_id] = (
                    f'  n{node_id} [label={_label(center_label)}, fillcolor="{GREEN}", '
                    f'fontcolor="#FFFFFF", color="{GREEN}", penwidth=2, fontsize=11];'
                )
            elif node_id not in nodes:
                nodes[node_id] = f"  n{node_id} [label={_label(row[f'{prefix}_account'], row[f'{prefix}_bank'])}];"
    lines.extend(nodes[node_id] for node_id in sorted(nodes))

    for _, row in edges.iterrows():
        count = int(row["transaction_count"])
        lines.append(f'  n{int(row["src_id"])} -> n{int(row["dst_id"])} [label="{count}", {_edge_style(row["is_flagged"])}];')

    # One summary box per side for the counterparties that are not drawn.
    for side, summary in (hidden or {}).items():
        if not summary or center_id is None:
            continue
        text = (summary_labels or {}).get(side, "+{n}").format(
            n=format_number(summary["accounts"]),
            transactions=format_number(summary["transactions"]),
        )
        lines.append(
            f'  more_{side} [label={_label(text)}, fillcolor="{SUMMARY_FILL}", style="rounded,filled,dashed"];'
        )
        src, dst = (f"n{center_id}", f"more_{side}") if side == "out" else (f"more_{side}", f"n{center_id}")
        # No number on this arrow: the box itself states accounts and transactions.
        lines.append(f"  {src} -> {dst} [{_edge_style(summary['is_flagged'])}];")

    # Fix the top-to-bottom order on each side with invisible links between
    # the nodes of the same rank: most transactions first, summary box last.
    for side in ("in", "out"):
        chain = [f"n{node_id}" for node_id in _side_order(edges, side)]
        if (hidden or {}).get(side) and center_id is not None:
            chain.append(f"more_{side}")
        if len(chain) > 1:
            lines.append(f"  {{ rank=same; {' -> '.join(chain)} [style=invis]; }}")

    lines.append("}")
    return "\n".join(lines)