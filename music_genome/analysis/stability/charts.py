"""Aligned comparison plots for the saved stability measurements."""
import altair as alt

from music_genome.atlas_sources import representation_label


def labelled(frame):
    """Keep the same readable row order across all panels."""
    frame = frame.copy()
    frame["Representation"] = frame.space.map(representation_label)
    return frame


def metric_panels(frame, per_edit=False):
    """Use aligned horizontal bars with one clearly labelled scale per metric."""
    frame = labelled(frame.copy())
    if per_edit:
        frame["Audio modification"] = frame.edit.map({"gain": "Gain", "lowpass": "Low-pass filter",
            "noise": "White noise", "pitch": "Pitch shift", "tempo": "Tempo change"})
    row = "Audio modification" if per_edit else "Representation"
    order = frame[row].tolist()
    panels = []
    for index, (field, title, metric) in enumerate([
        ("identity", "Original song recovered", "Original song recovery"),
        ("overlap", "Clean neighbours retained", "Neighbour retention"),
        ("changed_precision", "Edited genre precision@10", "Genre precision@10"),
    ]):
        base = alt.Chart(frame).encode(
            y=alt.Y(row + ":N", sort=order, title=None,
                    axis=alt.Axis(labels=per_edit or index == 0, ticks=False, domain=False, labelLimit=190)),
            tooltip=[row + ":N", alt.Tooltip(field + ":Q", title=title, format=".1%"),
                     alt.Tooltip("clean_precision:Q", title="Clean genre precision@10", format=".1%")])
        bars = base.mark_bar(size=14, cornerRadiusEnd=3).encode(
            x=alt.X(field + ":Q", title="Fraction (%)", scale=alt.Scale(domain=[0, 1.17]),
                    axis=alt.Axis(format=".0%", values=[0, .25, .5, .75, 1])),
            color=alt.value("#65c5ac" if field == "changed_precision" else "#6eb6df"))
        values = base.mark_text(align="left", dx=5, fontSize=11).encode(
            x=alt.datum(1.035), text=alt.Text(field + ":Q", format=".1%"), color=alt.value("#dce4ef"))
        chart = bars + values
        if field == "changed_precision":
            # A gold tick gives the clean baseline beside each edited result.
            baseline = base.mark_tick(color="#f2c879", thickness=3, size=22).encode(x="clean_precision:Q")
            chart = bars + baseline + values
        chart = chart.properties(height=alt.Step(32),
            autosize=alt.AutoSizeParams(type="fit-x", contains="padding")).configure_view(stroke=None)
        panels.append((title, metric, chart))
    return panels


def precision_change(frame):
    """Keep the paired drop and its interval available as a separate comparison."""
    frame = labelled(frame[frame.edit == "All"])
    frame["change_pp"] = frame.precision_change * 100
    frame["low"] = frame.change_ci95.map(lambda v: v[0] * 100)
    frame["high"] = frame.change_ci95.map(lambda v: v[1] * 100)
    base = alt.Chart(frame).encode(y=alt.Y("Representation:N", sort=frame.Representation.tolist(), title=None))
    bars = base.mark_bar(size=12).encode(
        x=alt.X("change_pp:Q", title="Edited − clean genre precision@10 (percentage points)"),
        color=alt.condition(alt.datum.change_pp < 0, alt.value("#e59585"), alt.value("#65c5ac")),
        tooltip=["Representation:N", alt.Tooltip("change_pp:Q", format="+.2f"),
                 alt.Tooltip("low:Q", title="95% lower", format="+.2f"),
                 alt.Tooltip("high:Q", title="95% upper", format="+.2f")])
    interval = base.mark_rule(color="#9daabd", strokeWidth=2).encode(x="low:Q", x2="high:Q")
    zero = alt.Chart(frame).mark_rule(color="#8998ac", strokeDash=[3, 3]).encode(x=alt.datum(0))
    return (bars + interval + zero).properties(height=430).configure_view(stroke=None)


def edit_comparison(frame):
    """Show where the pooled result comes from, using one scale per metric."""
    frame = labelled(frame[frame.edit != "All"])
    frame["change_pp"] = frame.precision_change * 100
    order = list(dict.fromkeys(frame["Representation"]))
    panels = []
    for index, (field, title) in enumerate([
        ("identity", "Original song recovery"), ("overlap", "Clean neighbours retained"),
        ("change_pp", "Genre precision change (pp)"),
    ]):
        percent = field != "change_pp"
        limit = max(1, frame.change_pp.abs().max())
        scale = alt.Scale(domain=[0, 1], scheme="blues") if percent else alt.Scale(
            domain=[-limit, limit], scheme="redblue", domainMid=0)
        chart = alt.Chart(frame).mark_rect().encode(
            y=alt.Y("Representation:N", title=None, sort=order,
                    axis=alt.Axis(labels=index == 0, ticks=False, labelLimit=190)),
            x=alt.X("edit:N", title="Audio modification", axis=alt.Axis(labelAngle=-30)),
            color=alt.Color(field + ":Q", scale=scale,
                legend=alt.Legend(title="Fraction" if percent else "Change (pp)", orient="bottom")),
            tooltip=["Representation:N", "edit:N", alt.Tooltip(field + ":Q", title=title,
                     format=".1%" if percent else "+.2f")])
        panels.append(chart.properties(width=260, height=430, title=title))
    return alt.hconcat(*panels, spacing=20).resolve_scale(color="independent").configure_view(stroke=None)
