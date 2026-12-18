# Analyses

Each finding with code has a folder here named for the finding's id: `analyses/<id>/`.

The folder holds the code, a lockfile (for example `uv.lock` or `renv.lock`), and a README giving the command that reproduces the finding's numbers and figures. Raw data are not committed. Scripts download inputs from the sources listed in the finding's `data` field and verify their checksums.
