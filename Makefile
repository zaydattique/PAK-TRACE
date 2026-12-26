.PHONY: setup api frontend
setup:
	bash scripts/bootstrap.sh
api:
	bash scripts/dev.sh
frontend:
	bash scripts/build-frontend.sh
