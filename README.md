<h1 align="center"> Maritime-Cost-Route-Optimization-Analysis 📦


## Overview

This project analyzes supply chain logistics data to **identify cost drivers, visualize routing networks, and optimize transportation costs** using **Linear Programming**. It combines EDA, network visualization, and optimization modeling to simulate real-world logistics decision-making.

---

## Key Objectives

* Analyze shipping, warehousing, and freight costs
* Identify factors influencing transportation cost
* Visualize plant–port routing network
* Build a cost-minimization **Linear Programming model**

---

## Tech Stack

* **Python**, Pandas, NumPy
* **Matplotlib, Seaborn, Plotly**
* **PuLP (Linear Programming)**

---

## What Was Done

* Cleaned and merged multi-sheet supply chain data
* Engineered end-to-end shipment cost
* Performed correlation and cost driver analysis
* Visualized logistics network (Plant ↔ Port)
* Built LP model with supply, demand, and capacity constraints

---

## Key Insights

* Shipment cost is primarily driven by **unit quantity and weight**
* Transportation mode and service level significantly impact cost
* Capacity–demand imbalance can lead to infeasible routing plans
* Optimization models are highly sensitive to constraint design

---

## Optimization Note

The LP model highlights **realistic infeasibility scenarios**, reflecting demand exceeding supply — a valuable operational insight rather than a modeling error.

---

## Future Scope

* Demand–supply balancing
* Multi-period optimization
* Sustainability (CO₂) constraints
* Cost comparison: historical vs optimized

---
