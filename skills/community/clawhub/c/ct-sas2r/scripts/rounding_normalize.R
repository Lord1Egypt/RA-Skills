# rounding_normalize.R -- Replicate SAS "round half away from zero" in R.
#
# SAS ROUND(): 0.5 -> 1, -0.5 -> -1 (half away from zero).
# Base R round() uses "round half to even" (0.5 -> 0, 1.5 -> 2, 2.5 -> 2),
# which DIVERGES from SAS and shows up directly in tables (e.g. 0.5 rounding).
#
# Usage:
#   Rscript rounding_normalize.R --demo
#   Rscript -e "source('rounding_normalize.R'); round_half_away_from_zero(c(0.5,1.5,2.5), 0)"

round_half_away_from_zero <- function(x, digits = 0) {
  if (!is.numeric(x)) stop("x must be numeric")
  f <- 10^digits
  y <- x * f
  out <- ifelse(y >= 0, floor(y + 0.5), ceiling(y - 0.5))
  out / f
}

if (sys.nframe() == 0L) {
  cat("round_half_away_from_zero self-test (SAS semantics):\n")
  for (v in c(0.5, 1.5, 2.5, -0.5, -1.5, 12.345, 0.125, 2.345)) {
    cat(sprintf("  %-8g base.round=%-8g sas.round=%g\n",
                v, round(v), round_half_away_from_zero(v)))
  }
}
