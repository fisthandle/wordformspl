.PHONY: check

check:
	bash -n generate.sh
	python3 -B -m unittest discover -s tests
	unzip -t pl_wordforms.zip
	python3 tools/check_artifact.py pl_wordforms.zip
