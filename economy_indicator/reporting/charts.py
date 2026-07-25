import base64
import datetime
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

LINE_COLOR = "#1a2b4c"
GRID_COLOR = "#e3e7ee"


def line_chart_base64(observations: list[tuple[datetime.date, float]], label: str = "") -> str:
    """Renders a small line chart and returns a data: URI for inline embedding."""
    dates = [d for d, _ in observations]
    values = [v for _, v in observations]

    fig, ax = plt.subplots(figsize=(3.6, 1.1), dpi=140)
    ax.plot(dates, values, color=LINE_COLOR, linewidth=1.4)
    ax.set_facecolor("white")
    ax.grid(True, color=GRID_COLOR, linewidth=0.6)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="both", labelsize=6, length=2)
    if label:
        ax.set_title(label, fontsize=7, loc="left", color="#555")
    fig.tight_layout(pad=0.3)

    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
