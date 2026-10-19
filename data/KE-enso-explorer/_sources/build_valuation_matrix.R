#!/usr/bin/env Rscript
# build_valuation_matrix.R -- Section 1.2 economic valuation engine: data assets (v3, 2026-10-15).
#
# v3 = v2 + the evidence round requested by Pete ("deep research, all sources logged and traceable"):
#   * every parameter comes from valuation_evidence/valuation_parameters.csv (built by
#     build_valuation_parameters.py from audited evidence files), with value, range and source_ids;
#   * every output row carries quantity_source_ids / price_source_ids / param_source_ids, and the build
#     FAILS if any id is missing from valuation_evidence/source_registry.csv (sha256-verified copies);
#   * zones: EDE 2015 text list (county_zone_map_v2.csv, zone_model_recommended);
#   * milk/offtake: Behnke & Muthami (2011) audited against primaries (behnke_audit.csv); goat milk from
#     Field (1985) (Behnke's 51.2 L is a 10x transcription);
#   * highland / non-NDMA live prices, dairy cattle, donkeys, pigs, poultry: KAMIS 2021 + literature;
#   * dairy herd: KPHC 2019 exotic-dairy share, scaled to NAPR's national dairy herd in highland counties
#     only (ASAL counties unscaled: the national scale inflated dry-county dairy herds 1.3-13x);
#   * crop prices: AFA Yearbook 2021 farm-gate (+ coffee cherry-equivalent, KTDA tea) first;
#   * horticulture: HCD county vegetables + fruits 2021 and AFA macadamia added (crop sector).
#
# Outputs (data/KE-enso-explorer/): economic_valuation_baseline.parquet, economic_valuation_subcounty_weights.parquet,
#   economic_valuation_prices.json, *.meta.json; _sources/economic_valuation_reconciliation.csv.
# Run from the repo root:  Rscript data/KE-enso-explorer/_sources/build_valuation_matrix.R

suppressPackageStartupMessages({ library(data.table); library(duckdb); library(jsonlite) })

t0 <- Sys.time()
logm <- function(...) cat(sprintf("[%s +%6.1fs] ", format(Sys.time(), "%H:%M:%S"),
                                  as.numeric(difftime(Sys.time(), t0, units = "secs"))), ..., "\n", sep = "")
gate <- function(cond, msg) if (!isTRUE(cond)) stop("GATE FAILED: ", msg, call. = FALSE)

D    <- "data/KE-enso-explorer"
SRC  <- file.path(D, "_sources")
SNAP <- file.path(SRC, "valuation_snapshots")
EV   <- file.path(SRC, "valuation_evidence")
HAZ  <- Sys.getenv("HAZ_DATA", "../common_data/hazards_prototype/Data")
gate(file.exists(file.path(D, "knbs_napr_livestock.parquet")), "run from the repo root")

con <- dbConnect(duckdb(), shared_home = FALSE)
q   <- function(sql) as.data.table(dbGetQuery(con, sql))
pq  <- function(f) sprintf("'%s'", file.path(D, f))
ev  <- function(f) fread(file.path(EV, f))
ids <- function(...) { x <- unique(unlist(strsplit(paste(na.omit(unlist(list(...))), collapse = ";"), ";", fixed = TRUE)))
  x <- trimws(x); paste(x[nzchar(x)], collapse = ";") }

BASE_YEAR <- 2021L

# ---------------------------------------------------------------------------------------------
# 0. Registry, parameters, keys, zones, FX
# ---------------------------------------------------------------------------------------------
logm("0. registry, parameters, zones, FX")
REG <- ev("source_registry.csv")
gate(nrow(REG) > 0 && !anyDuplicated(REG$source_id), "source registry present, unique ids")
REG_OK <- REG$source_id
P <- ev("valuation_parameters.csv")
gate(!anyDuplicated(P$param_id), "unique param ids")
pv  <- function(id) { v <- P[param_id == id, value]; gate(length(v) == 1, paste("parameter", id)); v }
pid <- function(id) P[param_id == id, source_ids]

ckey <- q(sprintf("SELECT county, CAST(gaul1_code AS INTEGER) gaul1_code FROM %s", pq("county_key.parquet")))
gate(nrow(ckey) == 47, "county_key must hold 47 counties")
zm <- ev("county_zone_map_v2.csv")
zm[, zone_model := fcase(startsWith(zone_model_recommended, "arid"), "arid",
                         startsWith(zone_model_recommended, "semi-arid"), "semi-arid",
                         startsWith(zone_model_recommended, "highland"), "highland")]
gate(!anyNA(zm$zone_model) && nrow(zm) == 47, "zone map v2 covers 47 counties")
ckey <- merge(ckey, zm[, .(gaul1_code = as.integer(gaul1_code), zone = zone_model, zone_text = zone,
                           zone_source_id = source_id)], by = "gaul1_code")
ckey[, asal := zone %in% c("arid", "semi-arid")]
logm(sprintf("   zones (model): %s", paste(ckey[, .N, by = zone][, paste(zone, N)], collapse = ", ")))

fxt <- ev("knbs_fx_kes_usd.csv")[year == BASE_YEAR & is_preferred == 1]
gate(nrow(fxt) == 1, "one preferred 2021 FX row")
FX <- fxt$kes_per_usd
FX_SRC <- sprintf("KNBS Economic Survey (%s %s p%d), annual average", fxt$edition, fxt$table_id, fxt$pdf_page)
FX_ID <- tolower(sub("^ES", "knbs_es", fxt$edition))
logm(sprintf("   FX %d = %.2f KES/USD (%s)", BASE_YEAR, FX, FX_SRC))
napr_id <- function(f) ids(fifelse(grepl("2024", f), "knbs_napr_2024", ""), fifelse(grepl("2025", f), "knbs_napr_2025", ""))

# ---------------------------------------------------------------------------------------------
# 1. Crops (all years; prices constant 2021)
# ---------------------------------------------------------------------------------------------
logm("1. crops")
crops <- q(sprintf("SELECT crop, CAST(gaul1_code AS INTEGER) gaul1_code, year, production_t, value_ksh,
                    source_file, pdf_page FROM %s WHERE production_t IS NOT NULL",
                   pq("knbs_napr_county_production.parquet")))
mc <- unique(crops[crop == "Millet (combined)", .(gaul1_code, year)])[, has_comb := TRUE]
crops <- mc[crops, on = .(gaul1_code, year)]
crops <- crops[!(crop %in% c("Finger millet", "Pearl millet") & !is.na(has_comb))][, has_comb := NULL]
crops[crop %in% c("Finger millet", "Pearl millet", "Millet (combined)"), crop := "Millet"]
crops <- crops[, .(production_t = sum(production_t), value_ksh = sum(value_ksh),
                   source_file = paste(unique(source_file), collapse = "; "), pdf_page = min(pdf_page)),
               by = .(crop, gaul1_code, year)]
# Rice (paddy): not in the NAPR county tables; AFA county returns (afa_rice.parquet, built by afa_rice_build.py)
rice <- q(sprintf("SELECT 'Rice (paddy)' crop, CAST(gaul1_code AS INTEGER) gaul1_code, year, production_t, NULL::DOUBLE value_ksh,
                   'AFA county returns' source_file, NULL::INTEGER pdf_page FROM %s WHERE production_t IS NOT NULL AND gaul1_code IS NOT NULL",
                  pq("afa_rice.parquet")))
# 2021: triangulated county table (rice_triangulation.md): AFA Yearbook 2025 T69 = NIA scheme returns for scheme
# counties; paddy basis; 198,256 t (adds Bungoma 316 t missing from afa_rice.parquet)
rt <- ev("rice_county_2021_recommended.csv")
rice <- rbind(rice[year != BASE_YEAR],
              rt[, .(crop = "Rice (paddy)", gaul1_code = as.integer(gaul1_code), year = BASE_YEAR, production_t = paddy_t,
                     value_ksh = NA_real_, source_file = "AFA Yearbook 2025 T69 (triangulated)", pdf_page = NA_integer_)])
gate(abs(rice[year == BASE_YEAR, sum(production_t)] - 198256) < 1, "2021 rice = AFA T69 county sum 198,256 t")
crops <- rbind(crops, rice)
gate(all(crops$gaul1_code %in% ckey$gaul1_code) && !anyDuplicated(crops[, .(crop, gaul1_code, year)]), "crop keys")

snap <- function(name, builder) {
  f <- file.path(SNAP, paste0(name, ".csv"))
  if (dir.exists(HAZ)) { x <- builder(); fwrite(x, f); logm("   snapshot refreshed: ", name) }
  gate(file.exists(f), paste("missing snapshot and HAZ_DATA unreachable:", f)); fread(f)
}
method_prices <- snap("method_crop_price_nominal-usd-2021_KEN", function()
  fread(file.path(HAZ, "mapspam/2020V1r2_SSA/processed/fao_prices/crop_price_nominal-usd-2021-t_fill-sources_res-25.csv"))[iso3 == "KEN"])

crop_map <- data.table(
  crop = c("Maize","Dry beans","Sorghum","Cowpeas","Wheat","Barley","Cassava","Irish potato","Sweet potato",
           "Pigeon peas","Millet","Groundnut","Coconut","Coffee","Tea (green leaf)","Sugarcane","Sugar (made)",
           "Cotton (seed)","Sesame","Sunflower","Canola","Green grams","Bambara nut","Cashew nut","Macadamia",
           "Sisal","Pyrethrum","Bixa","Castor","Lint","Rice (paddy)"),
  method_key = c("maiz","bean","sorg","cowp","whea","barl","cass","pota","swpo","pige","mill","grou","cnut",
                 "coff","teas","sugc",NA,"cott","sesa","sunf","rape",NA,NA,NA,NA,NA,NA,NA,NA,NA,"rice"),
  knbs_key = c("maize",NA,NA,NA,"wheat",NA,NA,NA,NA,NA,NA,NA,NA,"coffee",NA,"sugarcane",NA,"seed_cotton",
               NA,NA,NA,NA,NA,NA,NA,"sisal",NA,NA,NA,NA,"rice_paddy"),
  weight_cols = c("maiz","bean","sorg","cowp","whea","barl","cass","pota","swpo","pige","pmil+smil","grou",
                  "cnut","acof+rcof","teas","sugc","sugc","cott","sesa","sunf","rape","opul","opul","rest","rest",
                  "ofib","rest","rest","rest",NA,"rice"))
gate(all(unique(crops$crop) %in% crop_map$crop),
     paste("unmapped KNBS crop:", paste(setdiff(unique(crops$crop), crop_map$crop), collapse = ", ")))

farm <- ev("knbs_farm_prices.csv")[year == BASE_YEAR & is_preferred == 1 & !is.na(value_kes_per_t)]
farm <- farm[, .SD[1], by = commodity]
knbs_implied <- crops[!is.na(value_ksh) & production_t > 0][
  , .(v = sum(value_ksh) / sum(production_t), f = paste(unique(source_file), collapse = ";")), by = .(crop, year)][
  , .SD[which.min(abs(year - BASE_YEAR))], by = crop][, .(crop, knbs_implied_kes_t = v, knbs_implied_year = year, knbs_implied_file = f)]
rec_p <- P[group == "crop_price", .(crop = subject, rec_kes_t = value, rec_low = low, rec_high = high, rec_ids = source_ids, rec_basis = decision)]
pin_p <- P[group == "crop_price_pin", .(crop = subject, pin_kes_t = value, pin_ids = source_ids, pin_basis = decision)]

cp <- merge(crop_map, method_prices[, .(method_key = atlas_name, method_src = price_source,
                                        method_usd = price_usd_final, fao_pp_usd = price_usd_producer)],
            by = "method_key", all.x = TRUE)
cp <- merge(cp, farm[, .(knbs_key = commodity, es_kes_t = value_kes_per_t, es_id = tolower(sub("^ES", "knbs_es", sub("^SA", "knbs_sa", edition))),
                         es_src = sprintf("KNBS %s %s p%d: %s %s", edition, table_id, pdf_page, commodity_as_printed, unit))],
            by = "knbs_key", all.x = TRUE)
cp <- merge(cp, knbs_implied, by = "crop", all.x = TRUE)
cp <- merge(cp, rec_p, by = "crop", all.x = TRUE)
cp <- merge(cp, pin_p, by = "crop", all.x = TRUE)
cp[, `:=`(price_kes = NA_real_, price_status = NA_character_, price_source = NA_character_, price_ids = NA_character_,
          note = NA_character_, low = NA_real_, high = NA_real_)]
# priority: excluded -> farm-gate evidence (AFA / coffee / KTDA) -> KNBS farmer price -> pin -> method -> KNBS implied
cp[crop %in% c("Lint", "Sugar (made)"), `:=`(price_status = "excluded",
   note = "Processed product of a crop already valued (seed cotton / cane); excluded to avoid double counting.")]
cp[is.na(price_status) & !is.na(rec_kes_t), `:=`(price_kes = rec_kes_t, low = rec_low, high = rec_high,
   price_status = "farmgate_evidence", price_source = rec_basis, price_ids = rec_ids)]
cp[is.na(price_status) & !is.na(es_kes_t), `:=`(price_kes = es_kes_t, price_status = "knbs_farm_price", price_source = es_src, price_ids = es_id)]
cp[is.na(price_status) & !is.na(pin_kes_t), `:=`(price_kes = pin_kes_t, price_status = "evidence_pin",
   price_source = pin_basis, price_ids = pin_ids)]
# Coconut: KNBS publishes its own value; KNBS value / production (63.8k) is preferred to the FAO-GPV method (74.4k)
cp[is.na(price_status) & crop == "Coconut" & !is.na(knbs_implied_kes_t), `:=`(price_kes = knbs_implied_kes_t,
   price_status = "knbs_implied", price_source = paste0("KNBS NAPR value / production, national, ", knbs_implied_year),
   price_ids = napr_id(knbs_implied_file))]
cp[is.na(price_status) & !is.na(method_usd), `:=`(price_kes = method_usd * FX, price_status = "method",
   price_source = paste0("hazards_prototype nominal price method, KEN ", method_key, " (", method_src, "), 2019-2023 median USD/t x FX"),
   price_ids = ids("hp_nominal_price_method", FX_ID))]
cp[crop == "Sesame" & price_status == "method" & !is.na(fao_pp_usd) & fao_pp_usd * FX > price_kes, `:=`(
   price_kes = fao_pp_usd * FX, price_status = "fao_producer_price",
   price_source = "FAOSTAT producer price KEN sesame, 2019-2023 median USD/t x FX", price_ids = ids("faostat_pp_2026_05", FX_ID))]
cp[is.na(price_status) & !is.na(knbs_implied_kes_t), `:=`(price_kes = knbs_implied_kes_t, price_status = "knbs_implied",
   price_source = paste0("KNBS NAPR value / production, national, ", knbs_implied_year), price_ids = napr_id(knbs_implied_file))]
cp[is.na(price_status), `:=`(price_status = "no_source",
   note = "No farm-gate, KNBS, method or evidence price. Excluded from default totals; enter a price to include.")]
cp[crop == "Coffee", note := "Clean-coffee farm-gate equivalent: KES 86/kg cherry (2020/21, MoALD Coffee Strategy 2024) x 6 kg cherry per kg clean (NCE benchmark). KNBS gross price to farmers 658,649 is the high bound."]
cp[crop == "Tea (green leaf)", note := "KTDA smallholder total payment, mean of FY2020/21 (34.71) and FY2021/22 (50.18) KES/kg green leaf; NAPR leaf includes estates (convention)."]
cp[crop == "Sugarcane", note := "Cane deliveries (NAPR 2024 Annex 12) at the KNBS cane price. NAPR 2025 prints no county cane for 2024."]
cp[, price_usd := price_kes / FX]
gate(cp[!price_status %in% c("excluded", "no_source"), all(price_kes > 0 & !is.na(price_ids))], "crop prices positive with source ids")

# ---------------------------------------------------------------------------------------------
# 2. Livestock headcounts 2021 (D2)
# ---------------------------------------------------------------------------------------------
logm("2. livestock headcounts")
lv <- q(sprintf("SELECT species, CAST(gaul1_code AS INTEGER) gaul1_code, head, source_file, pdf_page FROM %s
                 WHERE year = %d AND head IS NOT NULL", pq("knbs_napr_livestock.parquet"), BASE_YEAR))
gate(!anyDuplicated(lv[, .(species, gaul1_code)]), "duplicate livestock rows")
kphc <- ev("kphc2019_livestock_county.csv")[unit == "head"]
kmap <- data.table(kphc_species = c("exotic_cattle_dairy","exotic_cattle_beef","indigenous_cattle","camels","goats",
                                    "sheep","donkeys","pigs","indigenous_chicken","exotic_chicken_layers",
                                    "exotic_chicken_broilers","rabbits"),
                   species = c("Cattle","Cattle","Cattle","Camels","Goats","Sheep","Donkeys","Pigs",
                               "Indigenous chicken","Layer chicken","Broiler chicken","Rabbits"))
kp <- merge(kphc, kmap, by.x = "species", by.y = "kphc_species")[, .(kphc_head = sum(head)), by = .(species = species.y, gaul1_code)]
grid <- CJ(species = unique(lv$species), gaul1_code = ckey$gaul1_code)
hc <- merge(grid, lv, by = c("species", "gaul1_code"), all.x = TRUE)
hc <- merge(hc, kp, by = c("species", "gaul1_code"), all.x = TRUE)
natl_ratio <- hc[!is.na(head) & !is.na(kphc_head), .(r = sum(head) / sum(kphc_head)), by = species]
hc <- merge(hc, natl_ratio, by = "species", all.x = TRUE)
hc[, napr_kphc_ratio := head / kphc_head]
hc[, `:=`(head_source = "knbs_napr", quantity_ids = napr_id(fifelse(is.na(source_file), "", source_file)))]
FILL_LOW <- 0.1; FLAG_HIGH <- 5
hc[(is.na(head) | napr_kphc_ratio < FILL_LOW) & !is.na(kphc_head) & kphc_head > 0, `:=`(
   head_source = fifelse(is.na(head), "kphc2019_fill_missing", "kphc2019_fill_low"),
   head = kphc_head * r, quantity_ids = "knbs_kphc2019_vol4;knbs_napr_2024")]
hc[head_source == "knbs_napr" & !is.na(napr_kphc_ratio) & napr_kphc_ratio > FLAG_HIGH, head_source := "knbs_napr_gt5x_census"]
hc <- hc[!is.na(head)]
logm(sprintf("   %d county-species rows filled from KPHC 2019; %d flagged >%dx census",
             hc[grepl("kphc2019_fill", head_source), .N], hc[head_source == "knbs_napr_gt5x_census", .N], FLAG_HIGH))

# ---------------------------------------------------------------------------------------------
# 3. Livestock parameters and prices
# ---------------------------------------------------------------------------------------------
logm("3. livestock parameters and prices")
CAP <- pv("capital_share")
nt <- q(sprintf("SELECT item, metric, unit, value FROM %s WHERE year = %d AND edition = '2024'", pq("knbs_napr_national_tables.parquet"), BASE_YEAR))

# Dairy split: KPHC 2019 exotic-dairy share; highland counties scaled so the national dairy herd matches
# NAPR T6.1, ASAL counties unscaled (zones/milk evidence, milk_bottom_up_county.csv).
kd <- kphc[species %in% c("exotic_cattle_dairy", "exotic_cattle_beef", "indigenous_cattle"),
           .(dairy = sum(head[species == "exotic_cattle_dairy"]), all = sum(head)), by = gaul1_code][, dshare := dairy / all]
L <- merge(hc, ckey[, .(gaul1_code, county, zone, asal)], by = "gaul1_code")
L <- merge(L, kd[, .(gaul1_code, dshare)], by = "gaul1_code", all.x = TRUE)
L[is.na(dshare), dshare := 0]
DAIRY_NAT <- nt[item == "Cattle (dairy)" & metric == "population", value]
gate(length(DAIRY_NAT) == 1, "national dairy herd")
k_d <- uniroot(function(k) L[species == "Cattle", sum(head * pmin(1, dshare * k))] - DAIRY_NAT, c(0.01, 100))$root
L[, dairy_head := fifelse(species == "Cattle", head * pmin(1, dshare * fifelse(asal, 1, k_d)), NA_real_)]
logm(sprintf("   dairy split: highland x %.3f, ASAL x 1 -> national dairy herd %.0f (NAPR T6.1 %.0f)",
             k_d, L[species == "Cattle", sum(dairy_head)], DAIRY_NAT))

# NDMA county prices (ASAL). Offtake: 2021 median; stock basis: 2019-2021 median (pre-distress).
nd <- fread(file.path(EV, "ndma", "ndma_prices_2019_2021.csv"))
nd <- nd[!grepl("out_of_band", fifelse(is.na(flags), "", flags)) & !is.na(value_std)]
nd_sum <- nd[item %in% c("cattle", "goat", "sheep", "camel", "milk_price"),
             .(p2021 = median(value_std[ref_year == BASE_YEAR]), n2021 = sum(ref_year == BASE_YEAR),
               p1921 = median(value_std), n1921 = .N), by = .(gaul1_code = as.integer(gaul1_code), item)]
nd_pool <- nd[item %in% c("cattle", "goat", "sheep", "camel", "milk_price"),
              .(pool2021 = median(value_std[ref_year == BASE_YEAR]), pool1921 = median(value_std),
                n_counties = uniqueN(gaul1_code)), by = item]
NDMA_ID <- "ndma_ews_bulletins_2019_2021"
SHEEP_GOAT_NDMA <- nd_pool[item == "sheep", pool1921] / nd_pool[item == "goat", pool1921]
MIN_N <- 3
ndma_price <- function(it, g) {
  r <- nd_sum[item == it & gaul1_code == g]
  if (nrow(r) == 1 && r$n1921 >= MIN_N && r$n2021 >= MIN_N)
    return(list(off = r$p2021, stk = r$p1921, status = "ndma_county", ids = NDMA_ID,
                src = sprintf("NDMA county bulletins: 2021 median (n=%d) / 2019-21 median (n=%d)", r$n2021, r$n1921)))
  pl <- nd_pool[item == it]
  list(off = pl$pool2021, stk = pl$pool1921, status = "ndma_asal_pool", ids = NDMA_ID,
       src = sprintf("NDMA bulletins, ASAL pool median of %d counties (county not covered)", pl$n_counties))
}
kamis <- function(id, what) list(off = pv(id), stk = pv(id), status = "kamis_or_literature_2021", ids = pid(id),
                                 src = paste0(what, " (valuation_parameters.csv: ", id, ")"))
price_rows <- list()
for (i in seq_len(nrow(ckey))) {
  g <- ckey$gaul1_code[i]; asal <- ckey$asal[i]; cn <- ckey$county[i]
  p <- list(
    Cattle_nondairy = if (asal) ndma_price("cattle", g) else kamis("price_cattle_nondairy_highland", "KAMIS 2021 highland non-dairy cattle"),
    # dairy: offtake at the KAMIS 2021 traded dairy-breed price (culls, young stock); stock at the dairy herd
    # average per head (cow/heifer/young/calf class values x herd structure; livestock_gaps_research.md)
    Cattle_dairy = list(off = pv("price_cattle_dairy"), stk = pv("price_cattle_dairy_herd"), status = "kamis_2021_offtake+herd_average_stock",
                        ids = ids(pid("price_cattle_dairy"), pid("price_cattle_dairy_herd")),
                        src = "offtake: KAMIS 2021 dairy-breed females as traded; stock: dairy herd average per head (valuation_parameters.csv: price_cattle_dairy_herd)"),
    Goats = if (asal) ndma_price("goat", g) else kamis("price_goat_highland", "KAMIS 2021 highland goats"),
    Camels = ndma_price("camel", g),
    Donkeys = kamis("price_donkey", "KAMIS 2021 donkeys"),
    Pigs = kamis("price_pig", "Busia farm-gate live pig (Gichuyia et al.) x KNBS pig-meat index"),
    `Indigenous chicken` = kamis("price_chicken_indigenous_flock", "rural indigenous chicken, flock average per bird incl. chicks and growers"),
    `Layer chicken` = kamis("price_chicken_layer_spent", "spent layer hen"),
    `Broiler chicken` = kamis("price_chicken_broiler", "FAO 2022, market-ready broiler"))
  if (asal) {
    s <- nd_sum[item == "sheep" & gaul1_code == g]
    p$Sheep <- if (nrow(s) == 1 && s$n1921 >= MIN_N && s$n2021 >= MIN_N) ndma_price("sheep", g) else {
      gp <- p$Goats; list(off = gp$off * SHEEP_GOAT_NDMA, stk = gp$stk * SHEEP_GOAT_NDMA, status = "derived_ndma_sheep_goat_ratio",
                          ids = gp$ids, src = sprintf("goat price (%s) x NDMA ASAL pool sheep/goat ratio %.3f", gp$status, SHEEP_GOAT_NDMA)) }
  } else p$Sheep <- kamis("price_sheep_highland", "KAMIS 2021 highland sheep")
  for (s in names(p)) price_rows[[length(price_rows) + 1]] <- data.table(gaul1_code = g, county = cn, pkey = s,
    off = p[[s]]$off, stk = p[[s]]$stk, status = p[[s]]$status, ids = p[[s]]$ids, src = p[[s]]$src)
}
lp <- rbindlist(price_rows)
# camel herd-structure ratio (county where measured, else pooled)
cr <- P[group == "stock" & subject == "camels", .(zone, ratio = value, rid = source_ids)]
lp[pkey == "Camels", `:=`(camel_ratio = sapply(county, function(cn) { r <- cr[zone == cn, ratio]; if (length(r)) r else cr[zone == "Total", ratio] }),
                         camel_basis = fifelse(county %in% cr$zone, county, "pooled Isiolo+Marsabit"))]
# stock price per head: ruminants = capital share x 2019-21 basis; camels = herd-structure ratio; others = price
lp[, stock_price := fcase(pkey %in% c("Cattle_nondairy", "Goats", "Sheep"), stk * CAP,
                          pkey == "Camels", stk * camel_ratio, default = stk)]
lp[pkey == "Camels", `:=`(ids = ids(ids, cr$rid[1]),
   src = paste0(src, sprintf("; stock = price x herd-average/mature-male ratio %.3f (%s; Thiakunu et al. 2024 T3 x Kuria et al. 2016 T1)", camel_ratio, camel_basis)))]
lp[pkey %in% c("Cattle_nondairy", "Goats", "Sheep"), ids := ids(ids, pid("capital_share"))]

# milk price (KES/L): NDMA county (ASAL) -> KNBS county unit price rescaled to 2021 -> KNBS 2021 national
milk21 <- farm[commodity == "milk", fifelse(grepl("100", unit), value / 100, value)]
gate(length(milk21) == 1 && milk21 > 20 && milk21 < 120, "2021 KNBS milk farm price")
milk_es <- ev("knbs_farm_prices.csv")[commodity == "milk" & is_preferred == 1, .(year, v = fifelse(grepl("100", unit), value / 100, value))]
kpm <- q(sprintf("SELECT CAST(gaul1_code AS INTEGER) gaul1_code, year, unit_price_ksh, source_file FROM %s
                  WHERE product = 'Milk' AND NOT coalesce(suspect, false) AND unit_price_ksh > 0",
                 pq("knbs_napr_livestock_products.parquet")))
kpm <- kpm[, .SD[which.max(year)], by = gaul1_code]
kpm <- merge(kpm, milk_es[, .(year, es = v)], by = "year", all.x = TRUE)
kpm[, p := unit_price_ksh * milk21 / es]
milkp <- rbindlist(lapply(seq_len(nrow(ckey)), function(i) {
  g <- ckey$gaul1_code[i]; r <- nd_sum[item == "milk_price" & gaul1_code == g]
  if (ckey$asal[i] && nrow(r) == 1 && r$n2021 >= MIN_N)
    return(data.table(gaul1_code = g, milk_price = r$p2021, milk_status = "ndma_county", milk_ids = NDMA_ID,
                      milk_source = sprintf("NDMA county bulletins, 2021 median (n=%d)", r$n2021)))
  k <- kpm[gaul1_code == g]
  if (nrow(k) == 1 && !is.na(k$p))
    return(data.table(gaul1_code = g, milk_price = k$p, milk_status = "knbs_county_rescaled", milk_ids = ids(napr_id(k$source_file), "knbs_es2025"),
                      milk_source = sprintf("KNBS NAPR county unit price %d (%.1f/kg) x KNBS national farm price 2021/%d", k$year, k$unit_price_ksh, k$year)))
  data.table(gaul1_code = g, milk_price = milk21, milk_status = "knbs_national", milk_ids = "knbs_es2025",
             milk_source = "KNBS Economic Survey farm price of milk, 2021")
}))

# ---------------------------------------------------------------------------------------------
# 4. County baseline
# ---------------------------------------------------------------------------------------------
logm("4. county baseline")
cb_crop <- merge(crops, cp[, .(crop, price_kes, price_status, price_ids, weight_cols)], by = "crop")
cb_crop <- cb_crop[, .(gaul1_code, year, sector = "crop", commodity = crop, quantity = production_t, quantity_unit = "t",
                       head_source = NA_character_, kphc_head = NA_real_, dairy_head = NA_real_, offtake_head = NA_real_,
                       milk_l = NA_real_, price_kes, price_status, stock_price_kes = NA_real_, milk_price_kes_l = NA_real_,
                       stock_kes = NA_real_, flow_offtake_kes = NA_real_, flow_milk_kes = NA_real_,
                       flow_kes = fifelse(price_status %in% c("excluded", "no_source"), NA_real_, production_t * price_kes),
                       weight_key = fifelse(is.na(weight_cols), NA_character_, paste0("spam_", weight_cols)),
                       quantity_source_ids = fcase(source_file == "AFA county returns", "afa_county_returns_raw",
                                                   source_file %like% "^AFA Yearbook 2025 T69", "afa_yearbook_2025;knbs_es2022;knbs_sa2024;knbs_napr_2025",
                                                   default = napr_id(source_file)),
                       price_source_ids = price_ids, param_source_ids = NA_character_,
                       source_file, pdf_page)]

# Horticulture 2021 (HCD county vegetables + fruits; AFA macadamia). County-observed rows only.
# v2 (hort_reconcile.md): HCD values as printed; Lamu carries a proposed_value_kes (CIDP 2013-17 max area x
# national yield ex-Lamu x Lamu HVR price) used as the central value, HCD print kept as the high bound.
ho <- ev("horticulture_county_2021_v2.csv")[year == BASE_YEAR & in_county_sum == TRUE &
        (commodity %like% "^Vegetables" | commodity %like% "^Fruits" | commodity %like% "^Macadamia")]
ho[, commodity2 := fcase(commodity %like% "^Vegetables", "Vegetables (HCD county 2021)", commodity %like% "^Fruits", "Fruits (HCD county 2021)",
                         default = "Macadamia (AFA county 2021)")]
ho[, wk := fcase(commodity %like% "^Vegetables", "spam_vege", commodity %like% "^Fruits", "spam_bana+plnt+trof+temf", default = "spam_rest")]
cb_ho <- ho[, .(gaul1_code = as.integer(gaul1_code), year = BASE_YEAR, sector = "crop", commodity = commodity2, quantity = quantity_t,
                quantity_unit = "t", head_source = NA_character_, kphc_head = NA_real_, dairy_head = NA_real_, offtake_head = NA_real_,
                milk_l = NA_real_, price_kes = fcoalesce(as.numeric(proposed_value_kes), value_kes) / quantity_t,
                price_status = fifelse(!is.na(proposed_value_kes), "hcd_value_replaced_cidp_area (hcd print = high bound)", "county_reported_farmgate_value"),
                stock_price_kes = NA_real_, milk_price_kes_l = NA_real_, stock_kes = NA_real_, flow_offtake_kes = NA_real_,
                flow_milk_kes = NA_real_, flow_kes = fcoalesce(as.numeric(proposed_value_kes), value_kes), weight_key = wk,
                quantity_source_ids = source_id,
                price_source_ids = fifelse(!is.na(proposed_value_kes), paste0(source_id, ";lamu_cidp_2018_2022"), source_id),
                param_source_ids = NA_character_,
                source_file = table_id, pdf_page = as.integer(pdf_page))]

pick <- function(k) lp[pkey == k, .(gaul1_code, off, stk, stock_price, status, ids, src)]
L <- merge(L, milkp, by = "gaul1_code")
L[, `:=`(sale_off = NA_real_, stock_p = NA_real_, price_status = "no_source", price_ids = NA_character_, price_src = NA_character_)]
for (s in c("Goats", "Sheep", "Camels", "Donkeys", "Pigs", "Indigenous chicken", "Layer chicken", "Broiler chicken")) {
  x <- pick(s); setnames(x, c("gaul1_code", "o", "k", "sp", "st", "i", "sr"))
  L[x, on = "gaul1_code", `:=`(sale_off = fifelse(species == s, i.o, sale_off), stock_p = fifelse(species == s, i.sp, stock_p),
                               price_status = fifelse(species == s, i.st, price_status), price_ids = fifelse(species == s, i.i, price_ids),
                               price_src = fifelse(species == s, i.sr, price_src))]
}
nd_c <- pick("Cattle_nondairy"); dy <- pick("Cattle_dairy")
L[nd_c, on = "gaul1_code", `:=`(cn_off = i.off, cn_stk = i.stock_price, cn_st = i.status, cn_i = i.ids)]
L[dy, on = "gaul1_code", `:=`(cd_off = i.off, cd_stk = i.stock_price, cd_i = i.ids)]
L[species == "Cattle", `:=`(sale_off = (dairy_head * cd_off + (head - dairy_head) * cn_off) / head,
                            stock_p = (dairy_head * cd_stk + (head - dairy_head) * cn_stk) / head,
                            price_status = paste0("cattle: non-dairy ", cn_st, " + dairy (offtake kamis_2021, stock herd_average)"),
                            price_ids = ids(cn_i, cd_i))]
# parameters
L[, `:=`(offtake_rate = fcase(species == "Cattle" & asal, pv("offtake_cattle_asal"), species == "Cattle", pv("offtake_cattle_highland"),
                              species == "Camels", pv("offtake_camel"), species == "Goats", pv("offtake_goat"),
                              species == "Sheep", pv("offtake_sheep"), species == "Pigs", pv("offtake_pig"), default = NA_real_),
         milk_l = fcase(species == "Cattle", dairy_head * pv("milk_cattle_dairy") +
                          (head - dairy_head) * fifelse(zone == "arid", pv("milk_cattle_arid"), pv("milk_cattle_semiarid")),
                        species == "Camels", head * pv("milk_camel"),
                        species == "Goats", head * fifelse(asal, pv("milk_goat_asal"), pv("milk_goat_highland")), default = NA_real_))]
L[, param_ids := fcase(
  species == "Cattle", ids(pid(fifelse(asal[1], "offtake_cattle_asal", "offtake_cattle_highland")), pid("milk_cattle_dairy"),
                           pid("milk_cattle_arid"), pid("milk_cattle_semiarid"), "knbs_kphc2019_vol4"),
  species == "Camels", ids(pid("offtake_camel"), pid("milk_camel")),
  species == "Goats", ids(pid("offtake_goat"), pid("milk_goat_asal")),
  species == "Sheep", pid("offtake_sheep"), species == "Pigs", pid("offtake_pig"), default = NA_character_), by = .(species, asal)]
L[, offtake_head := head * offtake_rate]
cb_lv <- L[, .(gaul1_code, year = BASE_YEAR, sector = "livestock", commodity = species, quantity = head, quantity_unit = "head",
               head_source, kphc_head, dairy_head, offtake_head, milk_l, price_kes = sale_off, price_status,
               stock_price_kes = stock_p, milk_price_kes_l = fifelse(is.na(milk_l), NA_real_, milk_price),
               stock_kes = head * stock_p, flow_offtake_kes = offtake_head * sale_off, flow_milk_kes = milk_l * milk_price,
               flow_kes = NA_real_, weight_key = paste0("kphc_", species),
               quantity_source_ids = quantity_ids, price_source_ids = ids(price_ids, fifelse(is.na(milk_l), NA_character_, milk_ids)),
               param_source_ids = param_ids, source_file, pdf_page)]
cb_lv[, price_source_ids := sapply(seq_len(.N), function(i) ids(L$price_ids[i], if (!is.na(L$milk_l[i])) L$milk_ids[i]))]
cb_lv[, flow_kes := rowSums(cbind(flow_offtake_kes, flow_milk_kes), na.rm = TRUE)]
cb_lv[is.na(flow_offtake_kes) & is.na(flow_milk_kes), flow_kes := NA_real_]

# Products 2021: KNBS county quantity x KNBS national 2021 unit value; poultry meat national value
# allocated by county chicken headcount.
uv <- function(it) { qn <- nt[item == it & metric == "production", value]; vn <- nt[item == it & metric == "value", value]
  gate(length(qn) == 1 && length(vn) == 1, paste("national table for", it)); vn * 1e6 / (qn * 1000) }
pr <- q(sprintf("SELECT product, CAST(gaul1_code AS INTEGER) gaul1_code, quantity, unit, coalesce(suspect,false) suspect,
                 source_file, pdf_page FROM %s WHERE year = %d", pq("knbs_napr_livestock_products.parquet"), BASE_YEAR))
pr <- pr[product %in% c("Eggs", "Honey", "Wax", "Hides", "Skins")]
pr[, unit_value := sapply(product, uv)]
cb_pr <- pr[, .(gaul1_code, year = BASE_YEAR, sector = "livestock_product", commodity = product, quantity, quantity_unit = unit,
                head_source = NA_character_, kphc_head = NA_real_, dairy_head = NA_real_, offtake_head = NA_real_, milk_l = NA_real_,
                price_kes = unit_value, price_status = fifelse(suspect, "knbs_national_unit_value_suspect_qty", "knbs_national_unit_value"),
                stock_price_kes = NA_real_, milk_price_kes_l = NA_real_, stock_kes = NA_real_, flow_offtake_kes = NA_real_,
                flow_milk_kes = NA_real_, flow_kes = quantity * unit_value,
                weight_key = fcase(product %in% c("Honey", "Wax"), "kphc_beehives", product == "Eggs", "kphc_Layer chicken+Indigenous chicken",
                                   product == "Hides", "kphc_Cattle", default = "kphc_Goats+Sheep"),
                quantity_source_ids = napr_id(source_file), price_source_ids = "knbs_napr_2024", param_source_ids = NA_character_,
                source_file, pdf_page)]
poultry_val <- nt[item == "Poultry meat" & metric == "value", value] * 1e6
chick <- hc[species %in% c("Indigenous chicken", "Broiler chicken", "Layer chicken"), .(h = sum(head)), by = gaul1_code]
cb_po <- chick[, .(gaul1_code, year = BASE_YEAR, sector = "livestock_product", commodity = "Poultry meat (allocated)",
                   quantity = NA_real_, quantity_unit = NA_character_, head_source = NA_character_, kphc_head = NA_real_, dairy_head = NA_real_,
                   offtake_head = NA_real_, milk_l = NA_real_, price_kes = NA_real_,
                   price_status = "knbs_national_value_allocated_by_chicken_head", stock_price_kes = NA_real_,
                   milk_price_kes_l = NA_real_, stock_kes = NA_real_, flow_offtake_kes = NA_real_, flow_milk_kes = NA_real_,
                   flow_kes = poultry_val * h / sum(h), weight_key = "kphc_Indigenous chicken+Broiler chicken+Layer chicken",
                   quantity_source_ids = "knbs_napr_2024;knbs_kphc2019_vol4", price_source_ids = "knbs_napr_2024", param_source_ids = NA_character_,
                   source_file = "National-Agriculture-Production-Report-2024.pdf (Table 6.7a)", pdf_page = NA_integer_)]

cb <- rbindlist(list(cb_crop, cb_ho, cb_lv, cb_pr, cb_po), use.names = TRUE)
cb <- merge(ckey[, .(gaul1_code, county, zone, zone_text)], cb, by = "gaul1_code")
cb[, `:=`(zone_source_ids = ckey$zone_source_id[match(gaul1_code, ckey$gaul1_code)], year = as.integer(year))]
cb[, `:=`(in_totals = !is.na(flow_kes) | !is.na(stock_kes), is_baseline_year = year == BASE_YEAR,
          stock_usd = stock_kes / FX, flow_usd = flow_kes / FX)]
setcolorder(cb, c("gaul1_code", "county", "zone", "zone_text", "year", "is_baseline_year", "sector", "commodity", "quantity",
                  "quantity_unit", "head_source", "kphc_head", "dairy_head", "offtake_head", "milk_l", "price_kes", "price_status",
                  "stock_price_kes", "milk_price_kes_l", "stock_kes", "flow_offtake_kes", "flow_milk_kes", "flow_kes",
                  "stock_usd", "flow_usd", "in_totals", "weight_key", "quantity_source_ids", "price_source_ids",
                  "param_source_ids", "zone_source_ids", "source_file", "pdf_page"))
setorder(cb, gaul1_code, year, sector, commodity)
gate(!anyDuplicated(cb[, .(gaul1_code, year, sector, commodity)]), "duplicate baseline keys")
chk <- merge(cb[sector == "livestock" & head_source %like% "^knbs", .(gaul1_code, commodity, quantity)],
             lv[, .(gaul1_code, commodity = species, head)], by = c("gaul1_code", "commodity"))
gate(all(chk$quantity == chk$head), "KNBS livestock heads altered")
# PROVENANCE GATE: every valued row names its sources, and every id resolves in the registry
valued <- cb[in_totals == TRUE]
gate(valued[, all(!is.na(quantity_source_ids) | sector == "livestock_product") && all(!is.na(price_source_ids))],
     "valued rows without source ids")
used_ids <- unique(unlist(strsplit(na.omit(c(cb$quantity_source_ids, cb$price_source_ids, cb$param_source_ids, cb$zone_source_ids)), ";")))
miss <- setdiff(used_ids, REG_OK)
gate(length(miss) == 0, paste("source ids not in source_registry.csv:", paste(miss, collapse = ", ")))
logm(sprintf("   provenance gate held: %d distinct source ids, all in the registry", length(used_ids)))

# ---------------------------------------------------------------------------------------------
# 5. Reconciliation
# ---------------------------------------------------------------------------------------------
logm("5. reconciliation")
b21 <- cb[year == BASE_YEAR]
nat <- function(it, m) nt[item == it & metric == m, value]
rec <- rbindlist(list(
  data.table(check = "national livestock heads vs NAPR national tables (after KPHC fill)", item = c("Cattle", "Camels", "Goats", "Sheep"),
             model = sapply(c("Cattle", "Camels", "Goats", "Sheep"), function(s) b21[commodity == s, sum(quantity)]),
             knbs = sapply(c("Cattle", "Camels", "Goats", "Sheep"), function(s) nat(s, "population"))),
  data.table(check = "national dairy herd (KPHC split) vs NAPR T6.1 dairy", item = "Dairy cattle",
             model = b21[commodity == "Cattle", sum(dairy_head)], knbs = nat("Cattle (dairy)", "population")),
  data.table(check = "national CATTLE milk volume (L) vs NAPR T6.6 milk (kg; cow milk)", item = "Cattle milk",
             model = b21[commodity == "Cattle", sum(milk_l, na.rm = TRUE)], knbs = nat("Milk", "production") * 1e6),
  data.table(check = "national CATTLE milk value KES vs NAPR T6.6", item = "Cattle milk value",
             model = b21[commodity == "Cattle", sum(flow_milk_kes, na.rm = TRUE)], knbs = nat("Milk", "production value") * 1e9),
  data.table(check = "national camel + goat milk (L) vs FAOSTAT 2021 (camel 1,031 kt, goat 251 kt)", item = c("Camels", "Goats"),
             model = c(b21[commodity == "Camels", sum(milk_l, na.rm = TRUE)], b21[commodity == "Goats", sum(milk_l, na.rm = TRUE)]),
             knbs = c(1031414e3, 251302e3)),
  data.table(check = "national ruminant offtake value (farm-gate) vs NAPR meat value (retail-weight, ceiling)",
             item = "Beef+camel+goat+mutton", model = b21[commodity %in% c("Cattle", "Camels", "Goats", "Sheep"), sum(flow_offtake_kes, na.rm = TRUE)],
             knbs = sum(sapply(c("Beef", "Camel meat", "Goat meat", "Mutton"), function(i) nat(i, "value"))) * 1e6),
  data.table(check = "national offtake head vs NAPR slaughtered (T6.7b)", item = c("Cattle", "Camels", "Goats", "Sheep"),
             model = sapply(c("Cattle", "Camels", "Goats", "Sheep"), function(s) b21[commodity == s, sum(offtake_head)]),
             knbs = sapply(c("Cattle", "Camels", "Goats", "Sheep"), function(s) nat(s, "slaughtered")))
))
km22 <- q(sprintf("SELECT CAST(gaul1_code AS INTEGER) gaul1_code, quantity FROM %s WHERE product='Milk' AND year=2022 AND NOT coalesce(suspect,false)",
                  pq("knbs_napr_livestock_products.parquet")))
cm <- merge(b21[commodity == "Cattle", .(gaul1_code, county, model = milk_l)], km22, by = "gaul1_code")
rec <- rbind(rec, cm[, .(check = "county cattle milk 2021 formula (L) vs KNBS NAPR county milk 2022 (kg, non-suspect)", item = county, model, knbs = quantity)])
gcp <- ev("knbs_gross_county_product_agri.csv")[year == BASE_YEAR & is_preferred == 1, .(gaul1_code = as.integer(gaul1_code), gva = agri_forestry_fishing_gva_ksh_mn * 1e6)]
ct <- b21[in_totals == TRUE, .(flow = sum(flow_kes, na.rm = TRUE), stock = sum(stock_kes, na.rm = TRUE)), by = .(gaul1_code, county, zone)]
ct <- merge(ct, gcp, by = "gaul1_code", all.x = TRUE)
rec <- rbind(rec, ct[, .(check = "county flow 2021 vs GCP agriculture/forestry/fishing GVA 2021 (context: national accounts value crops on a wider basis)",
                         item = county, model = flow, knbs = gva)])
rec[, ratio := model / knbs]
rr <- function(it, pat) rec[item == it & grepl(pat, check), ratio]
gate(rr("Cattle milk", "CATTLE milk volume") > 0.9 && rr("Cattle milk", "CATTLE milk volume") < 1.3,
     sprintf("national cattle milk / NAPR = %.2f outside [0.9, 1.3]", rr("Cattle milk", "CATTLE milk volume")))
gate(rr("Camels", "camel \\+ goat") > 0.6 && rr("Camels", "camel \\+ goat") < 1.2, sprintf("camel milk / FAO = %.2f outside [0.6, 1.2]", rr("Camels", "camel \\+ goat")))
gate(rr("Goats", "camel \\+ goat") > 0.5 && rr("Goats", "camel \\+ goat") < 1.2, sprintf("goat milk / FAO = %.2f outside [0.5, 1.2]", rr("Goats", "camel \\+ goat")))
fwrite(rec, file.path(SRC, "economic_valuation_reconciliation.csv"))
print(rec[!grepl("^county", check), .(check = substr(check, 1, 62), item, model = signif(model, 4), knbs = signif(knbs, 4), ratio = round(ratio, 2))])
ct[, r := flow / gva]
logm(sprintf("   county flow/GVA: median %.2f (range %.2f-%.2f)", median(ct$r, na.rm = TRUE), min(ct$r, na.rm = TRUE), max(ct$r, na.rm = TRUE)))

# ---------------------------------------------------------------------------------------------
# 6. Sub-county weights
# ---------------------------------------------------------------------------------------------
logm("6. sub-county weights")
spamw <- fread(file.path(SNAP, "subcounty_weights_raw.csv"))[weight_key %like% "^spam_|^area$"]
need <- setdiff(unique(cb[weight_key %like% "^spam_", weight_key]), spamw$weight_key)
if (length(need)) {
  extra <- snap("subcounty_weights_spam_extra", function() {
    suppressPackageStartupMessages(library(sf))
    adm2 <- st_read(file.path(D, "ken_adm2_iebc_simple.topojson"), quiet = TRUE); st_crs(adm2) <- 4326; adm2 <- st_make_valid(adm2)
    ids2 <- as.data.table(st_drop_geometry(adm2))[, .(admin1_pcode, admin2_pcode, admin2_name, gaul1_code, area_sqkm)]
    spam <- q(sprintf("SELECT * EXCLUDE (crea_date, year_data, source, name_cntr, name_adm1, name_adm2) FROM read_csv_auto('%s') WHERE iso3='KEN'",
                      file.path(HAZ, "mapspam/2020V1r2_SSA/spam2020V1r2_SSA_PhysArea/spam2020V1r2_SSA_A_TA.csv")))
    hit <- st_join(st_as_sf(spam, coords = c("x", "y"), crs = 4326), adm2[, "admin2_pcode"], join = st_within)
    spam$admin2_pcode <- hit$admin2_pcode
    acols <- grep("_a$", names(spam), value = TRUE)
    sw0 <- spam[!is.na(admin2_pcode), lapply(.SD, sum), by = admin2_pcode, .SDcols = acols]
    rbindlist(lapply(need, function(k) { cols <- paste0(strsplit(sub("^spam_", "", k), "+", fixed = TRUE)[[1]], "_a")
      merge(ids2, sw0[, .(admin2_pcode, w = rowSums(.SD)), .SDcols = cols], by = "admin2_pcode", all.x = TRUE)[, weight_key := k] }))
  })
  spamw <- rbind(spamw, extra[weight_key %in% need, names(spamw), with = FALSE], fill = TRUE)
}
spamw[is.na(w), w := 0]
setnames(spamw, c("admin1_pcode", "admin2_pcode", "admin2_name"), c("adm1_pcode", "adm2_pcode", "adm2_name"))
spamw <- spamw[, .(gaul1_code = as.integer(gaul1_code), adm1_pcode, adm2_pcode, adm2_name, weight_key, w)]
ki <- ev("kphc2019_livestock_iebc.csv")
iebc_ids <- unique(spamw[, .(gaul1_code, adm1_pcode, adm2_pcode, adm2_name)])
gate(nrow(iebc_ids) == 290, "290 constituencies")
ki <- merge(ki[, .(adm2_pcode, kphc_species = species, w = head_exact)], kmap, by = "kphc_species", all.x = TRUE)
ki[is.na(species), species := kphc_species]
ki <- ki[, .(w = sum(w)), by = .(adm2_pcode, species)]
kw <- rbindlist(lapply(unique(cb[weight_key %like% "^kphc_", weight_key]), function(k) {
  parts <- strsplit(sub("^kphc_", "", k), "+", fixed = TRUE)[[1]]
  parts[parts %in% c("Ducks", "Geese", "Turkeys")] <- "Indigenous chicken"
  merge(iebc_ids, ki[species %in% parts, .(w = sum(w)), by = adm2_pcode], by = "adm2_pcode", all.x = TRUE)[, weight_key := k]
}))
kw[is.na(w), w := 0]
W <- rbind(spamw, kw[, .(gaul1_code, adm1_pcode, adm2_pcode, adm2_name, weight_key, w)])
W <- merge(W, spamw[weight_key == "area", .(adm2_pcode, area_w = w)], by = "adm2_pcode")
W[, `:=`(wsum = sum(w), asum = sum(area_w)), by = .(gaul1_code, weight_key)]
W[, `:=`(share = fifelse(wsum > 0, w / wsum, area_w / asum), weight_fallback = wsum <= 0)]
gate(all(unique(na.omit(cb$weight_key)) %in% W$weight_key),
     paste("weight key without a layer:", paste(setdiff(unique(na.omit(cb$weight_key)), W$weight_key), collapse = ", ")))
comm <- unique(cb[!is.na(weight_key), .(gaul1_code, sector, commodity, weight_key)])
sw <- merge(comm, W[, .(gaul1_code, adm1_pcode, adm2_pcode, adm2_name, weight_key, share, weight_fallback)],
            by = c("gaul1_code", "weight_key"), allow.cartesian = TRUE)
sw[, `:=`(weight_note = fcase(weight_key %like% "^spam_", paste("MapSPAM 2020 v1r2 physical area:", sub("^spam_", "", weight_key)),
                              weight_key %like% "^kphc_", paste("KPHC 2019 household livestock by constituency:", sub("^kphc_", "", weight_key),
                                                                "(census sub-county -> IEBC crosswalk)"), default = "land area"),
          weight_source_ids = fcase(weight_key %like% "^spam_", "mapspam_2020_v1r2;iebc_codab_adm2",
                                    weight_key %like% "^kphc_", "knbs_kphc2019_vol4;ipums_geo3_ke2019;iebc_codab_adm2;glw4_2020",
                                    default = "iebc_codab_adm2"))]
sw[commodity %in% c("Ducks", "Geese", "Turkeys"), weight_note := paste(weight_note, "(PROXY: indigenous chicken)")]
setcolorder(sw, c("gaul1_code", "adm1_pcode", "adm2_pcode", "adm2_name", "sector", "commodity", "weight_key", "share",
                  "weight_fallback", "weight_note", "weight_source_ids"))
setorder(sw, gaul1_code, adm2_pcode, sector, commodity)
s1 <- sw[, .(s = sum(share)), by = .(gaul1_code, sector, commodity)]
gate(max(abs(s1$s - 1)) < 1e-12, sprintf("share sum off by %.3g", max(abs(s1$s - 1))))
gate(length(setdiff(unique(unlist(strsplit(sw$weight_source_ids, ";"))), REG_OK)) == 0, "weight source ids not in registry")
app <- merge(sw, cb[, .(gaul1_code, sector, commodity, year, flow_kes, stock_kes)], by = c("gaul1_code", "sector", "commodity"), allow.cartesian = TRUE)
back <- merge(app[, .(f = sum(flow_kes * share), s = sum(stock_kes * share)), by = .(gaul1_code, sector, commodity, year)],
              cb, by = c("gaul1_code", "sector", "commodity", "year"))
rel <- function(a, b) abs(a - b) / pmax(abs(b), 1)
gate(nrow(back) == nrow(cb[!is.na(weight_key)]), "apportioned rows lost")
gate(max(c(0, rel(back$f, back$flow_kes)), na.rm = TRUE) < 1e-9 && max(c(0, rel(back$s, back$stock_kes)), na.rm = TRUE) < 1e-9,
     "sub-county values do not sum to county totals")
logm(sprintf("   GATE D1 held: %d county totals reproduced; area fallback in %d county x commodity pairs",
             nrow(back), nrow(unique(sw[weight_fallback == TRUE, .(gaul1_code, commodity)]))))

# ---------------------------------------------------------------------------------------------
# 7. Write
# ---------------------------------------------------------------------------------------------
logm("7. write")
write_pq <- function(dt, name) {
  f <- file.path(D, name); duckdb_register(con, "tmp_out", dt)
  dbExecute(con, sprintf("COPY (SELECT * FROM tmp_out) TO '%s' (FORMAT PARQUET, COMPRESSION ZSTD)", f))
  duckdb_unregister(con, "tmp_out"); logm("   wrote ", f, " (", nrow(dt), " rows)")
}
write_pq(cb, "economic_valuation_baseline.parquet")
write_pq(sw, "economic_valuation_subcounty_weights.parquet")

r2 <- function(x) ifelse(is.na(x), NA, round(x, 2))
reg_used <- REG[source_id %in% unique(c(used_ids, unlist(strsplit(P$source_ids, ";")), unlist(strsplit(sw$weight_source_ids, ";")), FX_ID)),
                .(source_id, citation, url, doi, access_status, sha256, pages_used)]
prices_json <- list(
  dataset = "economic_valuation_prices", version = format(Sys.Date()), builder_version = "v3", base_year = BASE_YEAR,
  price_basis = "2021 KES, farm-gate / primary-market",
  fx = list(kes_per_usd = FX, year = BASE_YEAR, source = FX_SRC, source_ids = FX_ID,
            note = "2021 values convert at the 2021 rate. A current rate (e.g. 130) only as a user override."),
  formulas = list(
    stock = "head x stock_price. Cattle/goats/sheep: capital_share x sale price (2019-21 NDMA median in ASAL; KAMIS 2021 elsewhere); camels: NDMA price x herd-structure ratio; others: price",
    flow_livestock = "head x offtake_rate x sale price (2021) + milk litres x county milk price; cattle milk = dairy head x dairy coefficient + non-dairy head x zone coefficient",
    flow_crop = "production_t x farm-gate price; horticulture = county-reported farm-gate value",
    flow_products = "KNBS 2021 county quantity x KNBS 2021 national unit value; poultry meat national value allocated by chicken head",
    subcounty = "county value x share; shares sum to 1 within each county x commodity"),
  parameters = lapply(split(P, by = "param_id"), function(x) list(group = x$group, subject = x$subject, zone = x$zone, value = x$value,
    low = if (is.na(x$low)) NULL else x$low, high = if (is.na(x$high)) NULL else x$high, unit = x$unit, source_ids = x$source_ids,
    evidence = paste0("_sources/valuation_evidence/", x$evidence_file, " [", x$evidence_ref, "]"), decision = x$decision)),
  crops = lapply(split(cp[order(crop)], by = "crop"), function(x) list(
    unit = "t", price_kes = r2(x$price_kes), price_usd = r2(x$price_usd), low = r2(x$low), high = r2(x$high), status = x$price_status,
    source = x$price_source, source_ids = x$price_ids, note = x$note,
    crosscheck = list(method_kes_t = r2(x$method_usd * FX), knbs_farm_kes_t = r2(x$es_kes_t), knbs_napr_implied_kes_t = r2(x$knbs_implied_kes_t),
                      pin_kes_t = r2(x$pin_kes_t), fao_producer_price_kes_t = r2(x$fao_pp_usd * FX)))),
  livestock_county_prices = lapply(split(lp[order(county, pkey)], by = "county"), function(x)
    setNames(lapply(seq_len(nrow(x)), function(i) list(sale_price_kes = r2(x$off[i]), stock_price_kes = r2(x$stock_price[i]),
      status = x$status[i], source = x$src[i], source_ids = x$ids[i])), x$pkey)),
  milk_county_prices = setNames(lapply(seq_len(nrow(milkp)), function(i) list(kes_per_l = r2(milkp$milk_price[i]),
    status = milkp$milk_status[i], source = milkp$milk_source[i], source_ids = milkp$milk_ids[i])), ckey$county[match(milkp$gaul1_code, ckey$gaul1_code)]),
  zones = setNames(lapply(seq_len(nrow(ckey)), function(i) list(model_zone = ckey$zone[i], text_zone = ckey$zone_text[i], source_ids = ckey$zone_source_id[i])), ckey$county),
  no_price = list(species = c("Ducks", "Geese", "Turkeys", "Rabbits"), note = "No 2021 live-price source; excluded from stock."),
  sources = lapply(split(reg_used, by = "source_id"), function(x) as.list(x[, -1])),
  provenance = list(builder = "data/KE-enso-explorer/_sources/build_valuation_matrix.R (v3)",
                    parameters = "data/KE-enso-explorer/_sources/valuation_evidence/valuation_parameters.csv",
                    registry = "data/KE-enso-explorer/_sources/valuation_evidence/source_registry.csv",
                    review = "playbook/handovers/KE-enso-explorer/dispatches/2026-10-15_valuation-engine-adversarial-review.md",
                    reconciliation = "data/KE-enso-explorer/_sources/economic_valuation_reconciliation.csv",
                    licence_caveat = "BETA, NOT FOR REDISTRIBUTION. NDMA-derived values ((c) NDMA, All Rights Reserved; no licence) are annual county medians shown under research fair dealing while NDMA permission is sought (hazards_prototype #51). Not for the CGIAR Data Hub, the Atlas S3 filestore or download links until permission is granted (valuation_evidence/ndma_licence_assessment.md)."))
write_json(prices_json, file.path(D, "economic_valuation_prices.json"), auto_unbox = TRUE, pretty = TRUE, digits = NA, na = "null", null = "null")
logm("   wrote economic_valuation_prices.json")

meta <- function(name, title, method, coverage, cols, n) list(
  dataset = name, title = title,
  source = "See economic_valuation_prices.json 'sources' and _sources/valuation_evidence/source_registry.csv (per-row *_source_ids).",
  citation = "KNBS NAPR 2024/2025, Economic Survey 2025, KPHC 2019; NDMA bulletins 2019-21; KAMIS; AFA Yearbook 2025; HCD HVR 2022; Behnke & Muthami 2011 (audited); Field 1985; Kuria et al. 2016; Thiakunu et al. 2024; MapSPAM 2020.",
  license = "BETA, NOT FOR REDISTRIBUTION. Contains values derived from NDMA County Drought Early Warning Bulletins ((c) NDMA, All Rights Reserved; no licence), shown as annual county medians under research fair dealing while NDMA permission is sought (hazards_prototype #51). Do not publish to the CGIAR Data Hub, the Atlas S3 filestore or any download link until permission is granted. Other inputs: KNBS public statistics; MapSPAM CC-BY-4.0.",
  fetched_on = format(Sys.Date()), method = method, coverage = coverage,
  used_by = "notebook Section 1.2 valuation engine (not yet wired)", grain = sprintf("%d rows", n), columns = cols)
write_json(meta("economic_valuation_baseline", "Crop and livestock valuation baseline by county, 2021 KES",
  "build_valuation_matrix.R v3; parameters valuation_parameters.csv; every row carries quantity/price/param/zone source ids resolvable in source_registry.csv (build gate). Livestock and products 2021 only. Dairy herd: KPHC share, scaled in highland counties only (national dairy herd therefore differs from NAPR T6.1; see reconciliation).",
  sprintf("47 counties; crops %d-%d (+ horticulture 2021); livestock and products 2021.", min(crops$year), max(crops$year)), names(cb), nrow(cb)),
  file.path(D, "economic_valuation_baseline.meta.json"), auto_unbox = TRUE, pretty = TRUE)
write_json(meta("economic_valuation_subcounty_weights", "IEBC constituency allocation shares for county valuation totals",
  "share_j = w_j / county sum. Livestock and products: KPHC 2019 by constituency (census sub-county -> IEBC crosswalk). Crops and horticulture: MapSPAM 2020 physical area. weight_fallback = land-area shares where the prior is zero.",
  "290 constituencies, 47 counties.", names(sw), nrow(sw)),
  file.path(D, "economic_valuation_subcounty_weights.meta.json"), auto_unbox = TRUE, pretty = TRUE)

# acceptance table for the Section 1.2 build: county totals at default parameters (KES)
fwrite(b21[in_totals == TRUE, .(stock_kes = sum(stock_kes, na.rm = TRUE), flow_kes = sum(flow_kes, na.rm = TRUE),
                                n_rows = .N), by = .(gaul1_code, county, sector)][order(gaul1_code, sector)],
       file.path(SRC, "economic_valuation_expected_totals_2021.csv"))
tot <- b21[in_totals == TRUE, .(stock_musd = sum(stock_usd, na.rm = TRUE) / 1e6, flow_musd = sum(flow_usd, na.rm = TRUE) / 1e6), by = .(county, sector)]
logm("8. 2021 totals, selected counties (million USD)")
print(dcast(tot[county %in% c("Marsabit", "Turkana", "Wajir", "Garissa", "Mandera", "Isiolo", "Nakuru", "Kiambu")],
            county ~ sector, value.var = c("stock_musd", "flow_musd"), fill = 0), digits = 4)
logm(sprintf("   national 2021: stock %.0f M USD; flow %.0f M USD", sum(tot$stock_musd), sum(tot$flow_musd)))
dbDisconnect(con, shutdown = TRUE)
logm("done")
