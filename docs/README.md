# Documentation

This directory contains documentation for the PFE system.

## Academic Paper

**Article.tex** - LaTeX source for the academic paper  
**Margin_article.pdf** - Compiled PDF version

The paper describes the theoretical framework and practical implementation of the Portfolio Finance & Treasury Optimisation Engine.

The paper covers:
- Introduction to margin, financing, and collateral optimization
- Problem statement: heterogeneous prime broker models
- Mathematical framework with formal equations
- Practical implementation workflow
- Literature review

### Quick Access
- **PDF**: `Margin_article.pdf` - Ready to read/share
- **Source**: `Article.tex` - For editing/recompiling

## Implementation Alignment

The PFE implementation (`../pfe/`) directly implements the concepts described in the paper:

### Mathematical Framework → Code

1. **Margin Models** (Section 3.2):
   - Haircut Model → `pfe/margin/haircut.py`
   - SPAN Model → `pfe/margin/span.py`
   - SIMM Model → `pfe/margin/simm.py`

2. **Financing Costs** (Section 3.3):
   - Repo Financing → `pfe/financing/repo.py`
   - Borrow Fees → `pfe/financing/borrow.py`
   - Opportunity Cost → `pfe/financing/opportunity.py`

3. **Collateral Optimization** (Section 3.4):
   - ECC Calculation → `pfe/collateral/manager.py`
   - Optimization → `pfe/collateral/optimizer.py`

4. **Unified Problem** (Section 3.5):
   - Total Cost Minimization → `pfe/engine.py` + `pfe/optimization/allocator.py`

5. **Stress Testing** (Section 4.3):
   - Scenario Analysis → `pfe/stress/scenarios.py`
   - Delta Margin → `pfe/engine.py::stress_test()`

## Building the PDF

To compile the LaTeX article:

```bash
pdflatex Article.tex
bibtex Article  # If using bibliography
pdflatex Article.tex
pdflatex Article.tex
```

Or use an online LaTeX compiler like Overleaf.

## Code Examples from Paper

The paper's mathematical framework maps directly to the codebase:

### Decision Variables
- `x_{i,j}` → Trade allocation in `TradeAllocator`
- `c_{k,j}` → Collateral posting in `CollateralOptimizer`
- `f_{i,j}` → Repo financing in `RepoFinancingCalculator`

### Margin Calculation
```python
# Haircut Model (Equation 3.1)
margin = notional * haircut * position_fraction

# SPAN Model (Equation 3.2)
margin = max(scenario_losses)

# SIMM Model (Equation 3.3)
margin = sqrt(sum(risk_weighted_sensitivities^2))
```

### Total Cost (Equation 3.6)
```python
total_cost = (
    sum(margin_j) +
    sum(repo_costs_i_j) +
    sum(borrow_costs_i) +
    sum(collateral_costs_k_j)
)
```

This is implemented in `PFEEngine.calculate_total_cost()`.

