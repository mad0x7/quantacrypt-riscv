# Inventory

The compact package keeps the hardware sources, tests, build inputs, human-authored documents and board evidence. It omits installed compilers, duplicate handoff archives and working trees, build caches, temporary render pages and images exported from documents. Those exclusions do not remove embedded figures from the reports. Source filenames needed by scripts or third-party licenses remain in place; some identical complete components and duplicate programming-file references use relative links. Use a filesystem that supports symbolic links for builds.

From this folder’s parent run `sha256sum --quiet -c 09_Inventory/SHA256SUMS` to check the regular files. `Links.tsv` lists internal path references.
