# Plotting starter

Adapt this matplotlib example to the task. Matplotlib is optional tooling in the rendering environment, not a dependency of the skill. The example uses synthetic data and numeric time points so it runs without pandas.

```python
import matplotlib.pyplot as plt

GREY, DARK, ACCENT = "#737373", "#404040", "#1F5AA6"
x = [1, 2, 3, 4]
series = {"Focus": [2, 3, 4, 5], "Comparison": [3, 3, 3, 3]}
focus = "Focus"

fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
for name, values in series.items():
    color = ACCENT if name == focus else GREY
    ax.plot(x, values, color=color, lw=3 if name == focus else 1.5)
    ax.annotate(name, (x[-1], values[-1]), xytext=(6, 0),
                textcoords="offset points", color=color, va="center")
ax.margins(x=0.25, y=0.15)  # Room for these endpoint labels; adapt to label length.
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color(GREY)
ax.tick_params(colors=GREY)
ax.grid(False)  # Light gridlines may help dense lookup tasks.
ax.set_title("Focus rose while comparison stayed flat", loc="left", color=DARK)
ax.set_ylabel("Units", color=GREY, rotation=0, loc="top", labelpad=25)
ax.set_xlabel("Quarter", color=GREY, loc="left")
ax.set_xticks(x, ["Q1", "Q2", "Q3", "Q4"])
fig.supxlabel("Source: synthetic example", x=0.01, ha="left", fontsize=8, color=GREY)
# fig.savefig("chart.png", dpi=150)
```

The figure-level source label participates in constrained layout, reserving space below the x-axis label. Keep the synthetic-data caveat when using this example. Inspect the rendered chart at its delivered size. Endpoint labels can still collide when values converge; adjust offsets, use a legend or split panels instead of covering data. Long names need more right-side space. Prefer horizontal text where it fits; a rotated axis title is acceptable when readable. For missing values use gaps, not zeros, and label any estimates. A line chart may use a disclosed non-zero range; this does not change the zero-baseline default for bars.
