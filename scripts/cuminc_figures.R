# -----------------------------------------------------------------------------
# Cumulative incidence of first treatment by cluster: website figures
#
# Produces data/ALLCASES_cluster_cuminc_cluster_<k>.png for k = 1..7.
# Each figure shows all seven clusters; cluster k is highlighted (full colour,
# 95% CI band, censoring ticks) and the other six recede as context.
#
# Input: the tidycmprsk::cuminc() fit used for data/endpoint_bcll.csv
#        (time in months, strata = cluster 1..7).
#
# Requires: tidycmprsk, ggplot2, dplyr (and ragg for the nicest PNGs).
# -----------------------------------------------------------------------------

suppressPackageStartupMessages({
  library(tidycmprsk)
  library(ggplot2)
  library(dplyr)
})

# Cluster colours: same hues as the decision tree (data/decision_tree_new.png),
# deepened slightly so thin lines stay visible on white.
CLUSTER_COLS <- c(
  "1" = "#3E9BD6",  # sky blue
  "2" = "#D9A200",  # gold
  "3" = "#B9659F",  # orchid
  "4" = "#4C9A23",  # green
  "5" = "#2F4F95",  # steel blue
  "6" = "#E46F17",  # orange
  "7" = "#B5121B"   # crimson
)

INK      <- "#1F2328"  # titles
INK_SOFT <- "#5B6169"  # axis text and labels

# Blend a colour towards white (used for the context curves).
tint <- function(col, amount = 0.55) {
  m <- grDevices::col2rgb(col) / 255
  m <- m + (1 - m) * amount
  grDevices::rgb(m[1, ], m[2, ], m[3, ])
}

# Turn (time, low, high) rows into a right-continuous step ribbon.
step_ribbon <- function(d) {
  d <- d[order(d$time), ]
  n <- nrow(d)
  if (n < 2) return(data.frame(time = d$time, lo = d$conf.low, hi = d$conf.high))
  data.frame(
    time = c(d$time[1], rep(d$time[-1], each = 2)),
    lo   = c(d$conf.low[1],  as.vector(rbind(d$conf.low[-n],  d$conf.low[-1]))),
    hi   = c(d$conf.high[1], as.vector(rbind(d$conf.high[-n], d$conf.high[-1])))
  )
}

# Place a label just right of each curve's end. If another curve or label is in
# the way, move it to the nearest free height (a leader line joins it to the
# curve end).
#   clear: half the label height plus line thickness, in y units (0-1)
#   width: label width in x units (months)
end_labels <- function(curves, priority = NULL, x_pad = 3.5, clear = 0.042,
                       width = 5.5, search = seq(0, 0.15, by = 0.015)) {
  ends <- curves |>
    group_by(cluster) |>
    slice_max(time, n = 1, with_ties = FALSE) |>
    ungroup() |>
    transmute(cluster, x_end = time, y_end = estimate,
              x = time + x_pad, y = estimate)
  # every curve as a step function; cumulative incidence never decreases, so a
  # curve's values across a label's span lie between its values at the two edges
  steps <- split(curves[c("time", "estimate")], curves$cluster, drop = TRUE)
  value_at <- function(s, t) {
    if (t > max(s$time)) t <- max(s$time)
    s$estimate[findInterval(t, s$time)]
  }
  # place the highlighted label first, then from the top down
  first <- if (is.null(priority)) "" else as.character(priority)
  ord <- order(as.character(ends$cluster) != first, -ends$y_end)
  placed <- ends[0, ]
  for (i in ord) {
    e <- ends[i, ]
    blocking <- lapply(steps[names(steps) != as.character(e$cluster)], function(s) {
      if (min(s$time) > e$x + width || max(s$time) < e$x) return(NULL)  # not under the label
      c(value_at(s, e$x), value_at(s, e$x + width))
    })
    blocking <- Filter(Negate(is.null), blocking)
    for (dy in c(0, rbind(-search[-1], search[-1]))) {
      cand <- e$y_end + dy
      if (cand < clear || cand > 1) next
      hits_curve <- any(vapply(blocking, function(v) cand > v[1] - clear && cand < v[2] + clear,
                               logical(1)))
      hits_label <- any(abs(placed$x - e$x) < width + 1 & abs(placed$y - cand) < 1.8 * clear)
      if (!hits_curve && !hits_label) { e$y <- cand; break }
    }
    placed <- bind_rows(placed, e)
  }
  placed
}

#' Cumulative incidence plot with one cluster highlighted.
#'
#' Standard axes (x and y axis lines meeting at the origin, with tick marks),
#' no background grid.
#'
#' @param curves tidy(fit) rows for the outcome of interest, with a `cluster`
#'   factor column (levels "1".."7").
#' @param highlight cluster to highlight, e.g. "3".
#' @param base_family font family; "sans" maps to Arial/Helvetica on most systems.
plot_cuminc <- function(curves, highlight, base_family = "sans",
                        x_max = 240, x_step = 24) {
  highlight <- as.character(highlight)
  lv  <- levels(curves$cluster)
  is_hl <- lv == highlight
  axis_ink <- "#2B2F33"

  # colours actually drawn: full colour for the highlight, tints for context
  draw_cols <- ifelse(is_hl, CLUSTER_COLS[lv], tint(CLUSTER_COLS[lv]))
  names(draw_cols) <- lv

  # time 0 rows carry NA confidence limits; the estimate there is 0
  curves <- curves |>
    filter(!is.na(estimate)) |>
    mutate(conf.low  = coalesce(conf.low,  estimate),
           conf.high = coalesce(conf.high, estimate))

  context <- filter(curves, cluster != highlight)
  focus   <- filter(curves, cluster == highlight)
  ribbon  <- step_ribbon(focus)
  censor  <- filter(curves, n.censor > 0)
  labels  <- end_labels(curves, priority = highlight)

  # legend: "Cluster  1 2 3 ..." with the highlighted number in bold
  legend_labels <- parse(text = ifelse(is_hl, sprintf("bold('%s')", lv), sprintf("'%s'", lv)))

  ggplot(mapping = aes(time, estimate, colour = cluster)) +
    # context clusters
    geom_step(data = context, linewidth = 0.9, direction = "hv") +
    geom_linerange(data = filter(censor, cluster != highlight),
                   aes(ymin = estimate - 0.011, ymax = estimate + 0.011),
                   linewidth = 0.45, show.legend = FALSE) +
    # highlighted cluster
    geom_ribbon(data = ribbon, aes(x = time, ymin = lo, ymax = hi),
                inherit.aes = FALSE, fill = CLUSTER_COLS[[highlight]], alpha = 0.15) +
    geom_step(data = focus, linewidth = 1.7, direction = "hv") +
    geom_linerange(data = filter(censor, cluster == highlight),
                   aes(ymin = estimate - 0.017, ymax = estimate + 0.017),
                   linewidth = 0.55, show.legend = FALSE) +
    # cluster number at each curve end (identity does not rely on colour alone)
    geom_segment(data = filter(labels, abs(y - y_end) > 1e-9),
                 aes(x = x_end + 0.8, xend = x - 1, y = y_end, yend = y),
                 inherit.aes = FALSE, colour = "#A9AEB5", linewidth = 0.45) +
    geom_text(data = labels,
              aes(x = x, y = y, label = cluster,
                  fontface = ifelse(cluster == highlight, "bold", "plain")),
              inherit.aes = FALSE, hjust = 0, size = 4.7, colour = INK_SOFT,
              family = base_family) +
    scale_colour_manual(values = draw_cols, breaks = lv, labels = legend_labels,
                        name = "Cluster") +
    # axes start exactly at 0 so the x and y axis lines meet at the origin
    scale_x_continuous(breaks = seq(0, x_max, x_step),
                       expand = expansion(mult = c(0, 0.02))) +
    scale_y_continuous(labels = function(x) paste0(round(x * 100), "%"),
                       breaks = seq(0, 1, 0.25),
                       expand = expansion(mult = c(0, 0.03))) +
    coord_cartesian(xlim = c(0, x_max), ylim = c(0, 1), clip = "off") +
    guides(colour = guide_legend(nrow = 1, override.aes = list(
      linewidth = ifelse(is_hl, 2.4, 1.4)))) +
    labs(x = "Time from diagnosis/presentation (months)",
         y = "Cumulative incidence of treatment") +
    theme_classic(base_size = 14, base_family = base_family) +
    theme(
      panel.grid         = element_blank(),
      axis.line          = element_line(colour = axis_ink, linewidth = 0.8),
      axis.ticks         = element_line(colour = axis_ink, linewidth = 0.8),
      axis.ticks.length  = unit(5, "pt"),
      axis.text          = element_text(colour = INK_SOFT, size = 13.5),
      axis.title         = element_text(colour = INK, size = 15),
      axis.title.x       = element_text(margin = margin(t = 9)),
      axis.title.y       = element_text(margin = margin(r = 9)),
      legend.position    = "top",
      legend.justification = "left",
      legend.title       = element_text(colour = INK, size = 13.5, margin = margin(r = 8)),
      legend.text        = element_text(colour = INK, size = 13.5,
                                        margin = margin(l = 4, r = 12)),
      legend.key.width   = unit(24, "pt"),
      legend.margin      = margin(0, 0, 4, 0),
      plot.margin        = margin(10, 28, 10, 10)
    ) +
    # align the legend with the plot's left edge (theme element added in ggplot2 3.5.0)
    if (utils::packageVersion("ggplot2") >= "3.5.0") theme(legend.location = "plot")
}

#' Write one PNG per cluster.
save_cuminc_figures <- function(curves, out_dir = "data", width = 8, height = 4.6,
                                dpi = 250, ...) {
  dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
  device <- if (requireNamespace("ragg", quietly = TRUE)) ragg::agg_png else "png"
  for (k in levels(curves$cluster)) {
    p <- plot_cuminc(curves, highlight = k, ...)
    f <- file.path(out_dir, sprintf("ALLCASES_cluster_cuminc_cluster_%s.png", k))
    ggsave(f, p, width = width, height = height, dpi = dpi, device = device, bg = "white")
    message("wrote ", f)
  }
}

#' Read curves digitized from the original figures
#' (scripts/digitize_cuminc_figures.py): cluster, time, estimate, conf.low,
#' conf.high, n.censor.
curves_from_csv <- function(path) {
  utils::read.csv(path, check.names = FALSE) |>
    mutate(cluster = factor(as.character(cluster), levels = names(CLUSTER_COLS))) |>
    arrange(cluster, time)
}

#' tidy() a cuminc fit and keep the outcome of interest.
#'
#' @param outcome event level to plot. Default: the first event level of the
#'   status factor (the level right after censoring), i.e. treatment.
#'   Note tidy() lists outcomes alphabetically, so don't rely on its order.
curves_from_fit <- function(fit, outcome = NULL) {
  if (is.null(outcome)) outcome <- names(fit$failcode)[1]
  message("plotting outcome: ", outcome)
  tidycmprsk::tidy(fit) |>
    filter(outcome == !!outcome) |>
    # accept strata labelled "3", "Cluster 3", "cluster=3", ...
    mutate(cluster = factor(sub("^.*?(\\d+)$", "\\1", as.character(strata)),
                            levels = names(CLUSTER_COLS))) |>
    # tidy() reports every cluster at every time point of the whole cohort;
    # stop each curve at that cluster's own last event or censoring time.
    group_by(cluster) |>
    filter(time <= max(time[n.event > 0 | n.censor > 0], 0)) |>
    ungroup() |>
    filter(!is.na(estimate))
}

# ---- Run ---------------------------------------------------------------------
#   From the cuminc() fit (preferred):
#     Rscript scripts/cuminc_figures.R
#   From curves digitized off the original figures (stand-in until then):
#     Rscript scripts/cuminc_figures.R data/cuminc_curves_digitized.csv
if (sys.nframe() == 0L) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) && grepl("\\.csv$", args[1])) {
    curves <- curves_from_csv(args[1])
  } else {
    # Replace this with however you build the fit behind endpoint_bcll.csv, e.g.
    #   fit <- cuminc(Surv(ttft_months, status) ~ cluster, data = patients)
    # where `status` is a factor: censored first, then treatment (then competing events).
    fit <- readRDS("cuminc_fit.rds")
    curves <- curves_from_fit(fit)
  }
  save_cuminc_figures(curves, out_dir = "data")
}
