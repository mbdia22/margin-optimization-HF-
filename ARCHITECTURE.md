# PFE Architecture Documentation

## Overview

The Portfolio Finance & Treasury Optimisation Engine (PFE) is designed as a modular, extensible system for modeling and optimizing financing and margin requirements for multi-strategy hedge funds.

## Architectural Principles

### 1. Modularity
Each component is self-contained and can be developed, tested, and extended independently:
- **Core**: Data models and base abstractions
- **Margin**: Pluggable margin calculation engines
- **Financing**: Separate calculators for different cost types
- **Collateral**: Independent collateral management system
- **Optimization**: Trade allocation logic separated from cost calculation

### 2. Extensibility
The system is designed to be easily extended:
- **Pluggable Margin Models**: New margin calculators can be added by inheriting from `MarginCalculator`
- **Factory Pattern**: `MarginCalculator.create_calculator()` automatically selects the right calculator
- **Strategy Pattern**: Different algorithms can be swapped (greedy vs LP optimization)

### 3. Type Safety
- Full type hints throughout
- Dataclasses for immutable data structures
- Type checking support via mypy

### 4. Separation of Concerns
- **Models**: Pure data structures (no business logic)
- **Calculators**: Pure functions/classes (no state)
- **Engine**: Orchestration only (delegates to calculators)
- **Optimizers**: Optimization logic separated from calculation

## Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Application Layer                       │
│                    (main.py, user code)                      │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                    PFEEngine (Orchestrator)                  │
│  - Coordinates margin, financing, collateral calculations    │
│  - Provides unified interface                                │
└──────┬──────────────┬──────────────┬──────────────┬─────────┘
       │              │              │              │
┌──────▼──────┐ ┌─────▼──────┐ ┌───▼──────┐ ┌────▼──────┐
│   Margin    │ │ Financing  │ │Collateral│ │Optimization│
│  Engines    │ │ Calculators│ │  Manager │ │  Allocator │
└──────┬──────┘ └─────┬──────┘ └───┬──────┘ └────┬──────┘
       │              │             │             │
┌──────▼──────────────▼─────────────▼─────────────▼──────┐
│                    Core Models                          │
│  Asset, Position, Trade, PrimeBroker, Portfolio, etc.   │
└─────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Core Models (`pfe/core/`)

**Purpose**: Define all data structures used throughout the system.

**Key Classes**:
- `Asset`: Represents a financial instrument
- `Position`: Represents a position in an asset
- `Trade`: Represents a trade to be allocated
- `PrimeBroker`: Configuration for a PB (margin rules, rates, etc.)
- `Portfolio`: Collection of positions with PB allocations
- `MarginRequirement`: Result of margin calculation
- `FinancingCost`: Breakdown of financing costs
- `CollateralCost`: Collateral posting and ECC
- `TotalCost`: Combined cost breakdown

**Design Decisions**:
- Use `Decimal` for all monetary values (precision)
- Use `Enum` for fixed sets (AssetType, PositionSide)
- Dataclasses for immutability and clarity
- Frozen dataclasses where appropriate (Asset)

### 2. Margin Engines (`pfe/margin/`)

**Purpose**: Calculate margin requirements using different methodologies.

**Architecture**:
- `MarginCalculator`: Abstract base class
- Concrete implementations: `HaircutMarginCalculator`, `SpanMarginCalculator`, `SimmMarginCalculator`
- Factory method: `MarginCalculator.create_calculator()` selects based on PB model

**Extensibility**:
```python
class CustomMarginCalculator(MarginCalculator):
    def calculate(self, positions, pb, scenario_shock=None):
        # Your implementation
        pass
```

**Design Decisions**:
- Each calculator is stateless (can be singleton)
- Scenario shocks are optional and handled uniformly
- Breakdown dictionary allows detailed reporting

### 3. Financing Calculators (`pfe/financing/`)

**Purpose**: Calculate various financing costs.

**Components**:
- `RepoFinancingCalculator`: Cost of repo financing for longs
- `BorrowFinancingCalculator`: Stock borrow fees for shorts
- `OpportunityCostCalculator`: Opportunity cost and haircut funding

**Design Decisions**:
- Separate calculators for each cost type (single responsibility)
- Period-based calculation (annualized rates)
- Pure functions where possible

### 4. Collateral Management (`pfe/collateral/`)

**Purpose**: Manage collateral inventory and optimize posting.

**Components**:
- `CollateralManager`: Inventory management and eligibility
- `CollateralOptimizer`: LP-based optimization (optional)

**Design Decisions**:
- Inventory indexed by asset type for fast lookup
- Greedy algorithm as fallback (no LP dependency)
- ECC calculation considers eligibility haircuts

### 5. Optimization (`pfe/optimization/`)

**Purpose**: Optimize trade allocation across PBs.

**Components**:
- `TradeAllocator`: Allocates trades to minimize total cost

**Design Decisions**:
- Greedy algorithm as default (simple, fast)
- LP optimization optional (requires pulp)
- Incremental cost evaluation for each trade

### 6. Main Engine (`pfe/engine.py`)

**Purpose**: Orchestrate all calculations and provide unified interface.

**Key Methods**:
- `calculate_margin()`: Delegate to appropriate margin calculator
- `calculate_financing_cost()`: Aggregate all financing costs
- `calculate_collateral_cost()`: Optimize collateral posting
- `calculate_pb_cost()`: Calculate total cost for a PB
- `calculate_total_cost()`: Aggregate across all PBs
- `stress_test()`: Run scenarios and compute deltas

**Design Decisions**:
- Engine holds PB and collateral references
- Calculators are created on-demand (stateless)
- All methods are pure (no side effects)

### 7. Stress Testing (`pfe/stress/`)

**Purpose**: Generate scenarios and run stress tests.

**Components**:
- `ScenarioGenerator`: Predefined scenario generators
- `generate_default_scenarios()`: Common stress scenarios

**Design Decisions**:
- Scenarios are simple dictionaries (asset_type -> shock)
- Easy to extend with custom scenarios
- Stress test results include baseline and deltas

## Data Flow

### Margin Calculation Flow
```
Position → MarginCalculator → MarginRequirement
                ↓
         (uses PB rules)
```

### Financing Cost Flow
```
Position → RepoCalculator → RepoCost
Position → BorrowCalculator → BorrowCost
MarginRequirement → OpportunityCalculator → OpportunityCost
         ↓
    FinancingCost (aggregated)
```

### Total Cost Flow
```
Portfolio → PFEEngine.calculate_pb_cost()
    ↓
MarginRequirement + FinancingCost + CollateralCost
    ↓
TotalCost
```

### Trade Allocation Flow
```
Trades → TradeAllocator.allocate()
    ↓
For each trade:
    Test allocation to each PB
    Calculate incremental cost
    Choose PB with lowest cost
    ↓
Final allocation (PB -> Trades)
```

## Extension Points

### 1. Adding a New Margin Model

1. Create new calculator class:
```python
class MyMarginCalculator(MarginCalculator):
    def calculate(self, positions, pb, scenario_shock=None):
        # Implementation
        pass
```

2. Register in factory:
```python
# In MarginCalculator.create_calculator()
elif model == "mymodel":
    return MyMarginCalculator()
```

### 2. Adding a New Financing Cost Type

1. Create new calculator:
```python
class MyFinancingCalculator:
    def calculate(self, positions, pb, period_days=1):
        # Implementation
        pass
```

2. Integrate in `PFEEngine.calculate_financing_cost()`

### 3. Custom Optimization Algorithm

1. Extend `TradeAllocator`:
```python
class MyTradeAllocator(TradeAllocator):
    def allocate(self, trades, cost_calculator, allow_partial=False):
        # Your algorithm
        pass
```

### 4. Custom Scenario Generator

1. Add to `ScenarioGenerator`:
```python
@staticmethod
def my_scenario():
    return {"equity": -0.30, "bond": -0.15}
```

## Performance Considerations

1. **Stateless Calculators**: Can be reused across calls
2. **Lazy Evaluation**: Calculators created on-demand
3. **Indexed Collateral**: Fast lookup by asset type
4. **Greedy Fallback**: Works without optimization libraries

## Testing Strategy

1. **Unit Tests**: Each calculator independently
2. **Integration Tests**: Full flows through PFEEngine
3. **Scenario Tests**: Stress testing with known scenarios

## Future Enhancements

1. **Caching**: Cache margin calculations for unchanged positions
2. **Parallelization**: Parallel PB cost calculations
3. **Advanced Optimization**: MIP solver for discrete allocation
4. **Real-time Updates**: Streaming position updates
5. **Historical Analysis**: Track costs over time
6. **Reporting**: Rich reporting and visualization

## Dependencies

- **Core**: None (pure Python)
- **Optional**: `pulp` for LP optimization, `numpy`/`pandas` for data manipulation
- **Type Checking**: `mypy` (optional)
- **Testing**: `pytest` (optional)

## Design Patterns Used

1. **Factory Pattern**: `MarginCalculator.create_calculator()`
2. **Strategy Pattern**: Different margin/optimization algorithms
3. **Template Method**: Base calculator interface
4. **Dependency Injection**: Calculators injected into engine
5. **Builder Pattern**: Portfolio construction

