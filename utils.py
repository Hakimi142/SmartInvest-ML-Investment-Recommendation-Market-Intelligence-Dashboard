import os
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# ── CSS loader ────────────────────────────────────────────────────────────────
def load_css():
    css_path = os.path.join(os.path.dirname(__file__), "style.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# ── Chart colour palette ───────────────────────────────────────────────────────
BG   = "#080c14"
PAN  = "#0a1120"
GRD  = "#121d2e"
TXT  = "#3d5470"
BLUE = "#3b82f6"
GRN  = "#10b981"
RED  = "#ef4444"
YLW  = "#f59e0b"
ORG  = "#f97316"


# ── Dark theme helper ─────────────────────────────────────────────────────────
def apply_dark_style(fig, axes):
    """Apply consistent dark theme to a matplotlib figure and its axes."""
    fig.patch.set_facecolor(BG)
    ax_list = axes if hasattr(axes, "__iter__") else [axes]
    for ax in ax_list:
        ax.set_facecolor(PAN)
        ax.tick_params(colors=TXT, labelsize=7.5)
        for lbl in ax.get_xticklabels() + ax.get_yticklabels():
            lbl.set_color(TXT)
        ax.title.set_color("#8a9bb5")
        for spine in ax.spines.values():
            spine.set_edgecolor(GRD)
        ax.grid(True, color=GRD, linewidth=0.5, alpha=0.8, linestyle="--")


# ── Legend helper ─────────────────────────────────────────────────────────────
def dark_legend(ax, **kwargs):
    ax.legend(
        fontsize=7.5,
        framealpha=0.15,
        labelcolor="#6a84a0",
        facecolor=PAN,
        edgecolor=GRD,
        **kwargs,
    )
