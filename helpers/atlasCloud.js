// Frozen browser inputs. Only exact provider-reviewed editions belong here.
export const assets = {
  "data/KE-enso-explorer/kenya_trade_partners.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=un-comtrade/region=kenya/processing=analysis-ready/version=v303120301/variable=partners/un-comtrade_partners_kenya_v303120301.parquet",
    "sha256": "f1a69aa0d792b6b0e4218702d64e06994a0ba5e76b0c94a6be467505bfdfbdab"
  },
  "data/KE-enso-explorer/kenya_trade_macro_display.parquet": {
    "url": "https://digital-atlas.s3.amazonaws.com/domain=socioeconomic/type=economic/source=faostat-un-comtrade/region=kenya/processing=analysis-ready/version=v303120301/variable=balances/faostat-un-comtrade_balances_kenya_v303120301.parquet",
    "sha256": "9241b68afe037dad9dba98c35f81074c95a8ffc68c58a39b8d5e51cd58f22e25"
  }
};

export async function verifiedCloud() {
  const entries = await Promise.all(Object.entries(assets).map(async ([key, asset]) => {
    const response = await fetch(asset.url, {credentials:"omit", redirect:"error"});
    if (!response.ok) throw Error("Could not load the reviewed data edition.");
    const buffer = await response.arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", buffer));
    if (Array.from(digest, b => b.toString(16).padStart(2, "0")).join("") !== asset.sha256)
      throw Error("The data edition has changed. Please contact the Atlas team.");
    return ["/" + key, new Blob([buffer], {type:"application/vnd.apache.parquet"})];
  }));
  return Object.fromEntries(entries.map(([key,blob]) => [key, URL.createObjectURL(blob)]));
}
