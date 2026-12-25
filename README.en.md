# Shohan Jump 3

A QGIS plugin that moves the map to *Shohan* (forest sub-compartments) and forest roads in Japan's National Forests, by number or name.

[日本語 README](README.md)

![QGIS](https://img.shields.io/badge/QGIS-3.34%2B-green)
![Version](https://img.shields.io/badge/version-3.3.4-blue)

| Tool | What it does |
|------|--------------|
| Shohan Jump (小班JUMP) | Jump to sub-compartments by office, compartment number and name, or in bulk by pasting an Excel table |
| Rindo Jump (林道Jump) | Jump to a forest road by office and road name, with one saved tab per layer |

## Requirements

- **QGIS 3.34 or later** (no extra libraries needed)

## Installation

1. Get the distribution ZIP (`shohan_jump_3_x_y_z.zip`).
2. In QGIS, open **Plugins → Manage and Install Plugins → Install from ZIP** and select it.

Two icons are added to the **国有林ツールバー** (National Forest toolbar), also available under **Plugins → 国有林ツール**. If the toolbar is hidden, enable it from **View → Toolbars**.

## Shohan Jump

### Required fields

| Field | Type | Content |
|-------|------|---------|
| `署名称` | String | Office name (not needed if the office box is left blank) |
| `林班主番` | Numeric | Compartment (Rinpan) main number |
| `小班名` or `小班名称` | String | Sub-compartment name (hiragana) |
| `小班枝番` | Numeric | Sub-compartment branch number |

### Usage

1. Choose the **小班区画レイヤ** (parcel layer). A layer named `小班区画` is selected automatically.
2. Choose the **署名称** (office). Leave it blank to skip office filtering.
3. Enter **林班主番** (compartment) and **小班名・小班枝番** (name and branch), then press **OK**.

| Input | Matches |
|-------|---------|
| `い` | い (branch 0) |
| `い1` | い1 |
| `いい1ろろ2` | い, い1, ろ, ろ2 |
| (blank) | All sub-compartments in the compartment |

Full-width digits and zero-padded branches such as `い０１` are converted to `い1`.

### Bulk input from Excel

Turn on **Excelからコピー＆ペースト** and paste your table.

| A (compartment) | B (name) | C (branch, optional) |
|-----------------|----------|----------------------|
| 10 | い1 | |
| 10 | ろ | |
| 12 | は | 2 |

A blank B cell selects the whole compartment. Header rows are skipped.

### Options

| Option | Default | When on |
|--------|---------|---------|
| ズーム時に地物を選択 (keep selection) | Off | Features stay selected after zooming |
| ズーム後にフォームを閉じる (close after zoom) | On | The form closes on OK |
| キャンバスの縮尺を固定 (lock scale) | Off | The map recentres without changing scale |

> To see messages such as **小班が存在しません。** ("No such sub-compartment."), turn **close after zoom** off. When it is on, the form closes before you can read them.

## Rindo Jump

1. Choose the **林道レイヤ** (road layer).
2. Check the **署情報フィールド** (office field) and **路線名フィールド** (road name field).
3. Set the office (code or name) and road name, then press **OK**. Both are exact matches.

| Field | Names selected automatically |
|-------|------------------------------|
| Office | `署コード` `署名称` `森林管理署` `署CD` `署コード番号` |
| Road name | `林道名` `路線名` `名称` `name` `Name` |

- Add a tab with **＋**, remove it with **×**, rename it by double-clicking (up to 20 tabs).
- Office codes are shown with office names, e.g. `石狩森林管理署（100）`. The default is the Hokkaido Regional Forest Office. For another region, set the bureau name in the `QSettings` key `HokkaidoITTeam/RindoJump/bureau`.

## Notes

- Inputs and options are saved in your QGIS user profile and restored next time.
- A Shohan Jump search clears the selection on all layers.
- The user interface is Japanese only.
- See [metadata.txt](metadata.txt) for the changelog.

## License and authors

- License: [GNU GPL v2.0 or later](LICENSE)
- Authors: Hokkaido IT Team (initial release by Takeru Sanda)
- Bug reports and requests: [Issues](../../issues)

The authors accept no liability for damage arising from use of this plugin. Verify results against the source data.
