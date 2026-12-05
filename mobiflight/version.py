# version.py - the commit these files are from, its date and short hash, which a project's, card's and cheat sheet's
# name ends in (profile.VERSION). git archive fills it in (.gitattributes: export-subst), as for GitHub's Download ZIP
# and a release's source code. A git checkout keeps the placeholder: the names then have no stamp, unless --stamp
# gives one.
VERSION = "$Format:%cs, %h$"
