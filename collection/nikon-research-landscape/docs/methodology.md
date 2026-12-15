# Methodology: GitHub scans, growing the mirror, the fake filter

[Русская версия](methodology.ru.md)

Proven in practice in the research series of 2026-11-15…12-03. Environment: Windows + Git Bash, `Z:` is a NETWORK drive, the `gh` CLI is not installed.

## 1. How GitHub is scanned

| Resource | Limit (unauthenticated) | How we use it |
|---|---|---|
| `api.github.com/search/repositories` | 10 requests/min, 1000 results max | Search `q=nikon&sort=updated&order=desc&per_page=100&page=1..2` = 2 requests instead of 20 web pages (same order). Likewise `q=nikon+z50`, `q=sony+firmware+open-gate`, `q=milbeaut`, etc. |
| `api.github.com` (everything else: orgs, repos) | 60 requests/hour per IP | Org repo list: `orgs/ArcaneLantern/repos?per_page=100`; metadata of individual repos |
| `raw.githubusercontent.com/<owner>/<repo>/HEAD/README.md` | unlimited | Reading READMEs without cloning — the main keep/drop filter |

Practice:

1. **Diff against history** is the key step: a new top list is compared against the snapshots in `docs/snapshot-2026-11/` and the actual `ls mv10/sources` (one flat `ls | head -N`, never recursion — recursive find/grep/du freezes a network drive).
2. Value markers are assigned immediately: **[EXT-CAM]** verified on hardware by the authors (their words in README/issues), **[STATIC]** our firmware statics, **[HYP]** hypothesis; negative results and "noise" are marked separately.
3. READMEs of priority repos (~25 per series) are saved into `raw/readmes/` for quoting.
4. Deep dives are shallow clones of 3–5 key repos into a **temp folder on the local disk** (not into `sources`): PORT_NOTES, designs/*.json, tooling. Only what passes the §3 filter gets into `sources`.
5. A series is run by 2–3 parallel sub-investigations (A1=org, A2=ecosystem, A3=search); each writes an INTERIM file after every step (context loss is normal), the finale is a REPORT-RU.md. Examples: [github-round-2026-12-03/](github-round-2026-12-03/README.md).
6. Table reproducibility scripts: [build_table.py](github-round-2026-12-03/build_table.py) and [mk_table.py](github-round-2026-12-03/mk_table.py) (rebuild the top-200 table from the raw JSON).

## 2. How to grow the mirror

Conventions:

- Folder = `<owner>_<repo>`; if the repo name contains a hyphen — `<owner>_--_<repo>` (we always pass the directory name explicitly).
- Clone strictly `--depth 1 --single-branch` (the mirror is a reference, not history).
- Downloads run **sequentially** (two parallel clone chains survived the network, but no more); objects up to 1 GB are fine.
- Before recommending a clone — check existence with **a single `ls`** (`ls mv10/sources > file`), otherwise duplicates appear.
- Updates: `git -C <folder> pull --ff-only` (see `refresh` in the A3 script).

Ready-made scripts: [download_a1_arcanelantern.sh](github-round-2026-12-03/download_a1_arcanelantern.sh) (9 ArcaneLantern clones), [download_a2_sony.sh](github-round-2026-12-03/download_a2_sony.sh) (24 Sony/Sigma/Fuji repos), [download_a3_nikon.sh](github-round-2026-12-03/download_a3_nikon.sh) (22 clones + 12 pulls). Template:

```bash
#!/bin/bash
set -u
DEST="<local-sources-mirror>"
clone() {
  url="$1"; dir="$2"
  if [ -d "$DEST/$dir" ]; then echo "SKIP (exists): $dir"; return; fi
  if git clone --depth 1 --single-branch "$url" "$DEST/$dir" >/dev/null 2>&1; then
    echo "OK: $dir"; else echo "FAIL: $dir ($url)"; fi
}
clone https://github.com/OWNER/REPO.git "OWNER_REPO"
```

Size history: ~120 (11-20) → 191 (11-25) → **247 (12-03)**. After growing the mirror, update [sources-mirror-index](sources-mirror-index.md).

## 3. The SEO-fake and noise filter (a mandatory trust rule)

The problem is real and growing with the topic: the "nikon" tops by stars and updates include showcases unrelated to firmware.

**Reference case:** `Querybuild/nikon-nx-studio-2026` — **326 stars**, "Nikon Nx Studio 2026 for Windows" — in reality an SEO documentation page for Nikon's official application; no source code, "Rust" in the API is decoration. Star inflation is obvious from the repo history.

Rules:

1. **Trust**: `camera-tested` / `hardware-verified` / `proven` markers with the camera and firmware version stated; **negative results** ("X does not work because Y" — fakes never write these: examples `RebornTGW_--_Sony-Open-Gate-Lab`, `eddysangalli/a7s-ii-OpenGate-Tests`); reproducible artifacts (stock SHA-256, patch specs, selftests).
2. **Do not trust**: star counts, account age, polished READMEs without a single address/byte, "AI research" without a trace of a camera, code-less repos.
3. **Do not clone**: auto-generated per-model wrappers of one toolkit (`iampaulc/nikon-dXXX-firmware-tools` ×20), companions containing decompilations and unpacked firmware (legally questionable), documentation showcases for official products.
4. Quick pre-clone check: commit history (showcases usually have 1–5 commits in one day), the repo author (is it really the known developer), issues/testers, does the API language match the claimed one.

## 4. Documentation and safety discipline

- Evidence classes in all our documents: **[CAM]** on camera, **[QEMU]** QEMU, **[UNI]** Unicorn, **[STATIC]** firmware bytes, **[CALC]** calculation, **[HYP]** hypothesis; other people's results are **[EXT-CAM]** (according to their words).
- The workspace is read-only by agreement: growing the sources mirror ([`mv10/sources`](sources-mirror-index.md)) is the only permitted write.
- No Nikon firmware binaries or keys in public repositories; authors' policies are respected: AGPL (z63-patch) — read-only, Fenestra CC BY-NC-SA + "do not flash" — ideas only, FReLIT PolyForm NC, iAnywhere Blue SDK headers "Confidential" — constants/names only.
- The rule learned from ArcaneLantern: **never write persistent (flash-surviving) components from the forbidden categories**; the forbidden lists live in [z50-sapp](https://github.com/n510z/z50-sapp) (our adaptation of their AGENTS.md).
