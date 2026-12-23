// Frozen browser inputs. Only exact provider-reviewed editions belong here.
export const assets = {
  "data/KE-enso-explorer/kenya_trade_partners.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=un-comtrade/region=kenya/processing=analysis-ready/version=v303120301/variable=partners/un-comtrade_partners_kenya_v303120301.parquet",
    "sha256": "f1a69aa0d792b6b0e4218702d64e06994a0ba5e76b0c94a6be467505bfdfbdab"
  },
  "data/KE-enso-explorer/kenya_trade_macro_display.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=faostat-un-comtrade/region=kenya/processing=analysis-ready/version=v303120301/variable=balances/faostat-un-comtrade_balances_kenya_v303120301.parquet",
    "sha256": "9241b68afe037dad9dba98c35f81074c95a8ffc68c58a39b8d5e51cd58f22e25"
  },
  "data/KE-enso-explorer/population_knbs_census_adm1.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=exposure/type=population/source=knbs-kphc/region=kenya/processing=analysis-ready/version=v2019.1/variable=county-population/knbs-kphc_county-population_kenya_v2019.1.parquet",
    "sha256": "647ed245daed92ae5b92828d1647afa86eb73ac9a21784d071459e16fe3212d2"
  },
  "data/KE-enso-explorer/exposure_gfm_seasonal.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=exposure/type=intersect/region=kenya/processing=analysis-ready/exposure_gfm_seasonal.parquet",
    "sha256": "fd292d8f6fd7a2f8d58ff555218f699e690e3047dc25d4ba3fc30be51e8554a1"
  },
  "data/KE-enso-explorer/exposure_totals.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=exposure/type=intersect/region=kenya/processing=analysis-ready/exposure_totals.parquet",
    "sha256": "4d24fcd621cc034c16cd7e3b06c07a9e8645af92d071e4432a1cd0733a96cf3c"
  },
  "data/KE-enso-explorer/gesi_v2.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=knbs-gender/region=kenya/processing=analysis-ready/version=v2025.1/variable=county-gender/knbs-gender_county-indicators_kenya_v2025.1.parquet",
    "sha256": "c6647e96a217ec875d94c410e26ec2023df6cea59087eb1f7ee9c8c4c8320c05"
  },
  "data/KE-enso-explorer/knbs_napr_livestock.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=knbs-napr/region=kenya/processing=analysis-ready/version=v2024.1/variable=knbs-napr-livestock/knbs_napr_livestock.parquet",
    "sha256": "a7c5ad0bed800f5362928d749e9bac33a8c6053292ae2906833d34037c274788"
  },
  "data/KE-enso-explorer/knbs_napr_livestock_products.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=knbs-napr/region=kenya/processing=analysis-ready/version=v2024.1/variable=knbs-napr-livestock-products/knbs_napr_livestock_products.parquet",
    "sha256": "0125c8120ac3764fd67d72426f39949e78e1f77730e3ffdf62ea6f9fa6f3dc87"
  },
  "data/KE-enso-explorer/xbt_trade.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=fews-net-xbt/region=kenya/processing=analysis-ready/version=v202409/variable=xbt-trade/xbt_trade.parquet",
    "sha256": "b791f4c710129c33c567c2362c2f2a7bb85c4ded3227b4a976ec3cbc7d707420"
  }
};

export async function cloudBlob(asset) {
  const response = await fetch(asset.url, {credentials:"omit", redirect:"error", signal:AbortSignal.timeout(45000)});
  if (!response.ok) throw Error("Could not load the reviewed data edition.");
  const buffer = await response.arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", buffer));
  if (Array.from(digest, b => b.toString(16).padStart(2, "0")).join("") !== asset.sha256)
    throw Error("The data edition has changed. Please contact the Atlas team.");
  return new Blob([buffer], {type:"application/vnd.apache.parquet"});
}

export async function verifiedCloud() {
  const trade = Object.entries(assets).filter(([path]) => path.includes("/kenya_trade_"));
  return Object.fromEntries(await Promise.all(trade.map(async ([key,asset]) =>
    ["/"+key, URL.createObjectURL(await cloudBlob(asset))])));
}
