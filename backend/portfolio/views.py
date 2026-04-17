from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from . import data_engine as engine


@api_view(["GET"])
def meta(request):
    """Returns bond IDs, event IDs, and other metadata."""
    return Response(engine.get_meta())


@api_view(["GET"])
def portfolio_snapshot(request):
    """
    GET /api/portfolio/?event_id=<n>
    Returns the full portfolio snapshot at the given event (default: latest).
    """
    event_id = request.query_params.get("event_id")
    eid = int(event_id) if event_id else None

    snap = engine.get_portfolio_snapshot(eid)
    if snap is None:
        return Response(
            {"error": f"No data for event {eid}"},
            status=status.HTTP_404_NOT_FOUND,
        )

    resolved_eid = eid if eid is not None else engine._latest_event_id
    # Round values for display
    portfolio = []
    for bond in snap.values():
        portfolio.append({
            "BondID":      bond["BondID"],
            "Position":    bond["Position"],
            "AI":          round(bond["AI"], 4),
            "Clean_Price": round(bond["Clean_Price"], 4),
            "Dirty_Price": round(bond["Dirty_Price"], 4),
            "PV":          round(bond["PV"], 2),
        })

    return Response({
        "event_id":  resolved_eid,
        "portfolio": portfolio,
        "total_pv":  round(engine.total_pv(resolved_eid), 2),
    })


@api_view(["GET"])
def bond_detail(request, bond_id):
    """
    GET /api/portfolio/bond/<bond_id>/?event_id=<n>
    Returns one bond at the given event (default: latest).
    Supports numeric shorthand: bond/1/ -> BOND1
    """
    event_id = request.query_params.get("event_id")
    eid = int(event_id) if event_id else None

    bond = engine.get_bond_at_event(bond_id.upper(), eid)
    if bond is None:
        label = f"at event {eid}" if eid else "(latest)"
        return Response(
            {"error": f"No data for bond {bond_id.upper()} {label}"},
            status=status.HTTP_404_NOT_FOUND,
        )

    resolved_eid = eid if eid is not None else engine._latest_event_id
    return Response({
        "event_id": resolved_eid,
        "bond": {
            "BondID":      bond["BondID"],
            "Position":    bond["Position"],
            "AI":          round(bond["AI"], 4),
            "Clean_Price": round(bond["Clean_Price"], 4),
            "Dirty_Price": round(bond["Dirty_Price"], 4),
            "PV":          round(bond["PV"], 2),
        },
    })


@api_view(["GET"])
def bond_pnl(request, bond_id):
    """
    GET /api/portfolio/bond/<bond_id>/pnl/?since=<n>&to=<m>
    Returns P&L of a bond between two events.
    'to' defaults to the latest event.
    """
    since = request.query_params.get("since")
    to = request.query_params.get("to")

    if not since:
        return Response({"error": "Missing 'since' query param"}, status=400)

    since_id = int(since)
    to_id = int(to) if to else engine._latest_event_id

    pnl = engine.bond_pnl_between(bond_id.upper(), since_id, to_id)
    if pnl is None:
        return Response(
            {"error": f"Could not compute P&L for {bond_id.upper()} since event {since_id}"},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response({
        "bond_id":    bond_id.upper(),
        "from_event": since_id,
        "to_event":   to_id,
        "pnl":        round(pnl, 2),
    })


@api_view(["GET"])
def portfolio_pnl(request):
    """
    GET /api/portfolio/pnl/?since=<n>&to=<m>
    Returns total portfolio P&L using pv_change(event1, event2) from the notebook.
    """
    since = request.query_params.get("since")
    to = request.query_params.get("to")

    if not since:
        return Response({"error": "Missing 'since' query param"}, status=400)

    since_id = int(since)
    to_id = int(to) if to else engine._latest_event_id

    pv_then = engine.total_pv(since_id)
    pv_now = engine.total_pv(to_id)
    pnl = engine.pv_change(since_id, to_id)   # mirrors notebook pv_change()

    return Response({
        "from_event": since_id,
        "to_event":   to_id,
        "pnl":        round(pnl, 2),
        "pv_then":    round(pv_then, 2),
        "pv_now":     round(pv_now, 2),
    })


@api_view(["GET"])
def events_list(request):
    """GET /api/events/ — returns all trading events."""
    return Response(engine.get_events_list())


@api_view(["GET"])
def bonds_list(request):
    """GET /api/bonds/ — returns bond reference data."""
    return Response(engine.get_bonds_list())
