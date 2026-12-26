# MantraLunar Punktfunk Plugin Catalogue

Experimental GitHub Pages-hosted, read-only npm-compatible registry. **No npm account, npm publish, package registry service or homelab containers.** Uses the original working AppImage plugin v0.1.2 tarball, unchanged. All runtime dependencies are already bundled.

## Trial setup

1. Create an empty **public** GitHub repository named `punktfunk-plugin-index`, owned by your account.
2. Extract this ZIP and upload the **contents** of the project directory, including the hidden `.github` directory, to its `main` branch.
3. Under repository Settings → Pages → Build and deployment, set Source to **GitHub Actions**.
4. Under Actions → Build and test plugin catalogue, choose Run workflow (or push to main again).
5. Wait for all three jobs (build, deploy, verify-live) to succeed. The final job prints the exact catalogue URL. For a repository at `mantralunar/punktfunk-plugin-index`, the default is:

   `https://mantralunar.github.io/punktfunk-plugin-index/v1/index.json`

6. Open Punktfunk → Plugins → Sources → Add source. Name: MantraLunar. Paste the catalogue URL. Leave public key blank for this unsigned experimental trial.
7. Open Browse and locate AppImage. If already installed as `@mantralunar/plugin-appimage` 0.1.2, it may show installed, rather than offering an update. Do not remove your working plugin just to test. Test a future version when available. The native host UI still needs a live installation/update test; successful Bun installation alone does not prove host compatibility.

Do not add the source if the live verification fails. The likely failure is GitHub Pages' handling of encoded slash requests for scoped package names, or Bun resolving a dependency outside the static catalogue. The Actions logs show the failed request or installer diagnostic. There is no fallback to weakening Punktfunk security.

## File layout

- packages/ contains immutable released tarballs. This trial includes the actual original v0.1.2.
- release-reviews.json records the date the release was selected for the catalogue by its maintainer. The initial date is for this experimental packaging check, not an independent security review or an endorsement from unom.
- scripts/build.py generates the static registry, catalogue, and byte-for-byte copies of the tarballs.
- scripts/smoke.py validates the catalogue integrity pin and installs the package using npm or Bun in a temporary clean directory with lifecycle scripts disabled.
- .github/workflows/pages.yml runs both local installer checks, deploys Pages, and validates the live deployment with Bun.

The static registry exposes `registry/@mantralunar/plugin-appimage` as an extensionless JSON file. npm/Bun request the percent-encoded scoped name and the static host must correctly decode it. The metadata's dist.tarball points to the co-hosted immutable archive. Pages serves both package metadata and tarballs, so no separate GitHub Release is necessary for this trial. Future automation can ingest GitHub Release assets; currently dropping a new tarball into this repo is the one manual publishing step.

## Publish a new version

Keep the internal manifest name and plugin ID unchanged. Add the actual release archive as `packages/mantralunar-plugin-appimage-MAJOR.MINOR.PATCH.tgz`, add its review date to release-reviews.json and commit. Never replace an existing version's bytes. The generator selects the highest stable version, retains previous versions' package metadata and calculates integrity from the actual archived bytes. The catalogue pins one version only. The workflow re-tests the package and re-deploys Pages. Punktfunk should then offer the pinned version as an update.

Minimum host 0.49.0 is the known working installation in this project, not a verified minimum compatibility test.

## Security and limitations

Initial catalogue is unsigned to reduce setup complexity. It still declares an exact SHA512 package integrity hash. This checks the tarball against the index, but does NOT protect against someone who can change both files. Only add a GitHub account/repository you control and protect that account. Do not confuse the External source badge with official verification. Ed25519 signature support can be added after this proof of concept passes; do not put private signing keys in public repositories. No permissions within the existing plugin or sandbox have changed.

Local npm static-server installation of v0.1.2 succeeded. Bun and actual Punktfunk catalogue installation/update have not yet been tested in this environment; the workflow is intended to establish whether GitHub Pages and Bun work together. Current hosting and deployment are not yet performed.

Reference: https://docs.punktfunk.unom.io/docs/developers/writing-plugins
