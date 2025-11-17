"""
Demo script for Portfolio Finance & Treasury Optimisation Engine (PFE).

This script demonstrates the key capabilities of the PFE system:
1. Margin calculation across different PB models
2. Financing cost modeling
3. Collateral optimization
4. Trade allocation optimization
5. Stress testing
"""

from decimal import Decimal

from pfe.core.models import (
    Asset,
    AssetType,
    Position,
    PositionSide,
    Trade,
    PrimeBroker,
    Collateral,
    Portfolio,
)
from pfe.engine import PFEEngine
from pfe.optimization.allocator import TradeAllocator
from pfe.stress.scenarios import generate_default_scenarios


def create_sample_assets() -> list[Asset]:
    """Create sample assets for demonstration."""
    return [
        Asset("AAPL", AssetType.EQUITY, "USD"),
        Asset("MSFT", AssetType.EQUITY, "USD"),
        Asset("TSLA", AssetType.EQUITY, "USD"),
        Asset("US10Y", AssetType.BOND, "USD"),
        Asset("GC", AssetType.COMMODITY, "USD"),
    ]


def create_sample_pbs() -> list[PrimeBroker]:
    """Create sample prime brokers with different margin models."""
    pb1 = PrimeBroker(
        name="PB_Haircut",
        margin_model="haircut",
        haircut_rules={
            "equity": 0.15,  # 15% haircut
            "bond": 0.05,
            "commodity": 0.20,
        },
        repo_rates={"USD": 0.03},  # 3% annual
        borrow_rates={"AAPL": 0.02, "MSFT": 0.015, "TSLA": 0.05},
        collateral_eligibility={"equity": 0.80, "bond": 0.95, "commodity": 0.70},
        min_margin=Decimal("10000"),
    )

    pb2 = PrimeBroker(
        name="PB_SPAN",
        margin_model="span",
        haircut_rules={
            "equity": 0.12,
            "bond": 0.04,
            "commodity": 0.18,
        },
        repo_rates={"USD": 0.025},  # 2.5% annual
        borrow_rates={"AAPL": 0.018, "MSFT": 0.012, "TSLA": 0.045},
        collateral_eligibility={"equity": 0.85, "bond": 0.98, "commodity": 0.75},
        min_margin=Decimal("15000"),
    )

    pb3 = PrimeBroker(
        name="PB_SIMM",
        margin_model="simm",
        haircut_rules={
            "equity": 0.10,
            "bond": 0.03,
            "commodity": 0.15,
        },
        repo_rates={"USD": 0.028},
        borrow_rates={"AAPL": 0.019, "MSFT": 0.013, "TSLA": 0.048},
        collateral_eligibility={"equity": 0.90, "bond": 0.99, "commodity": 0.80},
        min_margin=Decimal("12000"),
    )

    return [pb1, pb2, pb3]


def create_sample_collateral() -> list[Collateral]:
    """Create sample collateral inventory."""
    assets = create_sample_assets()
    return [
        Collateral(assets[0], Decimal("10000"), Decimal("150"), "USD"),  # AAPL
        Collateral(assets[1], Decimal("5000"), Decimal("300"), "USD"),  # MSFT
        Collateral(assets[3], Decimal("1000000"), Decimal("1"), "USD"),  # US10Y
    ]


def create_sample_trades() -> list[Trade]:
    """Create sample trades to allocate."""
    assets = create_sample_assets()
    return [
        Trade(assets[0], Decimal("100"), PositionSide.LONG, Decimal("150"), "USD", "T1"),
        Trade(assets[0], Decimal("50"), PositionSide.SHORT, Decimal("150"), "USD", "T2"),
        Trade(assets[1], Decimal("200"), PositionSide.LONG, Decimal("300"), "USD", "T3"),
        Trade(assets[2], Decimal("500"), PositionSide.SHORT, Decimal("200"), "USD", "T4"),
        Trade(assets[3], Decimal("1000000"), PositionSide.LONG, Decimal("1"), "USD", "T5"),
    ]


def demo_margin_calculation():
    """Demonstrate margin calculation across different PB models."""
    print("=" * 80)
    print("DEMO 1: Margin Calculation")
    print("=" * 80)

    assets = create_sample_assets()
    pbs = create_sample_pbs()
    engine = PFEEngine(pbs)

    # Create sample positions
    positions = [
        Position(assets[0], Decimal("100"), PositionSide.LONG, Decimal("150"), "USD"),
        Position(assets[1], Decimal("200"), PositionSide.LONG, Decimal("300"), "USD"),
        Position(assets[2], Decimal("500"), PositionSide.SHORT, Decimal("200"), "USD"),
    ]

    print(f"\nPositions:")
    for pos in positions:
        print(f"  {pos.side.value.upper():5} {pos.asset.symbol:6} Qty: {pos.quantity:8} @ ${pos.price} = ${pos.notional:,.2f}")

    print(f"\n{'PB Name':<15} {'Model':<10} {'Margin':>15} {'Currency':<10}")
    print("-" * 60)

    for pb in pbs:
        margin = engine.calculate_margin(positions, pb.name)
        print(
            f"{pb.name:<15} {pb.margin_model:<10} ${margin.margin_amount:>14,.2f} {margin.currency:<10}"
        )


def demo_financing_costs():
    """Demonstrate financing cost calculation."""
    print("\n" + "=" * 80)
    print("DEMO 2: Financing Costs")
    print("=" * 80)

    assets = create_sample_assets()
    pbs = create_sample_pbs()
    engine = PFEEngine(pbs)

    positions = [
        Position(assets[0], Decimal("100"), PositionSide.LONG, Decimal("150"), "USD"),
        Position(assets[2], Decimal("500"), PositionSide.SHORT, Decimal("200"), "USD"),
    ]

    pb = pbs[0]
    margin = engine.calculate_margin(positions, pb.name)
    financing = engine.calculate_financing_cost(positions, pb.name, margin, period_days=30)

    print(f"\nPB: {pb.name}")
    print(f"Positions: {len(positions)}")
    print(f"\nFinancing Costs (30 days):")
    print(f"  Repo Cost:              ${financing.repo_cost:>12,.2f}")
    print(f"  Borrow Cost:            ${financing.borrow_cost:>12,.2f}")
    print(f"  Haircut Funding:        ${financing.haircut_funding_cost:>12,.2f}")
    print(f"  Opportunity Cost:       ${financing.opportunity_cost:>12,.2f}")
    print(f"  {'Total Financing Cost:':<25} ${financing.total:>12,.2f}")


def demo_collateral_optimization():
    """Demonstrate collateral optimization."""
    print("\n" + "=" * 80)
    print("DEMO 3: Collateral Optimization")
    print("=" * 80)

    pbs = create_sample_pbs()
    collateral = create_sample_collateral()
    engine = PFEEngine(pbs, collateral_inventory=collateral)

    pb = pbs[0]
    required_margin = Decimal("500000")

    print(f"\nPB: {pb.name}")
    print(f"Required Margin: ${required_margin:,.2f}")
    print(f"\nAvailable Collateral:")
    for coll in collateral:
        print(f"  {coll.asset.symbol:6} Qty: {coll.quantity:10} @ ${coll.current_price} = ${coll.value:,.2f}")

    collateral_cost = engine.calculate_collateral_cost(pb.name, required_margin)

    print(f"\nOptimal Collateral Posting:")
    for asset_type, amount in collateral_cost.collateral_used.items():
        print(f"  {asset_type:15} ${amount:>12,.2f}")
    print(f"\nEffective Collateral Cost (ECC): ${collateral_cost.ecc:,.2f}")


def demo_trade_allocation():
    """Demonstrate trade allocation optimization."""
    print("\n" + "=" * 80)
    print("DEMO 4: Trade Allocation Optimization")
    print("=" * 80)

    pbs = create_sample_pbs()
    collateral = create_sample_collateral()
    engine = PFEEngine(pbs, collateral_inventory=collateral)
    allocator = TradeAllocator(pbs)

    trades = create_sample_trades()

    print(f"\nTrades to Allocate: {len(trades)}")
    for trade in trades:
        print(f"  {trade.trade_id:3} {trade.side.value.upper():5} {trade.asset.symbol:6} Qty: {trade.quantity:8} @ ${trade.price}")

    allocation = allocator.allocate(trades, engine)

    print(f"\nAllocation Results:")
    total_cost = Decimal("0.0")
    for pb_name, allocated_trades in allocation.items():
        if allocated_trades:
            positions = [t.to_position() for t in allocated_trades]
            pb_cost = engine.calculate_pb_cost(positions, pb_name)
            total_cost += pb_cost.total
            print(f"\n  {pb_name}:")
            print(f"    Trades: {len(allocated_trades)}")
            print(f"    Margin: ${pb_cost.margin.margin_amount:,.2f}")
            print(f"    Financing: ${pb_cost.financing.total:,.2f}")
            print(f"    Collateral: ${pb_cost.collateral.ecc:,.2f}")
            print(f"    Total: ${pb_cost.total:,.2f}")

    print(f"\n  {'Total Portfolio Cost:':<25} ${total_cost:>12,.2f}")


def demo_stress_testing():
    """Demonstrate stress testing."""
    print("\n" + "=" * 80)
    print("DEMO 5: Stress Testing")
    print("=" * 80)

    pbs = create_sample_pbs()
    collateral = create_sample_collateral()
    engine = PFEEngine(pbs, collateral_inventory=collateral)

    # Create portfolio
    portfolio = Portfolio()
    assets = create_sample_assets()
    positions = [
        Position(assets[0], Decimal("100"), PositionSide.LONG, Decimal("150"), "USD"),
        Position(assets[1], Decimal("200"), PositionSide.LONG, Decimal("300"), "USD"),
        Position(assets[2], Decimal("500"), PositionSide.SHORT, Decimal("200"), "USD"),
    ]

    # Allocate to first PB
    for pos in positions:
        portfolio.add_position(pos, pbs[0].name)

    # Generate scenarios
    scenarios = generate_default_scenarios()

    print(f"\nPortfolio:")
    for pos in positions:
        print(f"  {pos.side.value.upper():5} {pos.asset.symbol:6} Notional: ${pos.notional:,.2f}")

    print(f"\nStress Test Results:")
    results = engine.stress_test(portfolio, scenarios)

    print(f"\n{'Scenario':<20} {'Total Cost':>15} {'Delta':>15}")
    print("-" * 50)
    for scenario_name, costs in results.items():
        total = costs.get("total", costs.get("total_cost", Decimal("0")))
        delta = costs.get("delta", Decimal("0"))
        print(f"{scenario_name:<20} ${total:>14,.2f} ${delta:>14,.2f}")


def main():
    """Run all demos."""
    print("\n" + "=" * 80)
    print("Portfolio Finance & Treasury Optimisation Engine (PFE) - Demo")
    print("=" * 80)

    try:
        demo_margin_calculation()
        demo_financing_costs()
        demo_collateral_optimization()
        demo_trade_allocation()
        demo_stress_testing()

        print("\n" + "=" * 80)
        print("All demos completed successfully!")
        print("=" * 80)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

