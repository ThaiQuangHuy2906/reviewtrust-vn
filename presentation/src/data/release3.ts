// Verified public Azure Container Apps release-3 evidence.
// Cross-checked automatically by presentation/tests/math.test.mjs against
// reproducibility/release/release3_azure_acceptance.json and
// reproducibility/release/release3_r05_load_test.json.
// Kept outside web/js/evidence-data.mjs so tracked_app_sources() (181/181
// source_sha256) remains byte-identical to deployed release-3 (ebc7b59).

export const RELEASE3_DEPLOYED = {
  tag: "release-3",
  sourceCommit: "ebc7b5979eafa77324a8608d9baf5c323a80b736",
  shortCommit: "ebc7b59",
  bundleId: "0f54d7e49fa0",
  ociIndexDigest: "sha256:be8c04c54540e17435a67f4fd051ff95a75258be704ac8369e9c64c539e022ea",
  publicUrl: "https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io",
  guardModel: "M4 (vinai/phobert-base, MIT, seed 42, T = 1,212031)",
  insightModel: "I2 (vinai/phobert-base, MIT, seed 42, tau = 0,50)",
  matchgateMode: "display_only",
  productImportFlag: false,
  hosting: "Azure Container Apps (Malaysia West, 2 vCPU / 4 GiB, min 0 / max 2)",
  rollback: {
    tag: "release-2",
    bundleId: "2377ef1b19bb",
    ociIndexDigest: "sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea",
  },
  audit: {
    appFilesAllowed: 230,
    layersScanned: 14,
    layerFilesScanned: 47147,
    credentialMatchesOutsideHfXet: 0,
    pagesVerified: 6,
  },
  coldStartS: 26.462,
  coldStartBudgetS: 120.0,
  memory: {
    cgroupPeakGiB: 1.2862,
    procSumVmHwmGiB: 2.1321,
    budgetGiB: 3.6,
  },
  r05: {
    durationS: 312.0,
    concurrentUsers: 2,
    totalRequests: 124,
    http200: 103,
    http429: 21,
    http5xx: 0,
    endpoints: {
      analyze: { p50s: 0.1245, p95s: 0.9816, maxS: 9.2108, budgetS: 1.5 },
      explain: { p50s: 0.5169, p95s: 1.858, maxS: 2.0618, budgetS: 10.0 },
      product50: { p50s: 6.726, p95s: 10.3853, maxS: 16.229, budgetS: 20.0 },
      batch200: { p50s: 2.8894, p95s: 2.941, maxS: 2.9468, budgetS: 60.0 },
    },
  },
} as const;
