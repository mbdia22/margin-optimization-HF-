# Portfolio Finance & Treasury Optimisation Engine (PFE)

A fully modular, scalable, and extensible Python system for modeling and optimizing financing and margin requirements for multi-strategy hedge funds.

## Overview

The PFE engine integrates:

1. **Prime Broker (PB) Margin Simulation**
   - Haircut margin calculation
   - SPAN-like scenario-based margin
   - SIMM-style margin (placeholder/extension point)

2. **Financing Cost Modeling**
   - Repo financing costs for long positions
   - Stock-borrow fees for shorts
   - Haircut funding costs
   - Opportunity cost of capital

3. **Collateral Management**
   - Collateral inventory tracking
   - PB eligibility and haircut rules
   - Effective Collateral Cost (ECC) calculation
   - Optimal collateral posting optimization

4. **Trade Booking Optimization**
   - Allocation of trades across multiple PBs
   - Minimizes total required margin + financing costs

5. **Stress Testing**
   - Scenario shock analysis
   - Margin recomputation under stress
   - Delta margin calculation

## Architecture

The system is organized into modular components:

```
pfe/
├── core/              # Core data models and abstractions
├── margin/            # Margin calculation engines (pluggable)
├── financing/         # Financing cost calculators
├── collateral/        # Collateral management and optimization
├── optimization/      # Trade allocation optimizer
├── stress/            # Stress testing utilities
└── engine.py          # Main orchestrator
```

### Key Design Principles

- **Modularity**: Each component is independent and can be extended
- **Pluggable Models**: Different margin models (haircut, SPAN, SIMM) are pluggable
- **Type Safety**: Full type hints throughout
- **Extensibility**: Easy to add new PB models, margin calculators, or optimizers

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Optional: Install optimization libraries
pip install pulp  # For LP optimization
```

## Quick Start

```python
from decimal import Decimal
from pfe.core.models import Asset, AssetType, Position, PositionSide, PrimeBroker
from pfe.engine import PFEEngine

# Create prime broker
pb = PrimeBroker(
    name="PB1",
    margin_model="haircut",
    haircut_rules={"equity": 0.15},
    repo_rates={"USD": 0.03},
    borrow_rates={"AAPL": 0.02},
)

# Create positions
positions = [
    Position(
        Asset("AAPL", AssetType.EQUITY, "USD"),
        Decimal("100"),
        PositionSide.LONG,
        Decimal("150"),
        "USD"
    )
]

# Calculate costs
engine = PFEEngine([pb])
cost = engine.calculate_pb_cost(positions, "PB1")

print(f"Total Cost: ${cost.total:,.2f}")
```

## Running the Demo

```bash
python main.py
```

The demo script showcases:
1. Margin calculation across different PB models
2. Financing cost breakdown
3. Collateral optimization
4. Trade allocation optimization
5. Stress testing

## Core Concepts

### Margin Calculation

Margin is calculated using pluggable calculators:

- **Haircut**: Simple percentage-based margin
- **SPAN**: Scenario-based margin (worst-case loss)
- **SIMM**: Risk-weighted margin (placeholder)

### Financing Costs

- **Repo Cost**: Cost of financing long positions
- **Borrow Cost**: Cost of borrowing stocks for shorts
- **Haircut Funding**: Cost of funding haircut portion
- **Opportunity Cost**: Cost of capital tied up in margin

### Collateral Management

- Tracks collateral inventory
- Calculates eligibility per PB
- Optimizes collateral posting to minimize ECC
- Supports LP-based optimization (if pulp available)

### Trade Allocation

- Allocates trades across multiple PBs
- Minimizes total cost (margin + financing + collateral)
- Uses greedy algorithm (or LP if available)

### Stress Testing

- Applies scenario shocks to portfolio
- Recomputes margin under stress
- Calculates delta margin

## Extending the System

### Adding a New Margin Model

1. Create a new calculator class inheriting from `MarginCalculator`
2. Implement the `calculate()` method
3. Register in `MarginCalculator.create_calculator()`

```python
from pfe.margin.base import MarginCalculator

class CustomMarginCalculator(MarginCalculator):
    def calculate(self, positions, pb, scenario_shock=None):
        # Your implementation
        pass
```

### Adding a New Prime Broker

Simply create a `PrimeBroker` instance with appropriate rules:

```python
pb = PrimeBroker(
    name="NewPB",
    margin_model="haircut",  # or "span", "simm"
    haircut_rules={"equity": 0.12},
    repo_rates={"USD": 0.025},
    # ... other rules
)
```

## Requirements

- Python 3.10+
- numpy, pandas (core)
- pulp (optional, for LP optimization)

## Academic Paper

An academic paper describing the theoretical framework and mathematical foundations of the PFE system is available:

- **PDF**: `Margin_article.pdf` - Compiled version ready to read
- **Source**: `Article.tex` - LaTeX source for editing/recompiling

The paper covers:
- Introduction to margin, financing, and collateral optimization
- Problem statement: heterogeneous prime broker models
- Mathematical framework with formal equations
- Practical implementation workflow
- Literature review

See `docs/README.md` and `docs/THEORY_TO_CODE.md` for details on how the implementation aligns with the theoretical framework.

## License

This is a demonstration system. Modify as needed for your use case.

## Contributing

The system is designed to be extended. Key extension points:

1. Margin calculators (`pfe/margin/`)
2. Financing calculators (`pfe/financing/`)
3. Collateral optimizers (`pfe/collateral/`)
4. Trade allocators (`pfe/optimization/`)

Each module follows clear interfaces and can be extended independently.

