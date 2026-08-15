# Shohan Jump 3

A QGIS plugin that selects and zooms to *Shohan* (forest sub-compartment) features in Japan's National Forest parcel layers, filtering by office name, Rinpan number, Shohan name and branch number.

[日本語 README](README.md)

![QGIS](https://img.shields.io/badge/QGIS-3.34%2B-green)
![Version](https://img.shields.io/badge/version-3.1.0-blue)

---

## Background

Japan's national forests are divided administratively into *Rinpan* (compartments) and *Shohan* (sub-compartments), each identified by a number and a hiragana character. Field staff routinely need to locate a parcel such as "compartment 10, sub-compartment い" — a task that normally means opening the attribute table and writing an expression by hand.

Shohan Jump replaces that with a small dialog: type the numbers, press OK, and the map canvas moves to the matching parcels.

- Filter by forest management office name, so a single layer covering several offices still works
- **Query several sub-compartments at once** (e.g. `いい1ろろ2`)
- Remembers your last input and restores it on the next run
- Choose whether the selection stays after the zoom, or is cleared automatically

<!-- Add screenshots here
![Dialog](docs/images/dialog.png)
![Result](docs/images/result.png)
-->

---

## Requirements

| Item | Requirement |
|------|-------------|
| QGIS | 3.34 or later (LTR recommended) |
| OS | Windows / macOS / Linux |
| Dependencies | None — uses only the PyQGIS and PyQt APIs bundled with QGIS |

---

## Installation

### From ZIP (recommended)

1. Download `shohan_jump_3_x_y_z.zip` from [Releases](../../releases).
2. In QGIS, open **Plugins → Manage and Install Plugins**.
3. Choose **Install from ZIP**.
4. Select the downloaded file and click **Install Plugin**.
5. Confirm that "Shohan Jump 3" is enabled under **Installed**.

### Manual installation

Extract the archive and copy the `shohan_jump_3` folder into your plugin directory, then restart QGIS.

| OS | Plugin directory |
|----|------------------|
| Windows | `C:\Users\<user>\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\` |
| macOS | `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/` |
| Linux | `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/` |

---

## Launching the plugin

- Click the icon on the **国有林ツールバー** (National Forest toolbar), or
- Go to **Plugins → 国有林ツール → 小班JUMP3**

> **Note:** The National Forest toolbar is designed to be shared across related plugins. If a toolbar with the internal object name `NationalForestToolbar` already exists, this plugin reuses it instead of creating a duplicate. If the toolbar is hidden, enable it from **View → Toolbars**.

---

## Layer requirements

The target vector layer must contain the following fields, **with exactly these names** — they are hard-coded in the plugin.

| Field | Type | Required | Purpose |
|-------|------|----------|---------|
| `署名称` | String | Optional | Forest management office name. Leave the dialog field blank to skip this condition |
| `林班主番` | Numeric | Yes | Rinpan (compartment) main number — exact match |
| `小班名` | String | Yes | Shohan name in hiragana — prefix match (`LIKE 'い%'`) |
| `小班枝番` | Numeric | Yes | Shohan branch number — exact match |

Polygon layers are assumed, but any vector layer carrying these fields will work.

---

## Usage

### 1. Shohan parcel layer

Select the layer to search. If the project contains a layer named `小班区画` — or any layer whose name includes that string — it is selected automatically.

### 2. Office name

Unique values from the `署名称` field are loaded into the combo box as soon as a layer is chosen. Pick one from the list or type it directly. **Leaving it blank disables office filtering**, which is convenient when the dataset covers a single office.

### 3. Rinpan number

Enter the compartment main number (1–9999).

### 4. Shohan name and branch number

Enter the sub-compartment name (a single hiragana character) followed by its branch number.

**Input rules**

- Digits immediately following a name character are read as the branch number (up to two digits).
- If no digits follow, the branch number is treated as **0**.
- Concatenate entries to query multiple sub-compartments in one run.
- Full-width alphanumeric characters are converted to half-width automatically.
- Leaving the field blank selects **every** sub-compartment in the given compartment.

**Examples**

| Input | Matches |
|-------|---------|
| `い` | い (branch 0) |
| `い1` | い1 |
| `い12` | い12 |
| `いい1` | い (branch 0), い1 |
| `いい1ろろ2` | い (branch 0), い1, ろ (branch 0), ろ2 |
| (blank) | All sub-compartments in the compartment |

### 5. Keep selection

- **Off (default)** — the selection is cleared once the zoom completes, leaving the map free of highlight colour for printing or visual checks.
- **On** — features stay selected, ready for inspection in the attribute table or for export.

### 6. OK

Matching features are selected and the canvas zooms to their **combined extent**, scaled by 1.15 to leave a margin. If the layer CRS differs from the project CRS, the extent is reprojected automatically.

When nothing matches, the dialog stays open and shows **小班が存在しません。** ("No such sub-compartment.") in red so you can adjust the query and retry.

---

## Persistence

The following inputs are stored via `QSettings` under the key `HokkaidoITTeam/ShohanJump3` and restored the next time the dialog opens:

- Shohan parcel layer (resolved by layer ID, then data source, then layer name)
- Office name
- Rinpan number
- Shohan name and branch number
- Keep-selection state

Settings are stored per QGIS user profile and are never written to the project file.

---

## Known limitations

- **Field names are fixed.** Datasets using names other than `署名称`, `林班主番`, `小班名` and `小班枝番` are not supported; rename the fields or expose them through a view before use.
- `林班主番` and `小班枝番` are compared as numbers. String-typed fields may produce an error or return no results.
- Shohan names are matched by **prefix** (`LIKE`), so every parcel sharing the first character is included.
- The user interface is Japanese only; no translation files (`i18n/*.qm`) are bundled.
- Running a search first clears the selection on **all** layers in the project.

---

## Changelog

| Version | Changes |
|---------|---------|
| 3.1.0 | Made selection retention optional (features are now cleared after zoom by default); added QSettings persistence for all dialog inputs |
| 3.0.10 | Updated the plugin icon |
| 3.0.9 | Changed the menu path to 国有林ツール → 小班JUMP3 |
| 3.0.8 | Zoom now fits the full extent of all selected features |
| 3.0.7 | Reuses an existing National Forest toolbar and sets the shared object name `NationalForestToolbar` |
| 3.0.6 | Moved the action from the standard Plugins toolbar to a dedicated National Forest toolbar |
| 3.0.5 | Bilingual description and changelog; improved icon metadata |
| 3.0.4 | New icon; action added to the plugin toolbar |
| 3.0.3 | Prevented a QGIS freeze caused by reopening the dialog while it was already open |
| 3.0.2 | Changed the author credit to Hokkaido IT Team |
| 3.0.1 | Reordered the UI; added dynamic defaults for layer and office name |
| 3.0.0 | Added office-name field selection and filtering |
| 2.0.0 | Added support for selecting multiple Shohan entries |
| 1.0.0 | Initial release |

---

## Development

```
shohan_jump_3/
├── __init__.py                    # classFactory
├── shohan_jump.py                 # Core logic: query, zoom, settings
├── shohan_jump_dialog.py          # Dialog class
├── shohan_jump_dialog_base.ui     # Qt Designer UI definition
├── metadata.txt                   # Plugin metadata
└── icon*.png                      # Icons in several sizes
```

Build a distributable archive by zipping the folder itself:

```bash
zip -r shohan_jump_3_1_0.zip shohan_jump_3 -x "*/__pycache__/*"
```

---

## License

<!-- Adjust to the license you actually adopt. GPL v2 or later is the norm for QGIS plugins -->
Released under the GNU General Public License v2.0 or later. See [LICENSE](LICENSE) for details.

---

## Authors

- **Hokkaido IT Team**
- Initial release developed by Takeru Sanda

Bug reports and feature requests are welcome via [Issues](../../issues).

---

## Disclaimer

This plugin was created to streamline internal workflows. The authors accept no liability for any damage arising from its use. Always verify results against the authoritative source data.
