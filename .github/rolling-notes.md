<!-- markdownlint-disable-file MD013 MD041 -->
<!-- The latest build's release notes: .github/scripts/rolling.sh fills in each ${NAME} and drops -->
<!-- the lines that are a comment like these. A paragraph per line, as GitHub shows a release's text. -->
Built from main: each push to main, and each manual run on main, replaces the files and moves the tag to its commit, so the tag and the source code here are the commit the files were built from.

## Which file you need

- **A MobiFlight profile for your aircraft**, `avionics-panel-ifr1-<profile>.mfproj`: a ready project for MSFS 2024 and MobiFlight 11.3.1.5 or newer, with Octavi's plugin closed. MobiFlight binds the project to the IFR-1 by itself; the AP keys' lights are meant to follow the autopilot. Of them only the Bonanza's VNV has been flown on the device yet ([To check on the device](${CHECKS}); [Setting up](${SETUP})). The profiles:${PROFILES}
- **Something to print**, `avionics-panel-ifr1-cards.zip`: for each profile a quick-reference card (`avionics-panel-ifr1-<profile>-card.html`, what every control sends) and a cheat sheet (`-sheet.html`, the IFR-1 with what every control does); `index.html` lists them all ([Downloads](${README}#downloads)), also to read on [GitHub Pages](https://saschagrunert.de/ifr1-mobiflight/).

`SHA256SUMS` holds the files' hashes (`sha256sum --ignore-missing -c SHA256SUMS` checks the ones you have; on Windows, compare what `Get-FileHash <file>` prints in PowerShell with the file's line), and `gh attestation verify <file> -R ${GH_REPO} --source-ref refs/heads/main` shows that a file was built here, from main.
