"""
figstyle_p.py, shared style for the result figures of the paper
============================
Extends figstyle_f without changing it; the style was first set in the composite figure of fig3_what_travels.py.
The module only draws. It reads no data and computes no statistics; each figure script fetches its own numbers and
takes font sizes, line widths, spacing, colors and markers from here. Everything is placed in millimeters, cv is the
whole canvas returned by fig_mm (origin top left, y downwards).

Rules of this figure set
  1 Six font sizes only. Panel letters 9 pt bold, panel titles 8.5, names of people and families and numbers 8, axis
    names 7.5, club names and ticks 7, gray notes 6.5; no text in a figure is smaller than 6.5 pt. These are the base
    sizes; all six are multiplied by figstyle_f.TEXT_SCALE (environment variable FIG_TEXT_SCALE, default 1.3, the size
    printed in the paper)
  2 Bold only for panel letters, the one name the reader should see first and the most important pair of numbers in the
    figure; everything else is regular
  3 A figure keeps only names and numbers. Explanations, units, n, tests and P values go into the caption; no full
    sentences, no small arrows pointing at data with a comment
  4 No background blocks, rounded cards, framed legends, title underlines, grids or enlarged headline numbers; grouping
    comes from white space, thin lines and vertical rules along an edge
  5 One meaning per color. Dark blue is the coach (the same coach observed), claret is the club (the reference after a
    change of coach and the permutation distribution), ink is names and numbers, gray is notes
  6 Light shades come only from the same hue. COACH_SOFT marks markers of the same kind with weaker evidence, the three
    layers of BAND_FILL are quantile intervals, both set by the data
  7 Continuous gradients appear only on surfaces (fs.DIV, claret through near white to dark blue, fewer or more than the
    league average); this is the only second meaning of the two hues and the caption states it
  8 One quantity, one drawing. An observed value is a dot with a white edge, the reference mean a heavy long tick, single
    reference values light short ticks, the distribution of a sample a layered shaded hill, and the segment from the dot
    to the reference mean is the reading
  9 Spacing comes as a set. Page margin MARGIN, gaps between panels PANEL_GAP both ways, panel title baseline to content
    top TITLE_GAP, row spacing in whole multiples of ROW, left edges aligned to a few vertical guides, panel letters
    aligned with the left edge of the content
  10 Pitches are always the mplsoccer StatsBomb pitch; the small pitch at the start of a row is the real surface scaled
    down at sixty per cent opacity and serves only as an icon

Constants
  FS_LETTER FS_TITLE FS_NAME FS_AXIS FS_TICK FS_NOTE     font size ladder
  LW_HAIR LW_FINE LW_MARK LW_RULE LW_KEY                  line width ladder, 0.25 to 1.4 pt
  MARGIN PANEL_GAP TITLE_GAP ROW LETTER_DX                spacing units, millimeters
  INK GREY LGREY COACH CLUB CLUB_MID COACH_SOFT           semantic colors and light shades
  BANDS BAND_FILL MOUNT_EDGE VMAX ICON_ALPHA DIV          hill layers, limits of the surface color scale, icon opacity, diverging map
Functions
  setup fig_mm ax_mm text_w fmt save                      passed through from figstyle_f unchanged (rcParams, millimeter canvas, text width, number format, save)
  panel_label name num axis_name small note               panel letter with title, five text levels
  line dot halo tint                                      thin line, dot with a white edge, white halo behind text, tint toward white
  density peak mountain                                   kernel density, its peak, layered shaded hill
  reading ref_marks callout                               reading segment from dot to reference mean, ticks on the reference side, small label with a leader line
  pitch surface icon                                      large pitch, smooth surface, small pitch icon at the start of a row
  bracket labelled_r colorbar ruler                       bracket, correlation under a bracket, color bar with a word at each end, ruler with ticks and axis name

Input   none
Output  none (imported by the figure scripts; save writes <stem>.png and <stem>.pdf)

Usage
  import figstyle_p as fp
  fp.setup()
  fig, cv = fp.fig_mm(180, 120)
  fp.panel_label(cv, fp.MARGIN, 6.8, "a", "Title")
  fp.mountain(cv, xmap, samples, y, 6.0 / fp.peak(samples))       xmap maps values to millimeters
  fp.reading(cv, xmap(observed), xmap(samples.mean()), y)
  fp.ruler(cv, xmap, v0, v1, y_axis, (0.2, 0.4, 0.6), "Style distance (s.d.)")
  fp.save(fig, out_dir / "fig_name")
  A worked example is code/fig3_what_travels.py

Last modified 2026-11-27
"""
import numpy as np
import figstyle_f as fs
from matplotlib.colors import to_rgb
from matplotlib.patches import Polygon
from scipy.stats import gaussian_kde
from scipy.ndimage import zoom

setup, fig_mm, ax_mm, text_w, fmt, save = fs.setup, fs.fig_mm, fs.ax_mm, fs.text_w, fs.fmt, fs.save      # passed through from figstyle_f unchanged
DIV, R_LEAD = fs.DIV, fs.R_LEAD                                           # diverging map, italic r and equals sign before a correlation

FS_LETTER, FS_TITLE, FS_NAME, FS_AXIS, FS_TICK, FS_NOTE = (v * fs.TEXT_SCALE for v in (9, 8.5, 8, 7.5, 7, 6.5))     # panel letter, panel title, names of people and families and numbers, axis name, club names and ticks, gray notes; scaled by fs.TEXT_SCALE (default 1.3)
LW_HAIR, LW_FINE, LW_MARK, LW_RULE, LW_KEY = 0.25, 0.4, 0.6, 0.9, 1.4     # row lines and leader lines, axis lines and light ticks, medium lines, brackets, reading segments and mean lines
MARGIN, PANEL_GAP, TITLE_GAP, ROW, LETTER_DX = 5.0, 8.0, 5.0, 9.0, 5.0    # page margin, gap between panels (same both ways), panel title baseline to content top, unit of row spacing, shift of the title right of the panel letter (millimeters)
INK, GREY, LGREY, COACH, CLUB, CLUB_MID = fs.INK, fs.GREY, fs.LGREY, fs.COACH, fs.CLUB, fs.CLUB_MID
def tint(c, a): return tuple(1 - a * (1 - v) for v in to_rgb(c))            # color c mixed with white in proportion a, a low-saturation light shade of the same hue
COACH_SOFT = fs.COACH_RAMP[3]                                             # one step lighter in the coach family, for markers that do not reach the 5% level of the permutation distribution
BANDS = (0.95, 0.80, 0.50)                                                # central intervals of the hill layers, outer to inner
BAND_FILL = [tint(CLUB, a) for a in (0.10, 0.21, 0.36)]                   # matching BANDS, the outermost layer lightest
MOUNT_EDGE = tint(CLUB, 0.62)                                             # outline of the hill, a little darker than the darkest layer
VMAX = 0.8                                                                # limits of the pressing surface color scale, as in the reference figure drawn by pressing_surfaces.py
ICON_ALPHA = 0.6                                                          # opacity of the small pitch at the start of a row, so that the reading in the row is seen first

def _txt(cv, x, y, s, size, color=INK, ha="left", bold=False, gid="direct_label", **kw):
    return cv.text(x, y, s, fontsize=size, fontweight="bold" if bold else "normal", color=color, va="baseline", ha=ha, gid=gid, **kw)
def name(cv, x, y, s, ha="left", bold=False, **kw): return _txt(cv, x, y, s, FS_NAME, ha=ha, bold=bold, gid="title", **kw)       # names of people and families
def num(cv, x, y, v, ha="left", bold=False, nd=2): return _txt(cv, x, y, v if isinstance(v, str) else fs.fmt(v, nd), FS_NAME, ha=ha, bold=bold, gid="stat")
def axis_name(cv, x, y, s, ha="center"): return _txt(cv, x, y, s, FS_AXIS, ha=ha)
def small(cv, x, y, s, ha="left", color=GREY, **kw): return _txt(cv, x, y, s, FS_TICK, color=color, ha=ha, **kw)                 # club names and ticks
def note(cv, x, y, s, ha="left", color=GREY, **kw): return _txt(cv, x, y, s, FS_NOTE, color=color, ha=ha, **kw)                  # the smallest level
def panel_label(cv, x, y, letter, title=None):
    """Panel letter (bold lower case) with panel title, left edge of the letter at x, title shifted right by LETTER_DX"""
    cv.text(x, y, letter, fontsize=FS_LETTER, fontweight="bold", color=INK, va="baseline", ha="left")
    return _txt(cv, x + LETTER_DX, y, title, FS_TITLE, gid="title") if title else None
def line(cv, xs, ys, color=GREY, lw=LW_FINE, cap="butt", z=2, **kw): return cv.plot(xs, ys, color=color, lw=lw, solid_capstyle=cap, zorder=z, **kw)
def dot(cv, x, y, color=COACH, size=5.6, z=8): return cv.plot(x, y, ls="none", color=color, marker="o", ms=size, mfc=color, mec="white", mew=0.6, zorder=z)
def halo(t, lw=1.6):
    """Give small text lying on a line a white halo, so that the line breaks behind the text"""
    import matplotlib.patheffects as pe
    t.set_path_effects([pe.withStroke(linewidth=lw, foreground="white")]); return t

def density(values, n=1600, bw=0.24):
    """Kernel density of a sample (density per unit of the horizontal axis). The bandwidth is on the wide side for a smooth outline, the grid is dense, and both ends extend until the density falls below two thousandths of the peak, so the outline meets the baseline naturally"""
    h = bw * float(np.std(values)); g = np.linspace(values.min() - 3 * h, values.max() + 3 * h, n); d = gaussian_kde(values, bw_method=bw)(g)
    keep = d >= 0.002 * d.max(); return g[keep], d[keep]
def mountain(cv, xmap, values, y, k):
    """Layered shaded hill standing on baseline y, its height the density times k (millimeters). Three layers follow the central intervals in BANDS, the middle 50% darkest, only the outline beyond 95%;
    the outline is one thin line with no stroke along the baseline; the sample mean is a thin white line through the hill. Hills drawn with the same k have equal areas"""
    g, d = density(values); xs, yt = np.asarray(xmap(g), float), y - d * k
    for pc, col in zip(BANDS, BAND_FILL):
        a, b = np.quantile(values, [(1 - pc) / 2, (1 + pc) / 2]); m = (g >= a) & (g <= b)
        cv.add_patch(Polygon(np.c_[np.r_[xs[m], xs[m][::-1]], np.r_[yt[m], np.full(m.sum(), y)]], closed=True, lw=0, fc=col, zorder=2))
    mu = float(values.mean()); xm = float(xmap(mu)); line(cv, [xm, xm], [y, y - float(np.interp(mu, g, d)) * k], color="white", lw=LW_MARK, z=2.5)
    cv.plot(xs, yt, color=MOUNT_EDGE, lw=0.35, solid_capstyle="round", solid_joinstyle="round", zorder=3)
def peak(values): return float(density(values)[1].max())                  # used to set the hill height, k equals the desired peak height divided by this

def reading(cv, x_obs, x_ref, y, color=None, size=5.6):
    """Reading, a segment from the observed dot to the reference value (the mean after a change of coach). The dot is in the coach color; the segment is in the coach color when the dot lies left of the reference and in the club color when it lies right of it"""
    line(cv, [x_obs, x_ref], [y, y], color=color or (COACH if x_obs < x_ref else CLUB), lw=LW_KEY, z=6, cap="round"); dot(cv, x_obs, y, color=color or COACH, size=size)
def ref_marks(cv, xs_each, sides, x_mean, y, h=1.9, half_mean=2.9):
    """Markers on the reference side. One light short tick per value, drawn above the row line when sides is 0 and below it when sides is 1; one heavy long tick for the mean"""
    for x, k in zip(xs_each, sides): line(cv, [x, x], [y - h, y] if k == 0 else [y, y + h], color=CLUB_MID, lw=LW_FINE + 0.15, z=4)
    line(cv, [x_mean] * 2, [y - half_mean, y + half_mean], color=CLUB, lw=LW_KEY, z=5)
def callout(cv, x, y, y_label, s, side=1):
    """Small label with a leader line. A thin bent line runs down from the marker at (x, y) to the row y_label; with side 1 the text is on the right (left aligned), with side -1 on the left (right aligned). Returns the Text"""
    line(cv, [x, x, x + 0.8 * side], [y + 0.9, y_label - 0.85, y_label - 0.85], color=GREY, lw=LW_HAIR, z=5)
    return halo(note(cv, x + 1.4 * side, y_label, s, color=INK, ha="left" if side > 0 else "right"))

def pitch(fig, left, top, yd, lw=0.35, alpha=0.75, goal="box", pad_x=3.0, pad_y=0.8):
    """Place an mplsoccer StatsBomb pitch in millimeters (120 by 80 yards, origin top left, y downwards, attacking left to right); left and top are the top left corner of the touchlines, yd is millimeters per yard"""
    from mplsoccer import Pitch
    ax = fs.ax_mm(fig, left - pad_x * yd, top - pad_y * yd, (120 + 2 * pad_x) * yd, (80 + 2 * pad_y) * yd)
    Pitch(pitch_type="statsbomb", line_color=fs.LINE, linewidth=lw, line_alpha=alpha, line_zorder=3, goal_type=goal, goal_alpha=alpha,
          pad_left=pad_x, pad_right=pad_x, pad_top=pad_y, pad_bottom=pad_y, spot_scale=0.004).draw(ax=ax)
    ax.set_xlim(-pad_x, 120 + pad_x); ax.set_ylim(80 + pad_y, -pad_y)
    return ax
def surface(ax, z, vmax=VMAX, lw_contour=0.25, step=0.2, up=4, alpha=1.0):
    """Smooth surface with thin white contours, drawn as in figstyle_f.surface (diverging map fs.DIV, minus vmax to plus vmax). step=None draws no contours, an alpha below 1 fades the whole surface"""
    z = zoom(np.asarray(z, float), up, order=3); ny, nx = z.shape; gx, gy = (np.arange(nx) + 0.5) * (120 / nx), (np.arange(ny) + 0.5) * (80 / ny)
    xl, yl = ax.get_xlim(), ax.get_ylim()
    im = ax.imshow(z, extent=(0, 120, 80, 0), cmap=fs.DIV, vmin=-vmax, vmax=vmax, interpolation="bilinear", zorder=1, aspect="auto", alpha=alpha)
    if step:
        k = int(np.ceil(max(vmax, float(np.abs(z).max())) / step)); levels = [v for v in (round(step * i, 10) for i in range(-k, k + 1) if i != 0) if z.min() < v < z.max()]
        if levels: ax.contour(gx, gy, z, levels=levels, colors="white", linewidths=lw_contour, linestyles="solid", alpha=0.55, zorder=2)
    ax.set_xlim(xl); ax.set_ylim(yl); return im
def icon(cv, x, top, z, width, vmax=VMAX):
    """Small pitch icon at the start of a row, the real surface scaled down and faded, without contours. x and top are the top left corner, width is the pitch width (millimeters). Returns the icon height"""
    ax = pitch(cv.figure, x, top, width / 120, lw=0.25, alpha=0.45, goal="line", pad_x=0.8, pad_y=0.8); surface(ax, z, vmax=vmax, step=None, up=2, alpha=ICON_ALPHA)
    return width * 80 / 120
def bracket(cv, xa, xb, y, color, lw=LW_MARK, rise=2.1):
    """Bracket joining two plots, the horizontal line at y, both ends turned up by rise millimeters"""
    line(cv, [xa, xa, xb, xb], [y - rise, y, y, y - rise], color=color, lw=lw, solid_joinstyle="miter")
def labelled_r(cv, xm, y, label, v):
    """The row under a bracket, a gray note, italic r with equals sign and the number, centered on xm as a whole"""
    tl = note(cv, xm, y, label); a = _txt(cv, xm, y, fs.R_LEAD, FS_NAME, gid="stat"); b = num(cv, xm, y, v)
    wl, wa, wb = fs.text_w(tl), fs.text_w(a), fs.text_w(b); x0 = xm - (wl + 1.9 + wa + 0.7 + wb) / 2
    tl.set_x(x0); a.set_x(x0 + wl + 1.9); b.set_x(x0 + wl + 1.9 + wa + 0.7)
def colorbar(cv, right, y, lo="fewer", hi="more", mid=None, width=16.0, height=1.3):
    """Thin diverging color bar, the right-hand word right aligned at right, y the baseline of the end words; one word at each end, the middle word written under the bar"""
    t = note(cv, right, y, hi, ha="right"); x1 = right - fs.text_w(t) - 1.3; x0 = x1 - width
    cax = fs.ax_mm(cv.figure, x0, y - 1.55, width, height); cax.imshow(np.linspace(-1, 1, 256)[None, :], cmap=fs.DIV, aspect="auto"); cax.axis("off"); cax.set_zorder(6)
    note(cv, x0 - 1.3, y, lo, ha="right")
    if mid: note(cv, (x0 + x1) / 2, y + 3.1, mid, ha="center")
def ruler(cv, xmap, v0, v1, y, major, title, minor=(), nd=1):
    """Ruler, a horizontal line with ticks and an axis name. xmap maps values to millimeters, v0 and v1 are the values at the two ends of the line, major ticks are labeled, minor ticks are short marks only"""
    line(cv, [float(xmap(v0)), float(xmap(v1))], [y, y], color=INK, lw=LW_FINE, z=3)
    for v in minor: line(cv, [float(xmap(v))] * 2, [y, y + 0.6], color=INK, lw=LW_FINE, z=3)
    for v in major: line(cv, [float(xmap(v))] * 2, [y, y + 1.0], color=INK, lw=LW_FINE, z=3); small(cv, float(xmap(v)), y + 5.3, fs.fmt(v, nd), ha="center")
    return axis_name(cv, (float(xmap(v0)) + float(xmap(v1))) / 2, y + 9.7, title)
