.PHONY: check

check:
	bash -n generate.sh
	unzip -t pl_wordforms.zip
	python3 tools/check_artifact.py pl_wordforms.zip
