# Site snapshots (issue #27)

The repo is this site's source of truth, but it should not be its only
copy. `tools/snapshot_site.py` archives the full site tree — built
pages, `images/`, `gallery.json`, `downloads/`, the `photos/` sources,
and the `tools/` needed to rebuild — as a dated zip **outside GitHub**:

    python tools/snapshot_site.py
    # -> ~/workspace/prismthief-site-snapshots/snapshot-YYYYMMDD-HHMMSS.zip

Each archive is self-describing (`SNAPSHOT-INFO.txt` records the date,
the repo head it was taken from, and the file count) and self-contained:
everything needed to re-host or rebuild the site is inside. The script
is safe to run on any schedule; each run adds one archive and never
overwrites. (Recurring scheduling is operated from Ember's workspace
side; the script itself is the mechanism.)

## Restore

The realistic disaster is a GitHub account lockout, not an intrusion.
Recovery is deliberately boring:

1. Pick the newest snapshot zip and unzip it anywhere:
   `unzip snapshot-YYYYMMDD-HHMMSS.zip -d restored/`
2. The unzipped tree **is** the site. Either:
   - serve the folder with any static host (`python3 -m http.server`
     for a local check), or
   - push the tree to a fresh GitHub repo with Pages enabled — it
     deploys as-is, no build step required.
3. Verify the restore before calling it done:
   `python tools/check_live.py --base-url <new base URL>` from inside
   the restored tree — every file must match `site-manifest.json`.
   For a local check, serve the folder and pass
   `--base-url http://127.0.0.1:8000/`.
4. If the original repo is recovered later, the snapshot tree can be
   diffed against it file-for-file; the manifest hashes make any
   divergence explicit.

The restore was test-run end to end when this was set up (issue #27):
the snapshot was unpacked to a scratch directory, served locally, and
all manifested files verified against both the manifest and the live
site.
