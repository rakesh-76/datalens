"""Look and feel: styles, the landing hero and chart styling."""
import html
import random

import streamlit as st

COLORS = ["#3FD0C9", "#FFB454", "#FF6B8A", "#8FA8FF", "#A6E07A"]

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=Figtree:wght@400;600&display=swap');
html, body, p, label, button, input, textarea {font-family: 'Figtree', sans-serif;}
h1, h2, h3, .kpi b {font-family: 'Bricolage Grotesque', sans-serif !important;}
.block-container {max-width: 1150px; padding-top: 3rem;}
.block-container:has(.st-key-topbar) {max-width: 100%; padding-left: 2.5rem; padding-right: 2.5rem;}
.hero {text-align: center;}
[data-testid="stHeaderActionElements"] {display: none;}
.brand {font-family: 'Bricolage Grotesque', sans-serif; font-weight: 800; font-size: 1.7rem;}
.st-key-topbar {border-bottom: 1px solid #27405F; padding-bottom: 12px;}
.hero h1 {font-size: clamp(2.6rem, 6vw, 4.6rem); line-height: 1.05; margin: 0;}
.hero p {color: #9DB2C8; font-size: 1.15rem;}
.sheet {position: relative; display: grid; grid-template-columns: repeat(12, 1fr); gap: 4px;
  max-width: 640px; margin: 1.5rem auto; overflow: hidden; padding: 4px;}
.sheet i {height: 22px; border-radius: 3px; background: #1B2F48; animation: found 6s infinite;}
.lens {position: absolute; top: 14px; width: 110px; height: 110px; border-radius: 50%;
  border: 3px solid #E9F1F7; background: rgba(63,208,201,.12); animation: scan 6s ease-in-out infinite;}
@keyframes scan {0%, 100% {left: 0;} 50% {left: calc(100% - 110px);}}
@keyframes found {0%, 70%, 100% {background: #1B2F48;} 35% {background: var(--c);}}
.kpis {display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px;}
.kpi {background: #16263B; border-top: 3px solid var(--c); border-radius: 4px 4px 14px 14px;
  padding: 16px 18px; animation: rise .6s ease both; transition: transform .2s;}
.kpi:hover {transform: translateY(-4px);}
.kpi span {color: #9DB2C8;} .kpi b {display: block; font-size: clamp(1.4rem, 2vw, 1.9rem); white-space: nowrap;}
@keyframes rise {from {opacity: 0; transform: translateY(14px);}}
[class*="st-key-card_"] {background: #16263B; border-radius: 14px; padding: 8px; animation: rise .7s ease both;}
[data-testid="stChatMessage"] {animation: rise .4s ease both;}
[data-testid="stFileUploaderDropzone"] {border: 2px dashed #3FD0C9; padding: 2rem;}
/* compact header */
header[data-testid="stHeader"] {display: none;}
.block-container:has(.st-key-topbar) {padding-top: 1rem; padding-bottom: 9rem;}
.stButton button, .stDownloadButton button {transition: transform .2s, box-shadow .2s, border-color .2s;}
.stButton button:hover, .stDownloadButton button:hover {transform: translateY(-3px);
  border-color: #3FD0C9; box-shadow: 0 8px 20px rgba(63,208,201,.25);}
/* divider between the dashboard and the AI answers */
.ai-divider {height: 3px; margin: 3rem 0 .5rem; border-radius: 3px;
  background: linear-gradient(90deg, transparent, #3FD0C9, #8FA8FF, #FF6B8A, transparent);
  box-shadow: 0 0 22px rgba(143,168,255,.55);}
[data-testid="stChatMessage"] {scroll-margin-top: 5rem;}
/* gradient sparkle on the AI avatar (the first child of its message) */
[data-testid="stChatMessage"]:has([aria-label*="assistant"]) > :first-child [data-testid="stIconMaterial"] {
  background: linear-gradient(135deg, #3FD0C9, #8FA8FF, #FF6B8A);
  -webkit-background-clip: text; background-clip: text; color: transparent !important;}
/* header stays on screen and shrinks as you scroll */
[data-testid="stLayoutWrapper"]:has(> .st-key-topbar) {position: sticky; top: 0; z-index: 90;}
.st-key-topbar {background: rgba(14,27,44,.88); backdrop-filter: blur(12px); padding-top: 12px;}
.brand {transition: font-size .2s;}
@supports (animation-timeline: scroll()) {
  .st-key-topbar {animation: shrink linear both; animation-timeline: scroll(nearest);
    animation-range: 0 140px;}
  .st-key-topbar .brand {animation: small-brand linear both; animation-timeline: scroll(nearest);
    animation-range: 0 140px;}
}
@keyframes shrink {to {padding-top: 10px; padding-bottom: 8px; box-shadow: 0 10px 30px rgba(0,0,0,.45);}}
@keyframes small-brand {to {font-size: 1.25rem;}}
/* floating ask box; suggestions open while it has focus */
.st-key-dock {position: fixed; bottom: 18px; left: 50%; transform: translateX(-50%);
  width: min(880px, 92vw) !important; z-index: 100; gap: 8px;}
.st-key-dock [data-testid="stChatInput"] {border: 2px solid transparent; border-radius: 16px;
  background: linear-gradient(#16263B, #16263B) padding-box,
    linear-gradient(90deg, #3FD0C9, #8FA8FF, #FF6B8A) border-box;
  box-shadow: 0 12px 40px rgba(0,0,0,.6);}
/* Streamlit's inner box has its own border and radius, which clipped the corners */
.st-key-dock [data-testid="stChatInput"] > div, .st-key-dock [data-testid="stChatInput"] > div:focus-within {
  border: none !important; border-radius: 14px !important; background: #16263B !important;}
.st-key-tray {background: #16263B; border: 1px solid #27405F; border-radius: 14px; padding: 12px;
  max-height: 45vh; overflow-y: auto; opacity: 0; visibility: hidden; transform: translateY(12px);
  transition: opacity .25s .15s, transform .25s .15s, visibility 0s .4s;}
.st-key-dock:focus-within .st-key-tray {opacity: 1; visibility: visible;
  transform: none; transition: opacity .25s, transform .25s;}
@media (prefers-reduced-motion: reduce) {* {animation: none !important; transition: none !important;}}
</style>"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    picker = random.Random(7)
    cells = "".join(
        f'<i style="--c:{picker.choice(COLORS)};animation-delay:{(n % 12) * 0.25:.2f}s"></i>'
        for n in range(60)
    )
    st.markdown(
        '<div class="hero"><h1>See what your spreadsheet is saying</h1>'
        "<p>Upload a file, get a dashboard, then ask questions in plain English.</p>"
        f'<div class="sheet">{cells}<div class="lens"></div></div></div>',
        unsafe_allow_html=True,
    )


def kpis(items: list[tuple[str, str]]):
    tiles = "".join(
        f'<div class="kpi" style="--c:{COLORS[i % len(COLORS)]};animation-delay:{i * 0.1}s">'
        f"<span>{html.escape(label)}</span><b>{html.escape(value)}</b></div>"
        for i, (label, value) in enumerate(items)
    )
    st.markdown(f'<div class="kpis">{tiles}</div>', unsafe_allow_html=True)


def divider():
    st.markdown('<div class="ai-divider"></div>', unsafe_allow_html=True)


def scroll_to_latest(nonce: str):
    """Scroll to the newest question and close the suggestions."""
    st.html(
        f"""<script>/* {nonce} */
        setTimeout(() => {{
          document.activeElement?.blur();
          const all = document.querySelectorAll('[data-testid="stChatMessage"]');
          all[all.length - 2]?.scrollIntoView({{behavior: 'smooth', block: 'start'}});
        }}, 250);
        </script>""",
        unsafe_allow_javascript=True,
    )


def style(figure, color: int = 0):
    figure.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=COLORS[color % 5:] + COLORS[: color % 5], font_family="Figtree",
        margin=dict(l=10, r=10, t=50, b=10),
    )
    # Plotly Express fixes trace colors when the figure is made, so override them
    for trace in figure.data:
        if trace.type in ("bar", "histogram", "box"):
            trace.marker.color = COLORS[color % 5]
        elif trace.type == "scatter":
            trace.line.color = trace.marker.color = COLORS[color % 5]
    return figure


def plot(figure, key: str, color: int = 0):
    st.plotly_chart(style(figure, color), key=key, theme=None)
