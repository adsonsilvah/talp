(function () {
  "use strict";

  const MOBILE_BREAKPOINT = 640;

  function isMobileViewport() {
    return window.innerWidth <= MOBILE_BREAKPOINT;
  }

  function deepClone(obj) {
    if (obj === undefined || obj === null) return obj;
    try {
      return JSON.parse(JSON.stringify(obj));
    } catch (_err) {
      return obj;
    }
  }

  function wrapText(text, maxChars) {
    if (typeof text !== "string" || !text.trim()) return text;
    if (text.includes("<br>")) {
      return text
        .split("<br>")
        .map((part) => wrapText(part.trim(), maxChars))
        .join("<br>");
    }
    if (text.length <= maxChars) return text;
    const words = text.split(/\s+/);
    const lines = [];
    let current = "";
    for (const word of words) {
      if (!current) {
        current = word;
      } else if (current.length + 1 + word.length <= maxChars) {
        current += " " + word;
      } else {
        lines.push(current);
        current = word;
      }
    }
    if (current) lines.push(current);
    return lines.join("<br>");
  }

  function formatPtNumber(val, isPercent) {
    if (typeof val !== "number" || Number.isNaN(val)) return String(val ?? "");
    if (isPercent) {
      return val.toFixed(1).replace(".", ",") + "%";
    }
    return Math.round(val)
      .toString()
      .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }

  function getTitleText(axis) {
    if (!axis || !axis.title) return "";
    if (typeof axis.title === "string") return axis.title;
    return axis.title.text || "";
  }

  function setAxisTitle(axis, text, fontSize, standoff) {
    if (!text) return;
    axis.title = {
      text: text,
      font: { size: fontSize || 11 },
      standoff: standoff !== undefined ? standoff : 8,
    };
  }

  function setContainerHeight(gd, px) {
    const heightStr = px + "px";
    gd.style.height = heightStr;
    const dashGraph = gd.closest(".dash-graph");
    if (dashGraph && dashGraph !== gd) {
      dashGraph.style.height = heightStr;
    }
  }

  function adaptPie(data, layout) {
    const trace = data[0];
    const labels = trace.labels || [];
    const values = trace.values || [];
    const total = values.reduce((acc, v) => acc + (Number(v) || 0), 0) || 1;
    const isPercent = String(trace.textinfo || "").includes("percent");

    const enrichedLabels = [];
    const insideTexts = [];
    for (let i = 0; i < labels.length; i++) {
      const val = Number(values[i]) || 0;
      const share = (100 * val) / total;
      const formatted = isPercent
        ? formatPtNumber(share, true)
        : formatPtNumber(val, false);
      enrichedLabels.push(labels[i] + " (" + formatted + ")");
      insideTexts.push(share >= 6 ? formatted : "");
    }

    trace.labels = enrichedLabels;
    trace.text = insideTexts;
    trace.textinfo = "text";
    trace.textposition = "inside";
    trace.insidetextorientation = "horizontal";
    trace.textfont = { size: 11, color: "#ffffff", family: "Arial, sans-serif" };
    trace.domain = { x: [0.06, 0.94], y: [0.34, 0.99] };

    layout.height = 415;
    layout.margin = { l: 8, r: 8, t: 10, b: 8 };
    layout.showlegend = true;
    layout.legend = {
      orientation: "v",
      x: 0.5,
      xanchor: "center",
      y: 0.31,
      yanchor: "top",
      font: { size: 11 },
      tracegroupgap: 2,
    };
    return 415;
  }

  function adaptHeatmap(data, layout) {
    const trace = data[0];
    const xCount = (trace.x || []).length;
    const yCount = (trace.y || []).length;
    const isMatrix = xCount >= 5 && yCount >= 5;

    const origCbTitle =
      trace.colorbar && trace.colorbar.title
        ? typeof trace.colorbar.title === "string"
          ? trace.colorbar.title
          : trace.colorbar.title.text || ""
        : "";

    trace.y = (trace.y || []).map((lbl) => wrapText(String(lbl), isMatrix ? 13 : 12));
    if (isMatrix) {
      trace.x = (trace.x || []).map((lbl) => wrapText(String(lbl), 13));
    }

    trace.textfont = { size: isMatrix ? 9.5 : 12 };
    trace.colorbar = {
      orientation: "h",
      x: 0.5,
      xanchor: "center",
      y: isMatrix ? -0.38 : -0.36,
      yanchor: "top",
      len: 0.92,
      thickness: 12,
      tickfont: { size: 10 },
      title: {
        text: origCbTitle,
        side: "top",
        font: { size: 10.5 },
      },
    };

    layout.xaxis = layout.xaxis || {};
    layout.yaxis = layout.yaxis || {};
    layout.xaxis.automargin = true;
    layout.yaxis.automargin = true;
    layout.xaxis.tickfont = { size: isMatrix ? 9.5 : 11 };
    layout.yaxis.tickfont = { size: isMatrix ? 9.5 : 11 };

    const xTitle = getTitleText(layout.xaxis);
    const yTitle = getTitleText(layout.yaxis);

    if (isMatrix) {
      layout.xaxis.dtick = 1;
      layout.xaxis.tickangle = -35;
      setAxisTitle(layout.xaxis, wrapText(xTitle, 32), 10.5, 6);
      setAxisTitle(
        layout.yaxis,
        yTitle.replace(/\s+com IA$/i, ""),
        10.5,
        4
      );
      layout.margin = { l: 8, r: 8, t: 10, b: 155 };
      layout.height = 515;
      return 515;
    } else {
      setAxisTitle(layout.xaxis, wrapText(xTitle, 26), 10.5, 6);
      setAxisTitle(
        layout.yaxis,
        yTitle.replace(/^Finalidade:\s*/i, ""),
        10.5,
        4
      );
      layout.margin = { l: 8, r: 10, t: 12, b: 125 };
      layout.height = 330;
      return 330;
    }
  }

  function adaptSankey(data, layout) {
    const trace = data[0];
    if (trace.node && Array.isArray(trace.node.label)) {
      trace.node.label = trace.node.label.map((lbl) => {
        const compact = String(lbl)
          .replace(/^Gramática:\s*/i, "Gram.: ")
          .replace(/^Redação:\s*/i, "Red.: ")
          .replace(/Parcialmente /gi, "Parc. ");
        return wrapText(compact, 14);
      });
      trace.node.thickness = 12;
      trace.node.pad = 10;
    }
    trace.textfont = { size: 10, color: "#0c3064" };
    layout.margin = { l: 4, r: 4, t: 10, b: 10 };
    layout.height = 460;
    return 460;
  }

  function adaptHorizontalBars(data, layout) {
    const isOverlay = layout.barmode === "overlay";
    const isGrouped = data.length > 1 && !isOverlay;
    const wrapLimit = isOverlay ? 12 : 17;

    let maxVal = 0;
    const uniqueY = new Set();
    for (const trace of data) {
      if (Array.isArray(trace.y)) {
        trace.y = trace.y.map((lbl) => {
          const wrapped = wrapText(String(lbl), wrapLimit);
          uniqueY.add(wrapped);
          return wrapped;
        });
      }
      if (Array.isArray(trace.x)) {
        for (const v of trace.x) {
          if (typeof v === "number" && v > maxVal) maxVal = v;
        }
      }
      if (!isOverlay) {
        trace.textfont = {
          ...(trace.textfont || {}),
          size: isGrouped ? 10 : 10.5,
        };
      }
      if (isGrouped && trace.name) {
        trace.name = wrapText(String(trace.name), 36);
      }
    }

    layout.xaxis = layout.xaxis || {};
    layout.yaxis = layout.yaxis || {};
    layout.yaxis.automargin = true;
    layout.xaxis.automargin = true;
    layout.yaxis.tickfont = { size: 10.5 };
    layout.xaxis.tickfont = { size: 10 };
    layout.xaxis.tickangle = 0;
    layout.xaxis.nticks = 4;

    if (Array.isArray(layout.yaxis.categoryarray)) {
      layout.yaxis.categoryarray = layout.yaxis.categoryarray.map((lbl) =>
        wrapText(String(lbl), wrapLimit)
      );
    }

    // Add headroom for outside bar value labels
    if (!isOverlay && Array.isArray(layout.xaxis.range) && layout.xaxis.range.length === 2) {
      const upper = Number(layout.xaxis.range[1]) || maxVal || 100;
      const needed = Math.max(upper, maxVal * 1.32);
      layout.xaxis.range = [layout.xaxis.range[0], needed];
    }

    const xTitle = getTitleText(layout.xaxis);
    setAxisTitle(layout.xaxis, wrapText(xTitle, 32), 10.5, 8);

    const nCats = uniqueY.size || 5;
    let height;
    if (isOverlay) {
      height = Math.max(440, nCats * 105 + 210);
      layout.margin = { l: 8, r: 16, t: 10, b: 165 };
      layout.legend = {
        ...(layout.legend || {}),
        orientation: "h",
        x: 0,
        y: -0.28,
        yanchor: "top",
        font: { size: 10.5 },
        traceorder: "normal",
      };
    } else if (isGrouped) {
      const hasMultiLineLegend = data.some((t) => String(t.name || "").includes("<br>"));
      const bottomMargin = hasMultiLineLegend ? 140 : 120;
      height = Math.max(460, nCats * 56 + bottomMargin + 40);
      layout.margin = { l: 8, r: 30, t: 12, b: bottomMargin };
      layout.legend = {
        ...(layout.legend || {}),
        orientation: "h",
        x: 0,
        y: hasMultiLineLegend ? -0.22 : -0.24,
        yanchor: "top",
        font: { size: 10.5 },
      };
    } else {
      height = Math.max(340, nCats * 48 + 85);
      layout.margin = { l: 8, r: 36, t: 12, b: 56 };
    }

    layout.height = height;
    return height;
  }

  function adaptVerticalBars(data, layout) {
    const nBars = Array.isArray(data[0].x) ? data[0].x.length : 0;
    const hasLegend = Boolean(layout.showlegend) && data.length > 1;
    let maxVal = 0;
    for (const trace of data) {
      if (Array.isArray(trace.y)) {
        for (const v of trace.y) {
          if (typeof v === "number" && v > maxVal) maxVal = v;
        }
      }
      trace.textfont = {
        ...(trace.textfont || {}),
        size: nBars >= 8 ? 9 : 10.5,
      };
      if (hasLegend && trace.name) {
        trace.name = wrapText(String(trace.name), 34);
      }
    }

    if (Array.isArray(layout.annotations) && layout.annotations.length > 0) {
      layout.annotations = layout.annotations.map((ann) => {
        const copy = { ...ann };
        if (typeof copy.text === "string") {
          copy.text = copy.text.replace(/\s+na redação$/i, "").replace(/\s+na redação\s*(→)$/i, " $1");
        }
        copy.font = { ...(ann.font || {}), size: 9.5 };
        return copy;
      });
    }

    layout.xaxis = layout.xaxis || {};
    layout.yaxis = layout.yaxis || {};
    layout.xaxis.tickfont = { size: nBars >= 8 ? 10 : 11 };
    layout.yaxis.tickfont = { size: 10 };

    if (Array.isArray(layout.yaxis.range) && layout.yaxis.range.length === 2) {
      const upper = Number(layout.yaxis.range[1]) || maxVal;
      layout.yaxis.range = [layout.yaxis.range[0], Math.max(upper, maxVal * 1.24)];
    }

    const xTitle = getTitleText(layout.xaxis);
    const yTitle = getTitleText(layout.yaxis);
    if (xTitle) {
      setAxisTitle(layout.xaxis, wrapText(xTitle, 30), 10.5, 8);
    }
    setAxisTitle(layout.yaxis, wrapText(yTitle, 24), 10.5, 6);

    const hasAnnotations = Array.isArray(layout.annotations) && layout.annotations.length > 0;
    const topMargin = hasAnnotations ? 28 : 24;

    if (hasLegend) {
      const height = 435;
      layout.margin = { l: 10, r: 12, t: topMargin, b: 140 };
      layout.legend = {
        ...(layout.legend || {}),
        orientation: "h",
        x: 0,
        y: -0.27,
        yanchor: "top",
        font: { size: 10.5 },
      };
      layout.height = height;
      return height;
    }

    const bottomMargin = xTitle ? 66 : 42;
    const height = xTitle ? 380 : 350;
    layout.margin = { l: 10, r: 12, t: topMargin, b: bottomMargin };
    layout.height = height;
    return height;
  }

  function adaptBubbleScatter(data, layout) {
    const trace = data[0];
    if (trace.marker && Array.isArray(trace.marker.size)) {
      trace.marker.size = trace.marker.size.map((s) => Math.max(12, Math.round(s * 0.72)));
    } else if (trace.marker && typeof trace.marker.size === "number") {
      trace.marker.size = Math.max(10, trace.marker.size - 3);
    }

    if (Array.isArray(layout.annotations)) {
      layout.annotations = layout.annotations.map((ann) => {
        const copy = { ...ann };
        copy.font = { ...(ann.font || {}), size: 10 };
        if (typeof copy.ax === "number") copy.ax = Math.round(copy.ax * 0.8);
        if (typeof copy.ay === "number") copy.ay = Math.round(copy.ay * 0.85);
        if (copy.text === "ChatGPT") {
          copy.yshift = -12;
          copy.yanchor = "top";
        } else if (copy.text === "QuillBot") {
          copy.xanchor = "left";
          copy.xshift = 10;
          copy.yshift = 0;
          copy.yanchor = "middle";
        } else if (copy.text === "DALI-E (grafia da base)") {
          copy.text = "DALI-E";
        }
        return copy;
      });
    }

    layout.xaxis = layout.xaxis || {};
    layout.yaxis = layout.yaxis || {};
    layout.xaxis.tickfont = { size: 10 };
    layout.yaxis.tickfont = { size: 10 };
    layout.xaxis.nticks = 5;

    const xTitle = getTitleText(layout.xaxis);
    const yTitle = getTitleText(layout.yaxis);
    setAxisTitle(layout.xaxis, wrapText(xTitle, 30), 10.5, 8);
    setAxisTitle(layout.yaxis, wrapText(yTitle, 24), 10.5, 6);

    layout.margin = { l: 8, r: 14, t: 16, b: 68 };
    layout.height = 390;
    return 390;
  }

  function adaptDumbbell(data, layout) {
    const uniqueY = new Set();
    for (const trace of data) {
      if (Array.isArray(trace.y)) {
        trace.y = trace.y.map((lbl) => {
          const wrapped = wrapText(String(lbl), 17);
          uniqueY.add(wrapped);
          return wrapped;
        });
      }
      if (trace.marker) {
        trace.marker = { ...trace.marker, size: 11 };
      }
      if (trace.mode && trace.mode.includes("text")) {
        trace.textfont = { ...(trace.textfont || {}), size: 9.5 };
        trace.cliponaxis = false;
      }
    }

    layout.xaxis = layout.xaxis || {};
    layout.yaxis = layout.yaxis || {};
    layout.yaxis.automargin = true;
    layout.xaxis.automargin = true;
    layout.yaxis.tickfont = { size: 10.5 };
    layout.xaxis.tickfont = { size: 10 };
    layout.xaxis.nticks = 4;
    if (Array.isArray(layout.xaxis.range) && layout.xaxis.range.length === 2) {
      const upper = Number(layout.xaxis.range[1]) || 105;
      layout.xaxis.range = [-Math.max(6, upper * 0.06), Math.max(upper, 108)];
    }

    const xTitle = getTitleText(layout.xaxis);
    setAxisTitle(layout.xaxis, wrapText(xTitle, 32), 10.5, 8);

    const nCats = uniqueY.size || 6;
    const height = Math.max(460, nCats * 56 + 150);
    layout.margin = { l: 8, r: 24, t: 14, b: 125 };
    layout.legend = {
      ...(layout.legend || {}),
      orientation: "h",
      x: 0,
      y: -0.25,
      yanchor: "top",
      font: { size: 10.5 },
    };
    layout.height = height;
    return height;
  }

  function adaptLineChart(data, layout) {
    const hasLegend = Boolean(layout.showlegend) && data.length > 1;
    const nPoints = Array.isArray(data[0].x) ? data[0].x.length : 0;
    const isSlope = nPoints === 2;
    let maxVal = 0;
    for (const trace of data) {
      if (Array.isArray(trace.y)) {
        for (const v of trace.y) {
          if (typeof v === "number" && v > maxVal) maxVal = v;
        }
      }
      if (trace.marker) {
        trace.marker = { ...trace.marker, size: 8 };
      }
      trace.textfont = { ...(trace.textfont || {}), size: 10.5 };
    }

    layout.xaxis = layout.xaxis || {};
    layout.yaxis = layout.yaxis || {};
    layout.xaxis.tickfont = { size: isSlope ? 11 : 10.5 };
    layout.yaxis.tickfont = { size: 10 };
    if (isSlope) {
      layout.xaxis.range = [-0.42, 1.42];
      if (Array.isArray(layout.annotations)) {
        layout.annotations = layout.annotations.map((ann) => ({
          ...ann,
          font: { ...(ann.font || {}), size: 10 },
          xshift: ann.xshift < 0 ? -10 : 10,
        }));
      }
    } else if (Array.isArray(layout.xaxis.range) && layout.xaxis.range.length === 2) {
      layout.xaxis.range = [-0.45, 4.45];
    }
    if (!isSlope && Array.isArray(layout.yaxis.range) && layout.yaxis.range.length === 2) {
      const upper = Number(layout.yaxis.range[1]) || maxVal;
      layout.yaxis.range = [layout.yaxis.range[0], Math.max(upper, maxVal * 1.25)];
    }

    const xTitle = getTitleText(layout.xaxis);
    const yTitle = getTitleText(layout.yaxis);
    if (xTitle) {
      setAxisTitle(layout.xaxis, wrapText(xTitle, 30), 10.5, 8);
    }
    setAxisTitle(layout.yaxis, wrapText(yTitle, 24), 10.5, 6);

    if (hasLegend) {
      const height = isSlope ? 420 : 435;
      layout.margin = { l: 10, r: 14, t: 16, b: isSlope ? 115 : 125 };
      layout.legend = {
        ...(layout.legend || {}),
        orientation: "h",
        x: 0,
        y: isSlope ? -0.18 : -0.26,
        yanchor: "top",
        font: { size: 10.5 },
      };
      layout.height = height;
      return height;
    }

    layout.margin = { l: 10, r: 16, t: 18, b: 64 };
    layout.height = 360;
    return 360;
  }

  function buildMobileFigure(snapshot) {
    const data = deepClone(snapshot.data);
    const layout = deepClone(snapshot.layout);
    layout.font = { ...(layout.font || {}), size: 11 };

    let targetHeight = layout.height || 400;

    if (Array.isArray(data) && data.length > 0) {
      const firstType = data[0].type || "scatter";
      const hasBarH = data.some((t) => t.type === "bar" && t.orientation === "h");
      const hasBarV = data.some((t) => t.type === "bar" && t.orientation !== "h");
      const hasPie = data.some((t) => t.type === "pie");
      const hasHeatmap = data.some((t) => t.type === "heatmap");
      const hasSankey = data.some((t) => t.type === "sankey");
      const isDumbbell =
        data.length >= 3 &&
        data[0].type === "scatter" &&
        data[0].mode === "lines" &&
        data[0].showlegend === false &&
        data.some((t) => t.mode === "markers+text");
      const isBubble =
        data.length === 1 && firstType === "scatter" && data[0].mode === "markers";
      const isLine = data.some(
        (t) =>
          (t.type === "scatter" || !t.type) &&
          String(t.mode || "").includes("lines")
      );

      if (hasPie) {
        targetHeight = adaptPie(data, layout);
      } else if (hasHeatmap) {
        targetHeight = adaptHeatmap(data, layout);
      } else if (hasSankey) {
        targetHeight = adaptSankey(data, layout);
      } else if (hasBarH) {
        targetHeight = adaptHorizontalBars(data, layout);
      } else if (hasBarV) {
        targetHeight = adaptVerticalBars(data, layout);
      } else if (isDumbbell) {
        targetHeight = adaptDumbbell(data, layout);
      } else if (isBubble) {
        targetHeight = adaptBubbleScatter(data, layout);
      } else if (isLine) {
        targetHeight = adaptLineChart(data, layout);
      }
    }

    // Prevent touch-scroll trapping on mobile while keeping tap hover active
    layout.dragmode = false;
    layout.meta = { ...(layout.meta || {}), __mobileAdapted: true };

    return { data, layout, height: targetHeight };
  }

  function replot(gd, data, layout, config, cleanColorbar) {
    gd.__adapting = true;
    if (cleanColorbar) {
      // Remove orphaned colorbar SVG elements before Plotly.react so orientation changes
      // do not leave ghost ticks while preserving Dash's plotly_click/plotly_hover listeners.
      gd.querySelectorAll(".infolayer .colorbar").forEach((el) => el.remove());
    }
    return window.Plotly.react(gd, data, layout, config)
      .catch(() => {})
      .finally(() => {
        gd.__adapting = false;
      });
  }

  function applyResponsiveToPlot(gd) {
    if (!gd || !window.Plotly || !gd.data || !gd.layout) return;
    if (gd.__adapting) return;

    const alreadyAdapted = Boolean(gd.layout.meta && gd.layout.meta.__mobileAdapted);

    // If Dash supplied a brand new desktop figure, capture a fresh desktop snapshot
    if (!alreadyAdapted) {
      const dashGraph = gd.closest(".dash-graph");
      gd.__desktopSnapshot = {
        data: deepClone(gd.data),
        layout: deepClone(gd.layout),
        height:
          (gd.layout && gd.layout.height) ||
          parseInt((dashGraph && dashGraph.style.height) || gd.style.height, 10) ||
          430,
      };
    }

    const mobile = isMobileViewport();
    const hasHeatmap = Array.isArray(gd.data) && gd.data.some((t) => t.type === "heatmap");

    if (mobile && !alreadyAdapted && gd.__desktopSnapshot) {
      const adapted = buildMobileFigure(gd.__desktopSnapshot);
      const config = {
        ...(gd._context || {}),
        responsive: true,
        displayModeBar: false,
      };
      setContainerHeight(gd, adapted.height);
      replot(gd, adapted.data, adapted.layout, config, hasHeatmap);
    } else if (!mobile && alreadyAdapted && gd.__desktopSnapshot) {
      const snap = gd.__desktopSnapshot;
      const restoredData = deepClone(snap.data);
      const restoredLayout = deepClone(snap.layout);
      const config = {
        ...(gd._context || {}),
        responsive: true,
      };
      setContainerHeight(gd, snap.height);
      replot(gd, restoredData, restoredLayout, config, hasHeatmap);
    }
  }

  function bindPlotListenerOnly(gd) {
    if (!gd || gd.__responsiveBound) return;
    gd.__responsiveBound = true;
    if (typeof gd.on === "function") {
      gd.on("plotly_afterplot", function () {
        if (!gd.__adapting) {
          applyResponsiveToPlot(gd);
        }
      });
    }
  }

  function bindPlot(gd) {
    if (!gd) return;
    bindPlotListenerOnly(gd);
    applyResponsiveToPlot(gd);
  }

  function scanPlots() {
    const plots = document.querySelectorAll(".js-plotly-plot");
    plots.forEach((gd) => {
      bindPlot(gd);
      applyResponsiveToPlot(gd);
    });
  }

  let resizeTimer = null;
  function scheduleScan(delay) {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(scanPlots, delay);
  }

  function init() {
    scanPlots();
    const observer = new MutationObserver(() => {
      scheduleScan(80);
    });
    observer.observe(document.body, { childList: true, subtree: true });

    window.addEventListener("resize", () => scheduleScan(150));
    window.addEventListener("orientationchange", () => scheduleScan(200));
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
