# Kenya ENSO Explorer beta · 3.15.0 · build 303120301

[Live notebook](https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html) · [Deployment commit](https://github.com/peetmate/ke-enso-explorer/commit/91b41b96d3ade012067050bf6fa0eaf1b41bb284)

The deployment identifies source commit `6c6ecf25208f221420feb72c50cae4baf552e9a4`. This package retains its Quarto notebook unchanged. The release metadata matches the deployed file byte for byte. All 306 Observable cells match after accounting for one fallback build label. The deployed HTML retains 303112403 in that fallback. The source uses 303120301, the build displayed by the live notebook.

## Atlas runtime revision 2

The post-render hook stages 34 cleared files. For 25 other attachments, it configures Quarto to fetch the version at the deployment commit when needed. These files are absent from the Atlas repository and rendered site. Browser access to GitHub's raw content service is required. The notebook version and build are unchanged.

## Verification on 16 December 2026

All 25 remote files matched the live site byte for byte. Of the 21 local attachments, 20 matched exactly. The remaining file, `provenance.json`, omits two machine-specific paths. Run `python3 release/verify_package.py --runtime` after rendering to verify the staged files and remote hashes.

The complete development source passed 12 static checks and data assertions. Those checks use methods documentation and inputs outside this package.

The development inventory flags missing historical assets and incomplete external-use records. The distribution manifest excludes 23 runtime resources plus two boundary files on hold. See [data dispositions](RIGHTS_PROVENANCE_MATRIX.md) and [the runtime file list](RELEASE_AUDIT.json). The public package omits local machine paths from test configuration and provenance metadata. No data access or redistribution rights are implied by the code licence.
