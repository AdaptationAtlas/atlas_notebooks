# KPHC 2019 census sub-county -> IEBC constituency crosswalk (GLW4-weighted overlay),
# and allocation of KPHC 2019 Table 2.24 livestock to IEBC constituencies.
#
# Inputs (all fetched / local, nothing typed by hand):
#   kphc2019_livestock_subcounty.csv / kphc2019_livestock_county.csv  (from kphc2019_build_tables.py)
#   cache_kphc/geo3_ke2019/geo3_ke2019.shp   IPUMS-International GEO3_KE2019 (2019 census sub-counties)
#   cache_kphc/iebc_ken_adm2.geojson         IEBC COD-AB adm2 (290 constituencies), full resolution
#   ../../ken_adm2_iebc_simple.topojson      adm2_pcode -> gaul1_code
#   GLW4 2020 {Ct,Sh,Gt,Pg,Ch}_2020_Da.tif   head per km2, 5 arcmin
#
# Usage: Rscript kphc2019_crosswalk.R <valuation_evidence_dir> <glw4_dir>
suppressPackageStartupMessages({
  library(sf); library(terra); library(exactextractr); library(data.table)
})
sf_use_s2(FALSE)
args <- commandArgs(TRUE)
D <- args[1]; GLW <- args[2]
ts <- function(...) cat(format(Sys.time(), "%H:%M:%S"), ..., "\n")
norm <- function(s) gsub("[^a-z]", "", tolower(s))

SLIVER <- 0.03   # drop a piece if area share AND every weight share < 3 % of the sub-county
                 # (KNBS and IEBC lines were digitised separately; 1-3 % pieces were boundary noise)
LAYERS <- c("Ct", "Sh", "Gt", "Pg", "Ch")
SPECIES_BASIS <- c(
  farming_households = "area", exotic_cattle_dairy = "Ct", exotic_cattle_beef = "Ct",
  indigenous_cattle = "Ct", sheep = "Sh", goats = "Gt", camels = "Gt", donkeys = "Ct",
  pigs = "Pg", indigenous_chicken = "Ch", exotic_chicken_layers = "Ch",
  exotic_chicken_broilers = "Ch", beehives = "area", rabbits = "Ch",
  fish_ponds = "area", fish_cages = "area")
BASIS_NOTE <- c(area = "land area (no spatial prior)", Ct = "GLW4 2020 cattle",
  Sh = "GLW4 2020 sheep", Gt = "GLW4 2020 goats", Pg = "GLW4 2020 pigs", Ch = "GLW4 2020 chickens")
PROXY <- c(camels = "PROXY goats (GLW4 has no camel layer)",
           donkeys = "PROXY cattle (GLW4 has no donkey layer)",
           rabbits = "PROXY chickens (GLW4 has no rabbit layer)")

# ---- KPHC rows ------------------------------------------------------------
sub <- fread(file.path(D, "kphc2019_livestock_subcounty.csv"))
cty <- fread(file.path(D, "kphc2019_livestock_county.csv"))
county_order <- unique(cty[, .(county, gaul1_code)])[, knbs_county_code := .I]
su <- unique(sub[, .(county, gaul1_code, subcounty_kphc_label, pdf_page)])
su[, row_in_table := .I]
su <- merge(su, county_order[, .(gaul1_code, knbs_county_code)], by = "gaul1_code")
setorder(su, row_in_table)
su[, is_forest_park := grepl("FOREST|NATIONAL PARK", subcounty_kphc_label)]
su[, seq_in_county := cumsum(!is_forest_park), by = gaul1_code]
su[is_forest_park == TRUE, seq_in_county := NA]

# ---- IPUMS 2019 sub-county polygons ---------------------------------------
ip <- st_read(file.path(D, "cache_kphc/geo3_ke2019/geo3_ke2019.shp"), quiet = TRUE)
ip <- st_make_valid(ip[ip$SUBC2019 != "8888", ])          # drop Waterbodies
ip$knbs_county_code <- as.integer(substr(ip$PARENT, 4, 6))
ip$seq <- as.integer(ip$SUBC2019) %% 100L
# KPHC Kitui order: ... MUMONI(10) ... THAGICU(17), TSEIKURU(18). IPUMS has 1510 'Mumoni, Thagicu'
# and no 1517; sequence numbers are the KNBS within-county order, so join on (county, seq).
su[, ipums_seq := seq_in_county]
su[norm(subcounty_kphc_label) == "thagicu" & knbs_county_code == 15, ipums_seq := 10L]
j <- merge(su, st_drop_geometry(ip)[, c("knbs_county_code", "seq", "SUBC2019", "ADMIN_NAME")],
           by.x = c("knbs_county_code", "ipums_seq"), by.y = c("knbs_county_code", "seq"), all.x = TRUE)
j[, name_ok := mapply(function(a, b) grepl(norm(a), norm(b), fixed = TRUE), subcounty_kphc_label, ADMIN_NAME)]
mism <- j[is_forest_park == FALSE & (is.na(SUBC2019) | !name_ok)]
ts("KPHC sub-counties", nrow(su), "| forest/park units", sum(su$is_forest_park),
   "| joined to IPUMS", sum(!is.na(j$SUBC2019)), "| name mismatches:")
print(mism[, .(county, subcounty_kphc_label, SUBC2019, ADMIN_NAME)])
# Only accepted mismatch: IPUMS labels 1209 'Tigania West' (duplicate of 1211); KPHC position 9 in
# Meru is TIGANIA CENTRAL. Anything else stops the script.
allowed <- mism[knbs_county_code == 12 & SUBC2019 == "1209" & subcounty_kphc_label == "TIGANIA CENTRAL"]
if (nrow(mism) != nrow(allowed)) stop("unexpected KPHC<->IPUMS name mismatch")
if (anyDuplicated(j[!is.na(SUBC2019) & subcounty_kphc_label != "THAGICU" & subcounty_kphc_label != "MUMONI", SUBC2019]))
  stop("duplicate IPUMS join")

# ---- IEBC constituencies --------------------------------------------------
ie <- st_make_valid(st_read(file.path(D, "cache_kphc/iebc_ken_adm2.geojson"), quiet = TRUE))
st_crs(ie) <- 4326
tj <- st_read(file.path(D, "../../ken_adm2_iebc_simple.topojson"), quiet = TRUE)
g1 <- unique(st_drop_geometry(tj)[, c("admin2_pcode", "gaul1_code")])
ie <- merge(ie[, c("adm1_name", "adm1_pcode", "adm2_name", "adm2_pcode")], g1,
            by.x = "adm2_pcode", by.y = "admin2_pcode")
stopifnot(nrow(ie) == 290, !anyNA(ie$gaul1_code))
ip <- merge(ip, unique(su[, .(knbs_county_code, gaul1_code)]), by = "knbs_county_code")

# ---- GLW4 rasters (head per km2) x cell area = head per cell ---------------
r <- rast(file.path(GLW, paste0(LAYERS, "_2020_Da.tif")))
names(r) <- LAYERS
r <- crop(r, ext(33, 43, -5.5, 6))
r <- classify(r, cbind(-Inf, 0, 0))
heads <- r * cellSize(r[[1]], unit = "km")
heads <- c(heads, cellSize(r[[1]], unit = "km")); names(heads) <- c(LAYERS, "area")

# ---- overlay: every IPUMS sub-county x every IEBC constituency ------------
ts("intersecting")
x <- suppressWarnings(st_intersection(ip[, c("SUBC2019", "ADMIN_NAME", "gaul1_code")],
       ie[, c("adm2_pcode", "adm2_name", "adm1_name", "gaul1_code")]))
x <- x[st_dimension(x) == 2, ]
x$area_km2 <- as.numeric(st_area(st_transform(x, 6933))) / 1e6
ts("pieces", nrow(x), "; exact_extract")
w <- exact_extract(heads, x, fun = "sum", progress = FALSE)
names(w) <- sub("^sum\\.", "", names(w))
X <- data.table(st_drop_geometry(x))
X[, (LAYERS) := w[, LAYERS]]
X[, area := area_km2]
setnames(X, c("gaul1_code", "gaul1_code.1"), c("gaul_ipums", "gaul_iebc"))
# share of each sub-county's area / weight that falls inside its own IEBC county
inc <- X[, c(list(in_county_share_area = sum(area[gaul_ipums == gaul_iebc]) / sum(area)),
             lapply(setNames(LAYERS, paste0("in_county_share_", LAYERS)),
                    function(L) sum(get(L)[gaul_ipums == gaul_iebc]) / max(sum(get(L)), 1e-12))),
         by = SUBC2019]
X <- X[gaul_ipums == gaul_iebc]                 # keep county totals inside the county
B <- c("area", LAYERS)
for (b in B) X[, (paste0("f_", b)) := get(b) / sum(get(b)), by = SUBC2019]
X[, sliver := Reduce(`&`, lapply(paste0("f_", B), function(f) is.na(get(f)) | get(f) < SLIVER))]
ts("pieces in-county", nrow(X), "| slivers dropped", sum(X$sliver))
dropped <- X[sliver == TRUE, lapply(.SD, sum), by = SUBC2019, .SDcols = paste0("f_", B)]
ts("largest share of any sub-county's area / any layer removed as slivers:",
   signif(max(as.matrix(dropped[, -1]), na.rm = TRUE), 3))
X <- X[sliver == FALSE]
for (b in B) {
  X[, (paste0("frac_", b)) := get(b) / sum(get(b)), by = SUBC2019]
  # sub-county with zero GLW4 weight for a layer: fall back to area share
  X[!is.finite(get(paste0("frac_", b))), (paste0("frac_", b)) := frac_area]
}
X[, n_iebc := .N, by = SUBC2019]
X[, max_area_frac := max(frac_area), by = SUBC2019]
X <- merge(X, inc, by = "SUBC2019")

# ---- county-level GLW4 shares (fallback for forest / park units) ----------
wc <- exact_extract(heads, ie, fun = "sum", progress = FALSE); names(wc) <- sub("^sum\\.", "", names(wc))
C <- data.table(st_drop_geometry(ie))[, (B) := wc[, B]]
for (b in B) C[, (paste0("frac_", b)) := get(b) / sum(get(b)), by = gaul1_code]

# ---- assemble crosswalk ---------------------------------------------------
fr <- paste0("frac_", B)
rows <- list()
for (i in seq_len(nrow(j))) {
  s <- j[i]
  if (!s$is_forest_park) {
    p <- X[SUBC2019 == s$SUBC2019]
    merged <- s$SUBC2019 == "1510"
    conf <- ifelse(merged | p$in_county_share_area < 0.8, "low",
             ifelse(p$frac_area >= 0.9 | (p$n_iebc == 1), "high", "medium"))
    basis <- paste0("GLW4-weighted overlay of IPUMS GEO3_KE2019 polygon ", s$SUBC2019, " (", s$ADMIN_NAME,
      ") on IEBC COD-AB adm2; ", p$n_iebc, " constituency piece(s) after <3% sliver drop",
      ifelse(p$frac_area >= 0.9 | p$n_iebc == 1, "; sub-county >=90% inside this constituency", "; split sub-county"),
      ifelse(merged, "; IPUMS merges MUMONI+THAGICU into one polygon, fractions are of the combined unit", ""),
      ifelse(s$SUBC2019 == "1209", "; IPUMS labels 1209 'Tigania West' (typo), joined by KNBS order = TIGANIA CENTRAL", ""),
      ifelse(p$in_county_share_area < 0.8, sprintf("; only %.0f%% of polygon area inside the IEBC county", 100 * p$in_county_share_area), ""))
    rows[[i]] <- data.table(county = s$county, gaul1_code = s$gaul1_code, subcounty = s$subcounty_kphc_label,
      ipums_subc2019 = s$SUBC2019, adm2_pcode = p$adm2_pcode, adm2_name = p$adm2_name,
      p[, ..fr], in_county_share_area = p$in_county_share_area, method = "overlay_glw4",
      confidence = conf, basis = basis)
  } else {
    stem <- norm(gsub("FOREST|NATIONAL PARK", "", s$subcounty_kphc_label))
    cand <- C[gaul1_code == s$gaul1_code & norm(adm2_name) == stem]
    if (nrow(cand) == 1) {
      p <- cand[, c(list(adm2_pcode = adm2_pcode, adm2_name = adm2_name), setNames(as.list(rep(1, length(fr))), fr))]
      m <- "name_match"; b <- paste0("Forest/park census unit with no IPUMS polygon; name matches IEBC constituency '", cand$adm2_name, "' in the same county")
    } else {
      p <- C[gaul1_code == s$gaul1_code, c("adm2_pcode", "adm2_name", fr), with = FALSE]
      m <- "county_glw4_fallback"; b <- "Forest/park census unit with no IPUMS polygon (absorbed into neighbours); allocated by county-wide GLW4 constituency shares"
    }
    rows[[i]] <- data.table(county = s$county, gaul1_code = s$gaul1_code, subcounty = s$subcounty_kphc_label,
      ipums_subc2019 = NA_character_, p, in_county_share_area = NA_real_, method = m, confidence = "low", basis = b)
  }
}
cw <- rbindlist(rows, use.names = TRUE)
# sub-county-level confidence: the weakest statement that holds for the whole sub-county
cw[, subcounty_confidence := if (any(confidence == "low")) "low" else if (.N == 1 || max(frac_area) >= 0.9) "high" else "medium",
   by = .(gaul1_code, subcounty)]
cw[, kphc_pdf_page := su$pdf_page[match(paste(gaul1_code, subcounty), paste(su$gaul1_code, su$subcounty_kphc_label))]]
# forest units sharing a label within a county do not occur (checked: one per county)
stopifnot(!anyDuplicated(su[, paste(gaul1_code, subcounty_kphc_label)]))
chk <- cw[, lapply(.SD, sum), by = .(gaul1_code, subcounty), .SDcols = fr]
stopifnot(all(abs(as.matrix(chk[, ..fr]) - 1) < 1e-9))
fwrite(cw, file.path(D, "kphc_subcounty_to_iebc_crosswalk.csv"))
ts("crosswalk rows", nrow(cw), "| sub-counties", nrow(chk))

# ---- allocate livestock to IEBC constituencies ----------------------------
# Largest-remainder rounding per (sub-county x species) keeps integer heads and makes the
# constituency sums reproduce each sub-county (hence county) total exactly.
lrm <- function(total, f) {
  raw <- total * f; fl <- floor(raw + 1e-9); k <- total - sum(fl)
  if (k > 0) { o <- order(-(raw - fl), seq_along(raw)); fl[o[seq_len(k)]] <- fl[o[seq_len(k)]] + 1 }
  fl
}
A <- merge(cw, sub[, .(gaul1_code, subcounty = subcounty_kphc_label, species, unit, head)],
           by = c("gaul1_code", "subcounty"), allow.cartesian = TRUE)
A[, basis_layer := SPECIES_BASIS[species]]
A[, frac := NA_real_]
for (b in B) A[basis_layer == b, frac := get(paste0("frac_", b))]
A[, head_alloc := lrm(head[1], frac), by = .(gaul1_code, subcounty, species)]
A[, head_exact := head * frac]
L <- A[, .(head = sum(head_alloc), head_exact = sum(head_exact),
           n_subcounty_sources = uniqueN(subcounty),
           conf_high_share = sum(head_exact[confidence == "high"]) / max(sum(head_exact), 1e-12),
           conf_low_share = sum(head_exact[confidence == "low"]) / max(sum(head_exact), 1e-12)),
       by = .(county, gaul1_code, adm2_pcode, adm2_name, species, unit, basis_layer)]
L[, weight_note := ifelse(species %in% names(PROXY), PROXY[species], BASIS_NOTE[basis_layer])]
L[, source := "KPHC 2019 Vol IV Table 2.24 (PDF pp.389-399) via kphc_subcounty_to_iebc_crosswalk.csv"]
setorder(L, gaul1_code, adm2_pcode, species)
# Constituencies with no allocated source still get rows (head 0) so the table is complete.
full <- CJ(adm2_pcode = ie$adm2_pcode, species = names(SPECIES_BASIS))
full <- merge(full, data.table(st_drop_geometry(ie))[, .(adm2_pcode, adm2_name, gaul1_code)], by = "adm2_pcode")
full <- merge(full, unique(cty[, .(gaul1_code, county)]), by = "gaul1_code")
L <- merge(full, L, by = c("gaul1_code", "county", "adm2_pcode", "adm2_name", "species"), all.x = TRUE)
L[is.na(head), `:=`(head = 0, head_exact = 0, n_subcounty_sources = 0L,
                    unit = ifelse(species %in% c("farming_households"), "households",
                           ifelse(species == "beehives", "hives", ifelse(species == "fish_ponds", "ponds",
                           ifelse(species == "fish_cages", "cages", "head")))),
                    basis_layer = SPECIES_BASIS[species])]
L[is.na(weight_note), weight_note := ifelse(species %in% names(PROXY), PROXY[species], BASIS_NOTE[basis_layer])]
L[is.na(source), source := "KPHC 2019 Vol IV Table 2.24 (PDF pp.389-399) via kphc_subcounty_to_iebc_crosswalk.csv"]
fwrite(L, file.path(D, "kphc2019_livestock_iebc.csv"))

# ---- gate G3: constituency sums per county == KPHC county row --------------
g <- merge(L[, .(sum_iebc = sum(head), sum_iebc_exact = sum(head_exact)), by = .(gaul1_code, species)],
           cty[, .(gaul1_code, county, species, county_total = head)], by = c("gaul1_code", "species"))
g[, residual := sum_iebc - county_total]
g[, residual_exact := sum_iebc_exact - county_total]
fwrite(g, file.path(D, "kphc2019_iebc_gate.csv"))
ts("G3 constituency->county:", nrow(g), "checks; non-zero integer residuals:", sum(g$residual != 0),
   "; max |float residual|:", signif(max(abs(g$residual_exact)), 3))
ts("constituencies with zero allocation for all species:",
   L[, all(head == 0), by = adm2_pcode][V1 == TRUE, .N])
