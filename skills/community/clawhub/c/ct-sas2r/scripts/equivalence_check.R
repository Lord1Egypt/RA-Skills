# equivalence_check.R -- Golden-test / numeric equivalence verification between a
# SAS-source reference dataset and an R-target dataset (base R, zero deps).
#
# Usage:
#   Rscript equivalence_check.R --ref sas_values.csv --tgt r_values.csv \
#          --keys USUBJID --cols CHG,PCHG --tol 1e-6 [--rel] --out report.csv
#
# Design notes:
#   - Tolerance is ABSOLUTE by default; pass --rel for relative tolerance.
#   - Pre-normalize both sides with rounding_normalize.R when SAS rounding
#     semantics are required (SAS round() != R round()).
#   - Missing-value semantics differ (SAS 28 types vs R single NA); rows where
#     either side is NA are reported separately, not as numeric diff.

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default = NULL) {
  i <- which(args == flag)
  if (length(i) && length(args) >= i[1] + 1) args[i[1] + 1] else default
}
ref_path <- get_arg("--ref")
tgt_path <- get_arg("--tgt")
keys     <- strsplit(get_arg("--keys", "USUBJID"), ",")[[1]]
cols     <- strsplit(get_arg("--cols", ""), ",")[[1]]
tol      <- as.numeric(get_arg("--tol", "1e-6"))
use_rel  <- "--rel" %in% args
out_path <- get_arg("--out", "equivalence_report.csv")

if (is.null(ref_path) || is.null(tgt_path) || !length(cols) || cols[1] == "") {
  stop("Required: --ref <csv> --tgt <csv> --keys <k1,k2> --cols <c1,c2,..> [--tol 1e-6] [--rel] [--out <csv>]")
}

ref <- read.csv(ref_path, stringsAsFactors = FALSE)
tgt <- read.csv(tgt_path, stringsAsFactors = FALSE)
cmp <- merge(ref[, c(keys, cols)], tgt[, c(keys, cols)], by = keys, suffixes = c(".ref", ".tgt"))

report_rows <- list()
for (c in cols) {
  cref <- cmp[[paste0(c, ".ref")]]
  ctgt <- cmp[[paste0(c, ".tgt")]]
  na_ref <- is.na(cref); na_tgt <- is.na(ctgt)
  both_na <- na_ref & na_tgt
  diff_na <- xor(na_ref, na_tgt)
  denom <- if (use_rel) pmax(abs(cref), 1e-12) else 1
  absd <- abs(cref - ctgt) / denom
  mismatch <- !both_na & !diff_na & (absd > tol)
  for (i in seq_len(nrow(cmp))) {
    if (both_na[i]) next
    key_str <- paste(cmp[i, keys], collapse = "|")
    if (diff_na[i]) {
      report_rows <- c(report_rows, list(data.frame(key = key_str, var = c,
        ref = if (na_ref[i]) "NA" else format(cref[i]),
        tgt = if (na_tgt[i]) "NA" else format(ctgt[i]),
        status = "MISSING_MISMATCH", diff = "")))
    } else if (mismatch[i]) {
      report_rows <- c(report_rows, list(data.frame(key = key_str, var = c,
        ref = format(cref[i]), tgt = format(ctgt[i]),
        status = "NUMERIC_DIFF", diff = format(absd[i]))))
    }
  }
}
if (length(report_rows)) {
  report <- do.call(rbind, report_rows)
  write.csv(report, out_path, row.names = FALSE)
  cat(sprintf("Equivalence check: %d mismatches -> %s\n", nrow(report), out_path))
} else {
  cat("Equivalence check PASSED: no mismatches within tolerance.\n")
}
