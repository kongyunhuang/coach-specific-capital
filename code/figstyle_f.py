"""
figstyle_f.py, shared drawing style for the pressing surface figures
============================
White background, ink lines and Arial. Text comes in three levels (a bold name, one bold number, a small gray note),
dark blue is the coach and claret is the club. Smooth diverging surfaces carry very thin white contours, pitch lines
are thin and light, thin brackets with two or three words mark a comparison, and everything is placed in millimeters.
The style is taken from the draw function of pressing_surfaces.py, called the reference pressing-surface figure below.
The module only draws. It reads no data and computes nothing; each figure script fetches its own numbers and takes
colors, font sizes, line widths and markers from here. Importing it sets the matplotlib backend to Agg (text widths
are measured with its renderer).

Semantic colors (one object keeps one color throughout; text uses only INK and GREY, never colored text)
  name            value      meaning
  COACH           #022D5E    the coach, the coach's previous team, the team after the new coach takes over
  COACH_MID       #1D63AA    a second object of the coach family in the same figure (for example previous team next to the coach)
  COACH_LIGHT     #B0D3E4    bands and fills of the coach family, never thin lines or small dots
  CLUB            #640019    the club, the previous coach, the team before the change
  CLUB_MID        #A62A33    a second object of the club family in the same figure
  CLUB_LIGHT      #F9D8C5    bands and fills of the club family, never thin lines or small dots
  INK             #1a1a1a    observed values, body-level text (names and numbers)
  GREY            #7d7d7d    small notes, comparison teams that kept their coach
  LGREY           #b9b9b9    reference lines, the swatch of the comparison side (the other coach's square in the reference figure)
  VLGREY          #ececec    bands
  LINE            #2e2e2e    pitch lines (drawn with an alpha of 0.75)
  NEUTRAL         #FBFAF8    midpoint of the diverging map, near white
  COACH_RAMP and CLUB_RAMP are five steps from dark to light for each family, DIV_COLORS runs in eleven steps from claret
  through near white to dark blue. DIV is the diverging map (claret_blue of the reference figure, negative claret, positive dark blue),
  SEQ_COACH is blue only and SEQ_CLUB claret only, both starting from near white.

Marker conventions
  filled circle   appointment inside the study window      open circle           held-out 2025/26 appointment
  dot             observed value (mark_actual)             short vertical tick   expected value (mark_expected)

Text levels (pt)   names 8 bold (column heads 9 bold), numbers 11 bold (the italic r and equals sign before them 9 regular), notes 6.5 gray
                   (these are the base sizes; all of them are multiplied by TEXT_SCALE, see below)
Text size          TEXT_SCALE is read from the environment variable FIG_TEXT_SCALE, default 1.3, the size printed in the paper.
                   It multiplies every font size here and in figstyle_p; the figure scripts make room for the larger text
                   themselves. FIG_TEXT_SCALE=1 draws at the base sizes.
Line widths (pt)   brackets and column-head rules 0.9, pitch lines 0.45, contours 0.3, arrows 0.6

Input   none
Output  none (imported by the figure scripts; save writes <stem>.png and <stem>.pdf)

Usage
  import figstyle_f as fs
  fs.setup()
  fig, cv = fs.fig_mm(180, 151)                    cv is the whole canvas in millimeters, origin top left
  ax = fs.pitch_mm(fig, 9, 20)                     pitch top left corner at (9, 20) mm, 0.575 mm per yard by default
  im = fs.surface(ax, z, vmax)                     z is a smoothed surface of 80 rows by 120 columns
  fs.bracket_h(cv, 82, 98, 43, label="same coach", value=0.59)
  fs.save(fig, out_dir / "fig_name")              writes fig_name.png (300 dpi) and fig_name.pdf
  FIG_TEXT_SCALE=1 python code/<figure script>.py     draw a figure at the base text size

Last modified 2026-11-27
"""
import os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle

# ---------- semantic colors ----------
INK, GREY, LGREY, VLGREY, LINE = "#1a1a1a", "#7d7d7d", "#b9b9b9", "#ececec", "#2e2e2e"
NEUTRAL = "#FBFAF8"
COACH_RAMP = ["#022D5E", "#0F4583", "#1D63AA", "#6FA6CF", "#B0D3E4"]      # dark to light
CLUB_RAMP = ["#640019", "#A62A33", "#D45B49", "#EDA98F", "#F9D8C5"]       # dark to light
COACH, COACH_MID, COACH_LIGHT = COACH_RAMP[0], COACH_RAMP[2], COACH_RAMP[4]
CLUB, CLUB_MID, CLUB_LIGHT = CLUB_RAMP[0], CLUB_RAMP[1], CLUB_RAMP[4]
DIV_COLORS = CLUB_RAMP + [NEUTRAL] + COACH_RAMP[::-1]
DIV = LinearSegmentedColormap.from_list("claret_blue", DIV_COLORS, N=512)
SEQ_COACH = LinearSegmentedColormap.from_list("coach_blue", [NEUTRAL] + COACH_RAMP[::-1], N=256)
SEQ_CLUB = LinearSegmentedColormap.from_list("club_claret", [NEUTRAL] + CLUB_RAMP[::-1], N=256)

# ---------- font sizes, line widths, pitch size ----------
MM = 1 / 25.4
TEXT_SCALE = float(os.environ.get("FIG_TEXT_SCALE", "1.3"))   # overall multiplier of all font sizes; the default 1.3 gives the figures of the paper, 1 gives the base sizes
FS_HEAD, FS_NAME, FS_NUM, FS_LEAD, FS_NOTE = (v * TEXT_SCALE for v in (9, 8, 11, 9, 6.5))
LW_RULE, LW_PITCH, LW_CONTOUR, LW_ARROW = 0.9, 0.45, 0.3, 0.6
PITCH_YD = 0.575                      # millimeters per yard, a pitch of 69 by 46 mm
PITCH_PAD_X, PITCH_PAD_Y = 3.0, 0.8   # margin left for the goals and the line width, yards
PITCH_ALPHA = 0.75
CONTOUR_STEP, CONTOUR_ALPHA = 0.2, 0.55
R_LEAD = r"$\mathit{r}$ ="            # italic r and equals sign before a correlation


def setup():
    """rcParams. Fonts, PDF font type, true minus sign and math fonts follow the reference figure; the axis settings are not used there and are added in the same spirit for figures with axes"""
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica Neue", "Helvetica"], "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.unicode_minus": True, "savefig.bbox": None, "figure.facecolor": "white", "mathtext.fontset": "custom",
        "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
        "font.size": FS_NOTE, "axes.labelsize": FS_NOTE, "xtick.labelsize": FS_NOTE, "ytick.labelsize": FS_NOTE, "legend.fontsize": FS_NOTE,
        "axes.linewidth": 0.5, "axes.edgecolor": INK, "axes.labelcolor": GREY, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": GREY, "ytick.color": GREY, "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2.0, "ytick.major.size": 2.0,
        "axes.grid": False, "legend.frameon": False})     # lines.solid_capstyle is left alone, changing it alters the joins of the pitch lines


# ---------- millimeter canvas ----------
def fig_mm(width, height):
    """Create a figure of width by height mm and return (fig, cv). cv covers the whole figure in millimeters, origin top left, y downwards, above all other axes"""
    fig = plt.figure(figsize=(width * MM, height * MM)); fig.mm = (float(width), float(height))
    cv = fig.add_axes([0, 0, 1, 1]); cv.set_xlim(0, width); cv.set_ylim(height, 0); cv.axis("off"); cv.set_zorder(5)
    return fig, cv

def _fig(obj): return obj if hasattr(obj, "add_axes") else obj.figure

def _size(fig):
    return getattr(fig, "mm", None) or tuple(float(v) / MM for v in fig.get_size_inches())

def ax_mm(fig, left, top, width, height, **kw):
    """Add axes placed in millimeters, left and top measured from the top left corner of the figure. cv may be passed in place of fig"""
    fig = _fig(fig); W, H = _size(fig)
    return fig.add_axes([left / W, 1 - (top + height) / H, width / W, height / H], **kw)

def text_w(t):
    """Width in millimeters of a text that has already been placed"""
    fig = t.figure
    return t.get_window_extent(fig.canvas.get_renderer()).width / fig.dpi / MM

def fmt(v, nd=2, plus=False):
    """Format a number as a string with a true minus sign; when plus is true, positive numbers get a plus sign"""
    s = f"{v:+.{nd}f}" if plus else f"{v:.{nd}f}"
    return s.replace("-", "−")


# ---------- three text levels ----------
def title(cv, x, y, s, size=FS_NAME, ha="left", **kw):
    """Bold name, y is the baseline. Names inside panels are 8 pt, pass size=FS_HEAD for column heads"""
    return cv.text(x, y, s, fontsize=size, fontweight="bold", color=INK, va="baseline", ha=ha, gid="title", **kw)

def number(cv, x, y, v, size=FS_NUM, ha="left", nd=2, **kw):
    """One bold number, y is the baseline. A number v is written with nd decimals, a string is written as it is"""
    s = v if isinstance(v, str) else fmt(v, nd)
    return cv.text(x, y, s, fontsize=size, fontweight="bold", color=INK, va="baseline", ha=ha, gid="stat", **kw)

def note(cv, x, y, s, size=FS_NOTE, ha="left", color=GREY, **kw):
    """Small gray note, y is the baseline"""
    return cv.text(x, y, s, fontsize=size, color=color, va="baseline", ha=ha, gid="direct_label", **kw)

def stat(cv, x, y, v, lead=R_LEAD, ha="center", nd=2, gap=0.9):
    """A lead symbol (by default italic r and an equals sign, regular weight) followed by a bold number, aligned to x as a whole according to ha. With lead=None only the number is written. Returns the total width in millimeters"""
    if lead is None:
        return text_w(number(cv, x, y, v, ha=ha, nd=nd))
    a = cv.text(x, y, lead, fontsize=FS_LEAD, color=INK, va="baseline", ha="left", gid="stat")
    b = number(cv, x, y, v, nd=nd)
    wa, wb = text_w(a), text_w(b); w = wa + gap + wb
    x0 = {"center": x - w / 2, "right": x - w}.get(ha, x)
    a.set_x(x0); b.set_x(x0 + wa + gap)
    return w

def key(cv, x, y, name, sub=None, color=COACH, box=1.9):
    """Panel name. A small color swatch, a bold name and a gray note after it (seasons and the like). y is the text baseline, x the left edge of the swatch. Returns the Text of the name"""
    cv.add_patch(Rectangle((x, y - 2.05), box, box, fc=color, ec="none"))
    t = title(cv, x + 3.1, y, name)
    if sub: note(cv, x + 3.1 + text_w(t) + 2.0, y, sub)
    return t

def head(cv, x, y, width, s, color=CLUB):
    """Column head. A bold name (9 pt) over a thin colored rule 2.6 mm below the baseline, width long"""
    t = title(cv, x, y, s, size=FS_HEAD)
    cv.plot([x, x + width], [y + 2.6, y + 2.6], color=color, lw=LW_RULE, solid_capstyle="butt")
    return t


# ---------- pitch and surfaces ----------
def pitch_ax(ax, pad_x=PITCH_PAD_X, pad_y=PITCH_PAD_Y):
    """Draw a StatsBomb pitch with mplsoccer on ax (120 by 80 yards, origin top left, y downwards, attacking left to right), line width and alpha as in the reference figure. Returns the Pitch"""
    from mplsoccer import Pitch
    pitch = Pitch(pitch_type="statsbomb", line_color=LINE, linewidth=LW_PITCH, line_alpha=PITCH_ALPHA, line_zorder=3, goal_type="box", goal_alpha=PITCH_ALPHA,
                  pad_left=pad_x, pad_right=pad_x, pad_top=pad_y, pad_bottom=pad_y, spot_scale=0.004)
    pitch.draw(ax=ax)
    ax.set_xlim(-pad_x, 120 + pad_x); ax.set_ylim(80 + pad_y, -pad_y)
    return pitch

def pitch_mm(fig, left, top, yd=PITCH_YD, pad_x=PITCH_PAD_X, pad_y=PITCH_PAD_Y):
    """Place and draw a pitch in millimeters. left and top are the top left corner of the touchlines (margins excluded), yd is millimeters per yard. Returns ax, the pitch covers 120*yd by 80*yd mm"""
    ax = ax_mm(fig, left - pad_x * yd, top - pad_y * yd, (120 + 2 * pad_x) * yd, (80 + 2 * pad_y) * yd)
    pitch_ax(ax, pad_x, pad_y)
    return ax

def surface(ax, z, vmax, vmin=None, cmap=None, step=CONTOUR_STEP, up=4):
    """Draw a smooth surface with thin white contours on a pitch. Rows of z are y (downwards) and columns are x (attacking direction), covering 120 by 80 yards; z must be computed and smoothed beforehand.
    The color scale is symmetric by default (minus vmax to plus vmax, using DIV); for a single-hue map pass vmin=0 and cmap=SEQ_COACH or SEQ_CLUB. step is the contour interval, no line is drawn at 0, and None draws no contours. Returns the imshow object, which can be passed to colorbar_mm"""
    from scipy.ndimage import zoom
    z = zoom(np.asarray(z, dtype=float), up, order=3) if up and up > 1 else np.asarray(z, dtype=float)
    ny, nx = z.shape; gx, gy = (np.arange(nx) + 0.5) * (120 / nx), (np.arange(ny) + 0.5) * (80 / ny)
    vmin = -vmax if vmin is None else vmin
    xl, yl = ax.get_xlim(), ax.get_ylim()
    im = ax.imshow(z, extent=(0, 120, 80, 0), cmap=cmap or DIV, vmin=vmin, vmax=vmax, interpolation="bilinear", zorder=1, aspect="auto")
    if step:
        k = int(np.ceil(max(abs(vmin), abs(vmax), float(np.nanmax(np.abs(z)))) / step))
        levels = [v for v in (round(step * i, 10) for i in range(-k, k + 1) if i != 0) if np.nanmin(z) < v < np.nanmax(z)]
        if levels: ax.contour(gx, gy, z, levels=levels, colors="white", linewidths=LW_CONTOUR, linestyles="solid", alpha=CONTOUR_ALPHA, zorder=2)
    ax.set_xlim(xl); ax.set_ylim(yl)
    return im

def mappable(cmap, vmin, vmax):
    """A mappable for colorbar_mm built from a color map and a value range, for when a color bar is needed without a surface"""
    return ScalarMappable(norm=Normalize(vmin, vmax), cmap=cmap)

def colorbar_mm(cv, im, left, top, width=28.0, height=1.5, lo=None, hi=None, caption=None):
    """The thin color bar of the reference figure, no frame and no ticks, a small gray number at each end and optionally a gray note on the left (the quantity and its unit).
    left and top are the top left corner of the bar in millimeters; when lo and hi are not given, the two ends of the scale are written with one decimal and a sign. Returns the axes of the bar"""
    fig = cv.figure
    cax = ax_mm(fig, left, top, width, height); cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_visible(False); cb.set_ticks([]); cax.set_zorder(6)
    v0, v1 = im.get_clim(); yb = top + height - 0.05
    end = lambda v: "0" if v == 0 else fmt(v, 1, plus=True)
    lo = end(v0) if lo is None else lo; hi = end(v1) if hi is None else hi
    t = note(cv, left - 1.5, yb, lo, ha="right"); note(cv, left + width + 1.5, yb, hi)
    if caption: note(cv, left - 1.5 - text_w(t) - 3.0, yb, caption, ha="right")
    return cax

def attack_note(cv, x, y, label="attack", length=7.1):
    """Attack direction in the footer, small gray text and a thin arrow (the arrow itself carries the information, every pitch is drawn attacking left to right). y is the text baseline"""
    t = note(cv, x, y, label); x0 = x + text_w(t) + 2.24
    cv.annotate("", xy=(x0 + length, y - 0.75), xytext=(x0, y - 0.75), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=LW_ARROW, mutation_scale=5, shrinkA=0, shrinkB=0))
    return t


# ---------- comparison brackets ----------
def bracket_h(cv, x0, x1, y, color=COACH, label=None, value=None, lead=R_LEAD, cap=1.1, nd=2):
    """Horizontal bracket joining a left and a right block (same coach in the reference figure). The note is centered above the line and the number centered below it. value is a number or a string, nothing is written when it is not given"""
    cv.plot([x0, x1], [y, y], color=color, lw=LW_RULE, solid_capstyle="butt")
    for x in (x0, x1): cv.plot([x, x], [y - cap, y + cap], color=color, lw=LW_RULE, solid_capstyle="butt")
    xm = (x0 + x1) / 2
    if label: note(cv, xm, y - 2.2, label, ha="center")
    if value is not None: stat(cv, xm, y + 5.6, value, lead=lead, ha="center", nd=nd)

def bracket_v(cv, x, y0, y1, color=CLUB, label=None, value=None, lead=R_LEAD, cap=1.1, nd=2):
    """Vertical bracket joining an upper and a lower block (same club in the reference figure). The note is right aligned left of the line and the number left aligned right of it, both at the middle of the bracket"""
    cv.plot([x, x], [y0, y1], color=color, lw=LW_RULE, solid_capstyle="butt")
    for y in (y0, y1): cv.plot([x - cap, x + cap], [y, y], color=color, lw=LW_RULE, solid_capstyle="butt")
    yc = (y0 + y1) / 2
    if label: note(cv, x - 2.6, yc + 0.85, label, ha="right")
    if value is not None: stat(cv, x + 2.6, yc + 1.4, value, lead=lead, ha="left", nd=nd)


# ---------- markers ----------
def mark_actual(ax, x, y, color=INK, heldout=False, size=3.4, **kw):
    """Observed value, a dot. Appointments inside the window are filled, heldout=True (held-out 2025/26 appointments) gives an open dot"""
    return ax.plot(x, y, ls="none", color=color, marker="o", ms=size, mfc="white" if heldout else color, mec=color, mew=0.8, **kw)

def mark_expected(ax, x, y, color=GREY, size=7.0, **kw):
    """Expected value, a short vertical tick"""
    return ax.plot(x, y, ls="none", color=color, marker="|", ms=size, mec=color, mew=LW_RULE, **kw)


# ---------- saving ----------
def save(fig, stem, dpi=300, close=True):
    """Save <stem>.png (300 dpi) and <stem>.pdf. stem is a path without extension; its folder is created when missing"""
    stem = Path(stem); stem.parent.mkdir(parents=True, exist_ok=True)
    png, pdf = stem.with_name(stem.name + ".png"), stem.with_name(stem.name + ".pdf")
    fig.savefig(png, dpi=dpi); fig.savefig(pdf)
    print("saved", png); print("saved", pdf)
    if close: plt.close(fig)
