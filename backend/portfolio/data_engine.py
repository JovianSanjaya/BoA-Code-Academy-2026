"""
Portfolio data engine — mirrors the final notebook logic exactly.
Loads bonds.csv and events.csv once at import time, then exposes
query helpers matching the notebook functions.

Notebook logic (bonds(2).ipynb, final cell):
- AI is computed ONCE during initialisation and stays constant
  (bond coupon / frequency / months are static).
- Per event: Dirty_Price = Clean_Price + state['AI']
             PV          = Position   * Dirty_Price
- history[event_id] stores a {BondID: state} dict snapshot.
"""
import pandas as pd
from pathlib import Path
from django.conf import settings

_data_dir: Path = settings.DATA_DIR


def _load_data():
    bonds_df = pd.read_csv(_data_dir / "bonds.csv", skiprows=1)
    events_df = pd.read_csv(_data_dir / "events.csv")
    return bonds_df.to_dict(orient="records"), events_df.to_dict(orient="records")


def _build_history(bonds_list, events_list):
    """Replay all events and store a portfolio snapshot per EventID.
    Mirrors the notebook exactly — AI is initialised once and not
    recalculated inside the event loop.
    """
    # ---------- initialise master state ----------
    previous_snapshot: dict = {}
    history: dict = {}

    for bond in bonds_list:
        accrued = (
            bond["Coupon"] / bond["Frequency"] * 100
            * (bond["MonthsSinceCoupon"] / (12 / bond["Frequency"]))
        )
        previous_snapshot[bond["BondID"]] = {
            "BondID": bond["BondID"],
            "Position": 0,
            "AI": accrued,          # constant for this bond
            "Clean_Price": 0,
            "Dirty_Price": accrued, # Dirty = Clean(0) + AI
            "PV": 0,
        }

    # ---------- process events ----------
    for event in events_list:
        current_snapshot: dict = {}

        for bond in bonds_list:
            state = previous_snapshot[bond["BondID"]].copy()

            # only the traded bond updates position / clean price
            if event["BondID"] == bond["BondID"]:
                if event["BuySell"] == "BUY":
                    state["Position"] += event["Quantity"]
                else:
                    state["Position"] -= event["Quantity"]

                state["Clean_Price"] = event["CleanPrice"]

            # recalc only dependent values (AI stays from state)
            state["Dirty_Price"] = state["Clean_Price"] + state["AI"]
            state["PV"] = state["Position"] * state["Dirty_Price"]

            current_snapshot[bond["BondID"]] = state

        # store historical snapshot
        history[event["EventID"]] = {k: v.copy() for k, v in current_snapshot.items()}

        # update previous state for next event
        previous_snapshot = current_snapshot

    return history


# ── Singleton ─────────────────────────────────────────────────────────────────
_bonds_list, _events_list = _load_data()
_history = _build_history(_bonds_list, _events_list)
_latest_event_id: int = max(_history.keys())
_all_bond_ids: list = [b["BondID"] for b in _bonds_list]
_all_event_ids: list = sorted(_history.keys())


# ── Public API ────────────────────────────────────────────────────────────────

def get_portfolio_snapshot(event_id: int | None = None) -> dict | None:
    """Full portfolio at a given event (default: latest).
    Mirrors notebook: get_event(event_id)
    """
    eid = event_id if event_id is not None else _latest_event_id
    return _history.get(eid)


def get_bond_at_event(bond_id: str, event_id: int | None = None):
    """One bond's state at a given event (default: latest).
    Mirrors notebook: get_bond(event_id, bond_id)
    Supports numeric shorthand: '1' -> 'BOND1'
    """
    eid = event_id if event_id is not None else _latest_event_id
    snap = get_portfolio_snapshot(eid)
    if snap is None:
        return None

    # exact match
    if bond_id in snap:
        return snap[bond_id]

    # numeric input -> BOND#
    key = f"BOND{bond_id}"
    if key in snap:
        return snap[key]

    return None


def total_pv(event_id: int) -> float:
    """Mirrors notebook: total_pv(event_id)"""
    snap = get_portfolio_snapshot(event_id)
    if snap is None:
        return 0.0
    return sum(b["PV"] for b in snap.values())


def pv_change(event1: int, event2: int) -> float:
    """Mirrors notebook: pv_change(event1, event2) = total_pv(event2) - total_pv(event1)"""
    return total_pv(event2) - total_pv(event1)


def bond_pnl_between(bond_id: str, from_event: int, to_event: int) -> float | None:
    """P&L for a single bond between two events."""
    snap_from = get_portfolio_snapshot(from_event)
    snap_to = get_portfolio_snapshot(to_event)
    if snap_from is None or snap_to is None:
        return None
    b_from = snap_from.get(bond_id)
    b_to = snap_to.get(bond_id)
    if b_from is None or b_to is None:
        return None
    return b_to["PV"] - b_from["PV"]


def get_meta() -> dict:
    return {
        "bond_ids": _all_bond_ids,
        "event_ids": _all_event_ids,
        "latest_event_id": _latest_event_id,
        "total_events": len(_events_list),
        "total_bonds": len(_bonds_list),
    }


def get_events_list() -> list:
    return _events_list


def get_bonds_list() -> list:
    return _bonds_list
