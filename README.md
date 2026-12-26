# MantraLunar · Punktfunk Plugin Catalogue

An independent plugin source for [Punktfunk](https://docs.punktfunk.unom.io/), bringing native Linux AppImage integration to the Punktfunk game library.

The catalogue is hosted on GitHub Pages and is designed to support installation and updates directly through the Punktfunk Web UI.

## Available plugins

| Plugin | Description | Platform |
| --- | --- | --- |
| **AppImage** | Automatically discovers AppImage games and imports their embedded metadata and artwork into the Punktfunk library. | Linux |

## Installation

> [!NOTE]
> The AppImage plugin has been used successfully on RakuOS. The GitHub Pages distribution channel is currently experimental; native catalogue installation and updates are still being validated. Check the [deployment workflow](https://github.com/mantralunar/punktfunk-plugin-index/actions/workflows/pages.yml) before using this source.

### Add the plugin source

1. Open the Punktfunk Web UI.
2. Navigate to **Plugins → Sources**.
3. Select **Add source**.
4. Enter **MantraLunar** as the source name and the following catalogue URL:

   ```text
   https://mantralunar.github.io/punktfunk-plugin-index/v1/index.json
   ```

5. Paste the following public key into the source's public key field:

   ```text
   ed25519:Z69C4IZW1XBy1t1FmSE1a7Q8ybQmxS3gQmzrXxk5n9g=
   ```

   The key is also available in [public-key.txt](public-key.txt).
6. Open the plugin browser, select **AppImage**, and install it.

### Configure the AppImage plugin

- Set the directory containing your AppImages (defaults to `~/Games` on the Punktfunk host).
- Approve read access to your game directory.
- Approve write access to the dedicated artwork cache at `~/.cache/punktfunk/appimage-artwork`. If the directory does not exist, create it on the host as the user running Punktfunk.
- Allow the plugin to complete its initial scan.

Your compatible games should then appear in the Punktfunk library, ready to launch and stream.

### Requirements

- A Linux Punktfunk host with the plugin runner enabled. The catalogue currently targets Punktfunk 0.49.0 or later; broader version compatibility has not been established.
- `unsquashfs` from the squashfs-tools package.
- Executable Type 2 AppImages containing supported AppStream metadata.

## AppImage integration

The plugin uses the information already embedded in each AppImage. It is not a metadata scraper.

### Features

- Imports AppStream names, descriptions, developers, categories and keywords.
- Imports compatible embedded artwork, including portraits, heroes, headers and logos.
- Automatically discovers new games and updates existing library entries.
- Removes plugin-managed entries when their AppImages disappear from a successfully scanned directory.
- Preserves game identity across file renames and application updates.
- Scans at startup, after watched filesystem changes and every 15 minutes.
- Uses file-stability checks to reduce the risk of importing incomplete downloads or synchronised files.
- Supports optional recursive scanning and importing non-game applications.

No SteamGridDB or IGDB API keys, external metadata services, additional background daemons or FUSE mounts are required for discovery.
