# ===============================
# Imports
# ===============================
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
from pulp import *

# ===============================
# Load files
# ===============================
mainFile = pd.ExcelFile("Maritime Route & Cost.xlsx")

# ===============================
# Read all sheets into dictionary
# ===============================
df_dict = {}
for name in mainFile.sheet_names:
    df = mainFile.parse(name)
    df_dict[name] = df

# ===============================
# Check shapes, duplicates, nulls
# ===============================
for df_name, df in df_dict.items():
    print(df_name, df.shape)
    print("Duplicates:", df.duplicated().sum())
    print("Missing:", df.isnull().sum().sum())

# ===============================
# Clean FreightRates
# ===============================
df_dict['FreightRates'] = df_dict['FreightRates'].drop_duplicates()

# ===============================
# Standardize column names
# ===============================
for df in df_dict.values():
    df.columns = [c.strip().replace(" ", "_").replace("/", "_").upper() for c in df.columns]

# ===============================
# Merge + Cost calculation
# ===============================
orderList = df_dict['OrderList']

# One rate per order: a rate applies from its minimum weight up to the next break,
# and the cheapest wins when several share the same break.
rate_keys = ['CARRIER', 'ORIG_PORT_CD', 'DEST_PORT_CD', 'SVC_CD']
rates = (
    df_dict['FreightRates']
    .sort_values(['MINM_WGH_QTY', 'RATE'])
    .drop_duplicates(rate_keys + ['MINM_WGH_QTY'])
)

order_count = len(orderList)
orderList = pd.merge_asof(
    orderList.sort_values('WEIGHT'),
    rates,
    left_on='WEIGHT',
    right_on='MINM_WGH_QTY',
    left_by=['CARRIER', 'ORIGIN_PORT', 'DESTINATION_PORT', 'SERVICE_LEVEL'],
    right_by=rate_keys
)

orderList = orderList.merge(
    df_dict['WhCosts'],
    left_on='PLANT_CODE',
    right_on='WH',
    how='left'
)
assert len(orderList) == order_count, "merges must not duplicate orders"

# Freight is charged by weight, with a minimum charge per order
orderList['FREIGHT_COST'] = (orderList['WEIGHT'] * orderList['RATE']).clip(lower=orderList['MINIMUM_COST'])
orderList['WAREHOUSE_COST'] = orderList['UNIT_QUANTITY'] * orderList['COST_UNIT']
orderList['COST'] = orderList['FREIGHT_COST'] + orderList['WAREHOUSE_COST']

orderList = orderList.dropna()
orderList['ORDER_DATE'] = pd.to_datetime(orderList['ORDER_DATE'])

df_dict['OrderList'] = orderList

# ===============================
# Descriptive statistics
# ===============================
df_dict['OrderList'].describe()
df_dict['FreightRates'].describe()

# ===============================
# Correlation heatmap
# ===============================
corr = df_dict['OrderList'].corr(numeric_only=True)

plt.figure(figsize=(10, 6))
sns.heatmap(corr, annot=True, cmap='coolwarm')
plt.title("Correlation Matrix")
plt.show()

# ===============================
# Freight modes & total cost
# ===============================
print("Freight modes:", df_dict['FreightRates']['MODE_DSC'].unique())
print("Average freight rate:", df_dict['FreightRates']['RATE'].mean())
print("Total cost:")
print(df_dict['OrderList'][['FREIGHT_COST', 'WAREHOUSE_COST', 'COST']].sum())

# ===============================
# Visualizations
# ===============================
plt.figure(figsize=(10, 6))
sns.scatterplot(data=df_dict['OrderList'], x='WEIGHT', y='COST', hue='CARRIER')
plt.show()

# ===============================
# Network visualization
# ===============================
df_plant_ports = df_dict['PlantPorts']
fig = go.Figure()

for _, row in df_plant_ports.iterrows():
    fig.add_trace(go.Scatter(
        x=[row['PLANT_CODE'], row['PORT']],
        y=[1, 0],
        mode='lines+markers',
        hoverinfo='text',
        text=f"Plant: {row['PLANT_CODE']} → Port: {row['PORT']}"
    ))

fig.update_layout(
    title="Plant-Port Connections",
    showlegend=False,
    yaxis=dict(showticklabels=False)
)
fig.show()

# ===============================
# Linear Programming Model
# ===============================
supply_nodes = list(df_dict['WhCosts']['WH'])
demand_nodes = list(df_dict['OrderList']['DESTINATION_PORT'].unique())

# Supply
supply_dict = {}
for node in supply_nodes:
    supply_dict[node] = df_dict['WhCapacities'][
        df_dict['WhCapacities']['PLANT_ID'] == node
    ]['DAILY_CAPACITY'].sum()

# Demand, counted in orders because DAILY_CAPACITY is orders per day
demand_dict = df_dict['OrderList']['DESTINATION_PORT'].value_counts().to_dict()

# Cost dictionary (simplified)
cost_dict = {
    w: {b: 1 for b in demand_nodes}
    for w in supply_nodes
}

# LP Problem
prob = LpProblem("SupplyChainOptimization", LpMinimize)

routes = LpVariable.dicts(
    "Route",
    (supply_nodes, demand_nodes),
    lowBound=0,
    cat=LpInteger
)

prob += lpSum(routes[w][b] * cost_dict[w][b]
              for w in supply_nodes for b in demand_nodes)

for w in supply_nodes:
    prob += lpSum(routes[w][b] for b in demand_nodes) <= supply_dict[w]

for b in demand_nodes:
    prob += lpSum(routes[w][b] for w in supply_nodes) >= demand_dict[b]

prob.solve()

print("Orders to ship:", sum(demand_dict.values()))
print("Daily capacity (orders):", sum(supply_dict.values()))
print("Status:", LpStatus[prob.status])
if prob.status == LpStatusOptimal:
    print("Objective value:", value(prob.objective))
